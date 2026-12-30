#!/usr/bin/env python3
"""Portable, temporary attended sessions. Python 3.11+, no third-party runtime."""
from __future__ import annotations

import argparse
import base64
import struct
from contextlib import contextmanager
from datetime import datetime, timezone
import fnmatch
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

VERSION = 2  # Decision intake and the state that feedback-aware intake upgrades to.
QUESTION_VERSION = 3  # Manifests with named parts and question kinds; their state needs this helper.
COMPARE_VERSION = 4  # State holding a picture comparison, which an earlier helper would leave out.
ASSETS = Path(__file__).resolve().parent.parent / "assets"


class ReviewError(ValueError):
    pass


class ManifestRefused(ReviewError):
    """A version-3 manifest broke question rules; it names every violation and saves nothing."""

    def __init__(self, report):
        lines = [f"{v['candidate'] or 'manifest'}: {v['rule']} ({v['part']}): {v['message']}. {v['fix']}" for v in report["violations"]]
        super().__init__(f"Manifest refused with {len(lines)} violation(s); nothing was saved.\n" + "\n".join(lines))
        self.report = report


class WaitTimeout(ReviewError):
    """A bounded wait ended with nothing to report; carries the sequence it watched from."""

    def __init__(self, message, sequence):
        super().__init__(message)
        self.sequence = sequence


MAXIMUM_ATTACHMENTS = 4
MAXIMUM_ATTACHMENT_BYTES = 4 * 1024 * 1024
# One verdict with its images, and headroom for the envelope around them.
MAXIMUM_REQUEST_BYTES = 20 * 1024 * 1024
# Presentation a candidate's fingerprint binds, and the bulk of a session: a
# page that already holds it for that fingerprint need not download it again.
MATERIAL = ("media", "audio", "now", "reference", "compare")
# Earlier answers and notes, with their images. The page shows only the current ones.
HISTORY = ("decision_history", "feedback_history", "superseded")


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else default


def atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".review-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def lock(path, timeout=8):
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout
    while True:
        try:
            path.mkdir()
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise ReviewError(f"Busy lock {path}; retry. After a crash, verify no review command is running before removing this lock directory.")
            time.sleep(0.03)
    try:
        yield
    finally:
        path.rmdir()


def stop_preparation(process):
    """Stop only this command tree; never a shared installation or another host."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        if os.name != "nt":
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            process.kill()
        process.wait()


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ReviewError(f"{label} must be nonempty text")
    return value


def review_page():
    """The page with its picture comparison viewer included, so it stays one file."""
    text = (ASSETS / "review.html").read_text(encoding="utf-8")
    for name in ("compare.css", "compare.js"):
        text = text.replace(f"/*{name}*/", (ASSETS / name).read_text(encoding="utf-8"))
    return text


def canonical(candidate):
    """Only review material binds a decision; HEAD and preparation metadata do not."""
    keys = ("id", "revision", "title", "content", "criteria", "options", "media", "resource_versions", "launch", "copy", "question_type", "audio",
            "kind", "why", "reference", "now", "steps", "links", "not_in_round", "note", "document", "waivers", "setup", "compare")
    material = {k: candidate[k] for k in keys if k in candidate}
    if "wizard" in candidate:
        material["wizard_instructions"] = candidate["wizard"].get("instructions", "")
    return hashlib.sha256(json.dumps(material, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


LEGACY_FIELDS = {"id", "title", "revision", "content", "criteria", "resources", "paths", "options", "media", "wizard", "prepare", "metadata", "resource_versions", "launch", "copy", "question_type", "audio", "comparison_group"}
# Version 3 names each part. Free text moves to note, pasted values to steps.
QUESTION_FIELDS = (LEGACY_FIELDS - {"content", "copy", "question_type"}) | {"kind", "why", "reference", "now", "steps", "links", "not_in_round", "note", "document", "setup", "waivers", "compare"}
KINDS = ("build", "design", "decision", "audio")


def check_launch(launch, owner):
    if not isinstance(launch, dict) or set(launch) - {"label", "command"}:
        raise ReviewError("launch holds a label and a command")
    require_text(launch.get("command"), f"{owner} launch command")
    if "label" in launch and not isinstance(launch["label"], str):
        raise ReviewError("launch label must be text")


def labelled_images(value, label):
    if not isinstance(value, list) or not value:
        raise ReviewError(f"{label} is a nonempty array of labelled images")
    for image in value:
        if not isinstance(image, dict) or set(image) - {"url", "label", "option"}:
            raise ReviewError(f"each {label} image is a url, a label and optionally the option it shows")
        require_text(image.get("label"), f"{label} image label")
        if not isinstance(image.get("url"), str) or not image["url"].startswith("data:image/"):
            raise ReviewError(f"{label} images are inline data:image URLs")
        if "option" in image:
            require_text(image["option"], f"{label} image option")


def image_size(url):
    """Pixel size an inline PNG or JPEG declares, or None for any other image."""
    header, _, data = url.partition(",")
    try:
        raw = base64.b64decode(data, validate=True) if header.endswith(";base64") else b""
    except ValueError:
        return None
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 24:
        return struct.unpack_from(">II", raw, 16)
    position = 2
    while raw[:2] == b"\xff\xd8" and position + 9 <= len(raw) and raw[position] == 0xFF:
        marker = raw[position + 1]
        if marker == 0xFF:  # Fill byte before a marker.
            position += 1
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack_from(">HH", raw, position + 5)
            return width, height
        else:
            position += 2 + struct.unpack_from(">H", raw, position + 2)[0]
    return None


def question_parts(value):
    """Structure of version-3 parts, and shared setup resolved into each question.

    The question's identity then binds the setup note and launch it shows.
    """
    setups = value.get("setups", {})
    if set(value) - {"schema_version", "candidates", "setups"}:
        raise ReviewError(f"Unknown manifest fields: {sorted(set(value) - {'schema_version', 'candidates', 'setups'})}")
    if not isinstance(setups, dict):
        raise ReviewError("setups maps a setup ID to its launch and note")
    for sid, setup in setups.items():
        if not isinstance(setup, dict) or not setup or set(setup) - {"launch", "note"}:
            raise ReviewError(f"setup {sid} holds a launch and a note")
        if "note" in setup:
            require_text(setup["note"], f"setup {sid} note")
        if "launch" in setup:
            check_launch(setup["launch"], f"setup {sid}")
    for item in value["candidates"]:
        if not isinstance(item, dict):
            raise ReviewError("candidate must be an object")
        if set(item).intersection({"content", "copy", "question_type"}):
            raise ReviewError("manifest version 3 uses note, step values and kind in place of content, copy and question_type")
        if "kind" in item and item["kind"] not in KINDS:
            raise ReviewError(f"kind must be one of {', '.join(KINDS)}")
        if item.get("kind") == "audio":
            item["question_type"] = "audio"
        for key in ("why", "note", "document"):
            if key in item:
                require_text(item[key], key)
        if "now" in item:
            labelled_images(item["now"], "now")
        if "reference" in item and item["reference"] != "none":
            labelled_images(item["reference"], "reference")
        if "compare" in item:
            labelled_images(item["compare"], "compare")
            if not 2 <= len(item["compare"]) <= 6:
                raise ReviewError("compare holds two to six pictures of the same view")
        if "steps" in item:
            if not isinstance(item["steps"], list) or not item["steps"]:
                raise ReviewError("steps is a nonempty array")
            for step in item["steps"]:
                if not isinstance(step, dict) or set(step) - {"text", "value"}:
                    raise ReviewError("a step is its text and optionally a value to paste")
                require_text(step.get("text"), "step text")
                if "value" in step:
                    require_text(step["value"], "step value")
        if "links" in item:
            if not isinstance(item["links"], list) or not item["links"]:
                raise ReviewError("links is a nonempty array")
            for link in item["links"]:
                if not isinstance(link, dict) or set(link) != {"label", "url"}:
                    raise ReviewError("a link is a label and an http or https url")
                require_text(link["label"], "link label")
                parts = urllib.parse.urlsplit(link["url"]) if isinstance(link["url"], str) else None
                if not parts or parts.scheme not in ("http", "https") or not parts.netloc:
                    raise ReviewError("links open http or https pages; a local file is opened by a launch command")
        if "not_in_round" in item:
            if not isinstance(item["not_in_round"], list) or not item["not_in_round"]:
                raise ReviewError("not_in_round is a nonempty array of text")
            for entry in item["not_in_round"]:
                require_text(entry, "not_in_round item")
        if "waivers" in item:
            waivers = item["waivers"]
            if not isinstance(waivers, dict) or not waivers:
                raise ReviewError("waivers map a rule ID to the reason shown to the reviewer")
            for rule, reason in waivers.items():
                if rule not in WAIVABLE:
                    raise ReviewError(f"{rule} is not a waivable rule; waivable: {', '.join(sorted(WAIVABLE))}")
                require_text(reason, f"waiver reason for {rule}")
        if "setup" in item:
            sid = item["setup"]
            if not isinstance(sid, str) or sid not in setups:
                raise ReviewError(f"setup {sid!r} is not declared in setups")
            setup = setups[sid]
            item["setup"] = {"id": sid, **({"note": setup["note"]} if "note" in setup else {})}
            if "launch" in setup and "launch" not in item:
                item["launch"] = setup["launch"]


def manifest(value):
    if not isinstance(value, dict) or value.get("schema_version") not in (1, VERSION, QUESTION_VERSION):
        raise ReviewError("manifest schema_version must be 1, 2 or 3")
    if not isinstance(value.get("candidates"), list):
        raise ReviewError("manifest candidates must be an array")
    version = value["schema_version"]
    if version == QUESTION_VERSION:
        question_parts(value)
    elif "setups" in value:
        raise ReviewError("shared setup requires manifest schema_version 3")
    ids = set()
    for item in value["candidates"]:
        if not isinstance(item, dict):
            raise ReviewError("candidate must be an object")
        allowed = QUESTION_FIELDS | {"question_type"} if version == QUESTION_VERSION else LEGACY_FIELDS
        if version == 1 and set(item).intersection({"question_type", "audio", "comparison_group"}):
            raise ReviewError("audio questions require manifest schema_version 2")
        if set(item) - allowed:
            raise ReviewError(f"Unknown candidate fields: {sorted(set(item) - allowed)}")
        cid = require_text(item.get("id"), "candidate id")
        if cid in ids:
            raise ReviewError(f"duplicate candidate {cid}")
        ids.add(cid)
        for key in ("title", "revision"):
            require_text(item.get(key), f"{cid} {key}")
        for key in ("criteria", "resources", "paths"):
            item.setdefault(key, [])
            if not isinstance(item[key], list) or any(not isinstance(v, str) or not v for v in item[key]):
                raise ReviewError(f"{cid} {key} must be an array of nonempty strings")
        if not item["criteria"]:
            raise ReviewError(f"{cid} needs at least one criterion")
        if "content" in item and not isinstance(item["content"], str):
            raise ReviewError(f"{cid} content must be text")
        for pattern in item["paths"]:
            if Path(pattern).is_absolute() or ".." in Path(pattern).parts:
                raise ReviewError("paths must be checkout-relative patterns")
        if "options" in item:
            opts = item["options"]
            if not isinstance(opts, list) or not opts or any(not isinstance(v, str) or not v for v in opts) or len(set(opts)) != len(opts):
                raise ReviewError("options must be unique nonempty strings")
        if "media" in item:
            if not isinstance(item["media"], list):
                raise ReviewError("media must be an array")
            for medium in item["media"]:
                if not isinstance(medium, dict) or medium.get("kind") not in ("image", "audio", "video"):
                    raise ReviewError("media requires image/audio/video kind and a data URL")
                url = medium.get("url", "")
                if not isinstance(url, str) or not url.startswith(f"data:{medium['kind']}/"):
                    raise ReviewError("inline media data URLs keep HTML fully portable")
        if "question_type" in item and item["question_type"] not in ("review", "audio"):
            raise ReviewError("question_type must be review or audio")
        if "comparison_group" in item:
            require_text(item["comparison_group"], "comparison_group")
        if item.get("question_type") == "audio":
            audio = item.get("audio")
            fields = {"url", "purpose", "scope", "context", "listen_for", "reject_if", "variant"}
            if not isinstance(audio, dict) or set(audio) - fields:
                raise ReviewError("audio requires inline clip, purpose and scope, with optional listening context")
            for key in ("url", "purpose", "scope"):
                require_text(audio.get(key), f"audio {key}")
            if not audio["url"].startswith("data:audio/"):
                raise ReviewError("audio clip must be an inline audio data URL")
            if any(not isinstance(v, str) for v in audio.values()):
                raise ReviewError("audio presentation values must be text")
            if "options" in item:
                raise ReviewError("audio questions have independent accept/reject answers")
        elif "audio" in item:
            raise ReviewError("audio requires question_type audio")
        versions = item.get("resource_versions", {})
        if not isinstance(versions, dict) or any(k not in item["resources"] or not isinstance(v, str) or not v for k, v in versions.items()):
            raise ReviewError("resource_versions maps declared resources to stable candidate versions")
        if "wizard" in item and (not isinstance(item["wizard"], dict) or any(not isinstance(v, str) for v in item["wizard"].values())):
            raise ReviewError("wizard must contain textual instructions/state/url")
        # A reviewer asked to look at something must be able to open it. A
        # packet that names a path in prose makes them navigate a file tree by
        # hand; this is the command, shown for copying and never run.
        if "launch" in item:
            check_launch(item["launch"], cid)
        # What the candidate asks the reviewer to paste somewhere else: a
        # pull request link, an identifier. Offered for copying, next to the
        # command that opens what they are looking at.
        if "copy" in item:
            values = item["copy"]
            if not isinstance(values, list) or not values:
                raise ReviewError("copy is a nonempty array of labelled values")
            for entry in values:
                if not isinstance(entry, dict) or set(entry) - {"label", "value"}:
                    raise ReviewError("a copied value is a label and a value")
                require_text(entry.get("label"), f"{cid} copy label")
                require_text(entry.get("value"), f"{cid} copy value")
        prep = item.get("prepare")
        if prep is not None:
            if not isinstance(prep, dict) or prep.get("speed", "quick") not in ("quick", "slow"):
                raise ReviewError("prepare must specify quick/slow speed")
            argv = prep.get("argv")
            if not isinstance(argv, list) or not argv or any(not isinstance(v, str) or not v for v in argv):
                raise ReviewError("prepare argv must be a nonempty argument array")
            timeout = prep.get("timeout_seconds", 300)
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 86400:
                raise ReviewError("prepare timeout_seconds must be between 0 and 86400")
    return value


# Question rules. Each has a stable ID, what it limits and how to satisfy it.
# Budgets count words of driver-written text. Material the reviewer judges (a
# document, audio, images) and values for copying (launch commands, step
# values, link URLs) are not budgeted or scanned.
RULES = {
    "title-words": ("Title is at most 12 words", "State the decision in the reviewer's words."),
    "why-words": ("Why is at most 25 words", "Say in one sentence why the reviewer is asked."),
    "check-count": ("What to check has at most 3 statements", "Keep the observable statements that decide the answer; ask a separate question for others."),
    "check-words": ("Each What to check statement is at most 20 words", "Write one short observable statement."),
    "step-count": ("Try has at most 5 steps", "Exercise the surface under review, not the way to reach it."),
    "step-words": ("Each step is at most 20 words", "Move a pasted value into the step's value."),
    "not-in-round-count": ("Not in this round has at most 3 items", "Name only gaps the reviewer would otherwise judge."),
    "not-in-round-words": ("Each Not in this round item is at most 15 words", "Name the gap, not its history."),
    "note-words": ("Note is at most 60 words", "Move material to a document or image and setup to shared setup; drop instructions the page already gives."),
    "option-count": ("A question has at most 6 options", "Ask independent choices as separate questions."),
    "option-words": ("Each option is at most 15 words", "Name the option; show it in a labelled image."),
    "image-label-words": ("Each image label is at most 12 words", "Say what the image shows."),
    "setup-note-words": ("A shared setup note is at most 40 words", "Say only what every question in the group shares."),
    "waiver-reason-words": ("A waiver reason is at most 25 words", "Tell the reviewer in one sentence why the rule does not apply."),
    "no-path-or-url": ("Text contains an absolute path or URL", "Put it in a step value, the launch command or a link."),
    "no-long-hex": ("Text contains a hex string of 12 or more characters", "Put revisions and digests in metadata; provenance shows them."),
    "no-tracker-id": ("Title, Why or What to check contains a tracker ID", "Describe the behavior; put tracker IDs in metadata."),
    "kind-required": ("A version-3 question declares its kind", "Set kind to build, design, decision or audio."),
    "build-launch": ("A build question has a launch command", "Add launch, or a shared setup with one."),
    "build-now-image": ("A build question shows at least one Now image of the candidate", "Capture what the reviewer should see from this candidate."),
    "build-reference": ("A build question states its reference", "Add the approved design's images, or set reference to \"none\" when no earlier design exists."),
    "design-image": ("A design question shows at least one image", "Add the mockup, render or art as a Now or Reference image."),
    "design-option-image": ("Each option of a design question has its own labelled image", "Add a Now image whose option names it."),
    "compare-size": ("Compared pictures all have the same pixel size", "Capture every picture at one size from one camera; show other framings as Now or Reference images."),
    "decision-material": ("A decision question offers its alternatives as options or its document as material", "Add two or more options, or the document to read."),
}
LAUNCH_CHECK_PENDING = ("Build question waits for a launch check: give it a prepare command that starts the build and checks it, "
                        "or check it yourself and record ready ID --evidence TEXT")
UNWAIVABLE = {"kind-required", "compare-size", "setup-note-words", "waiver-reason-words"}
WAIVABLE = set(RULES) - UNWAIVABLE
PATH_OR_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://|(?:^|[\s(\[\"'`])(?:~/|/[^\s/]+/|[A-Za-z]:\\|\\\\[^\s\\]+\\)")
LONG_HEX = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{12,}(?![0-9A-Za-z])")
# Standards spelled like tracker IDs are not tracker IDs.
TRACKER_ID = re.compile(r"(?<![A-Za-z0-9])(?!(?:SHA|ISO|UTF|MD|AES|RGB)-)[A-Z][A-Z0-9]{1,9}-\d{2,}(?![0-9])")
BUDGETS = (  # field, part, count rule, most items, words rule, most words
    ("criteria", "What to check", "check-count", 3, "check-words", 20),
    ("steps", "Try", "step-count", 5, "step-words", 20),
    ("not_in_round", "Not in this round", "not-in-round-count", 3, "not-in-round-words", 15),
    ("options", "Options", "option-count", 6, "option-words", 15),
)


def words(text):
    return len(text.split())


def question_images(item, every=False):
    """Reference, Now and compared images, plus image media (every medium's label when asked)."""
    reference = item["reference"] if isinstance(item.get("reference"), list) else []
    media = [m for m in item.get("media", []) if every or m.get("kind") == "image"]
    return [*reference, *item.get("now", []), *item.get("compare", []), *media]


def question_text(item):
    """Driver-written text: (part, text, scan for hex, scan for tracker IDs)."""
    parts = [("Title", item["title"], True, True)]
    if "why" in item:
        parts.append(("Why", item["why"], True, True))
    parts += [(f"What to check {n}", text, True, True) for n, text in enumerate(item["criteria"], 1)]
    parts += [(f"Try step {n}", step["text"], True, False) for n, step in enumerate(item.get("steps", []), 1)]
    parts += [(f"Option {n}", text, True, False) for n, text in enumerate(item.get("options", []), 1)]
    parts += [(f"Not in this round {n}", text, False, False) for n, text in enumerate(item.get("not_in_round", []), 1)]
    for key in ("note", "content"):
        if key in item:
            parts.append(("Note", item[key], False, False))
    parts += [("Image label", image["label"], False, False) for image in question_images(item, every=True) if image.get("label")]
    parts += [("Link label", link["label"], False, False) for link in item.get("links", [])]
    if item.get("launch", {}).get("label"):
        parts.append(("Launch label", item["launch"]["label"], False, False))
    parts += [(f"Copy label {n}", entry["label"], False, False) for n, entry in enumerate(item.get("copy", []), 1)]
    parts += [(f"Waiver {rule}", reason, False, False) for rule, reason in item.get("waivers", {}).items()]
    return parts


def question_report(value):
    """Check every question. Version 3 is refused on any unwaived violation;
    versions 1 and 2 are admitted and the same checks are reported as legacy."""
    checked = value["schema_version"] == QUESTION_VERSION
    report = {"schema_version": value["schema_version"], "format": "checked" if checked else "unchecked legacy format",
              "refused": False, "violations": [], "waived": [], "waivers": 0,
              "words": {item["id"]: sum(words(part[1]) for part in question_text(item)) for item in value["candidates"]}}

    def add(cid, rule, part, detail=None, waivers=None):
        entry = {"candidate": cid, "rule": rule, "part": part, "message": detail or RULES[rule][0], "fix": RULES[rule][1]}
        if waivers and rule in waivers and rule in WAIVABLE:
            report["waived"].append({**entry, "reason": waivers[rule]})
        else:
            report["violations"].append(entry)

    if checked:
        for sid, setup in value.get("setups", {}).items():
            if "note" in setup and words(setup["note"]) > 40:
                add(None, "setup-note-words", f"setup {sid}", f"Shared setup note has {words(setup['note'])} words; the limit is 40")
            if "note" in setup and PATH_OR_URL.search(setup["note"]):
                add(None, "no-path-or-url", f"setup {sid}")
    for item in value["candidates"]:
        cid, waivers = item["id"], item.get("waivers", {}) if checked else None
        report["waivers"] += len(waivers or {})
        for part, text, hexed, tracked in question_text(item):
            if PATH_OR_URL.search(text):
                add(cid, "no-path-or-url", part, waivers=waivers)
            if hexed and LONG_HEX.search(text):
                add(cid, "no-long-hex", part, waivers=waivers)
            if tracked and TRACKER_ID.search(text):
                add(cid, "no-tracker-id", part, f"{part} names {TRACKER_ID.search(text).group(0)}", waivers=waivers)
        for rule, limit, part, text in (("title-words", 12, "Title", item["title"]), ("why-words", 25, "Why", item.get("why")),
                                        ("note-words", 60, "Note", item.get("note", item.get("content")))):
            if text and words(text) > limit:
                add(cid, rule, part, f"{part} has {words(text)} words; the limit is {limit}", waivers)
        for field, part, count_rule, most, words_rule, limit in BUDGETS:
            entries = [entry["text"] if isinstance(entry, dict) else entry for entry in item.get(field, [])]
            if len(entries) > most:
                add(cid, count_rule, part, f"{part} has {len(entries)} items; the limit is {most}", waivers)
            for n, text in enumerate(entries, 1):
                if words(text) > limit:
                    add(cid, words_rule, f"{part} {n}", f"{part} {n} has {words(text)} words; the limit is {limit}", waivers)
        images = question_images(item)
        for image in images:
            if words(image.get("label", "")) > 12:
                add(cid, "image-label-words", "Image label", f"Image label has {words(image['label'])} words; the limit is 12", waivers)
        for rule, reason in (waivers or {}).items():
            if words(reason) > 25:
                add(cid, "waiver-reason-words", f"Waiver {rule}", f"Waiver reason has {words(reason)} words; the limit is 25")
        if not checked:
            if "launch" in item and not images:
                add(cid, "build-now-image", "Now", "Launch command with no image")
            continue
        compared = item.get("compare", [])
        sizes = {size for image in compared if (size := image_size(image["url"]))}
        if len(sizes) > 1:
            found = ", ".join(f"{width}×{height}" for width, height in sorted(sizes))
            add(cid, "compare-size", "Compare", f"Compared pictures have different pixel sizes: {found}")
        kind = item.get("kind")
        if kind is None:
            add(cid, "kind-required", "Kind")
        elif kind == "build":
            if "launch" not in item:
                add(cid, "build-launch", "Open it", waivers=waivers)
            if not item.get("now") and not compared:
                add(cid, "build-now-image", "Now", waivers=waivers)
            if "reference" not in item and not compared:
                add(cid, "build-reference", "Reference", waivers=waivers)
        elif kind == "design":
            if not images:
                add(cid, "design-image", "Now", waivers=waivers)
            shown = {image.get("option") for image in images}
            for option in item.get("options", []):
                if option not in shown:
                    add(cid, "design-option-image", "Now", f"Option {option!r} has no image", waivers)
        elif kind == "decision":
            if len(item.get("options", [])) < 2 and "document" not in item:
                add(cid, "decision-material", "Options", waivers=waivers)
    report["refused"] = checked and bool(report["violations"])
    return report


SOUND_PREFIX = "data:audio/wav;base64,"


def sound_bytes(data):
    """Accept only the recorder's bounded mono PCM16 WAV layout."""
    if len(data) <= len(SOUND_PREFIX) + 960060:
        try:
            raw = base64.b64decode(data[len(SOUND_PREFIX):], validate=True)
        except ValueError:
            raw = b""
        size = len(raw) - 44
        if 0 < size <= 720000 and not size % 2 and raw[:44] == struct.pack(
                "<4sI8sIHHIIHH4sI", b"RIFF", 36 + size, b"WAVEfmt ", 16,
                1, 1, 24000, 48000, 2, 16, b"data", size):
            return raw
    raise ReviewError("invalid sound example (maximum 15 seconds of mono 24 kHz PCM16 WAV)")


def export_sounds(session, output):
    if session.indexed:
        with session.store.connection() as db:
            session_id = session.store.header(db)["id"]
            cards = session.store.working_cards(db, ())
    else:
        state = session.status(full=True)
        session_id = state["session"]
        cards = state["candidates"]
    root = Path(output).absolute()
    root.mkdir(mode=0o700)
    examples = []
    for card in cards:
        feedback = card.get("feedback") or {}
        for item in feedback.get("attachments", []):
            if item["data"].startswith(SOUND_PREFIX):
                raw = sound_bytes(item["data"])
                path = root / f"example-{len(examples)+1}.wav"
                with path.open("xb") as stream:
                    stream.write(raw)
                examples.append({"candidate": card["id"], "fingerprint": card["fingerprint"],
                                 "feedback_id": feedback["feedback_id"], "path": str(path),
                                 "sha256": hashlib.sha256(raw).hexdigest()})
    return {"session": session_id, "examples": examples}


def _compact_attachment(item):
    if not isinstance(item, dict) or "data" not in item:
        return item
    data = item["data"]
    kind = data.split(";", 1)[0].removeprefix("data:") if isinstance(data, str) and data.startswith("data:") else "unknown"
    out = {k: v for k, v in item.items() if k != "data"}
    out["kind"] = kind
    out["data_bytes"] = len(data) if isinstance(data, str) else 0
    return out


def _compact_record(entry):
    if not isinstance(entry, dict) or not entry.get("attachments"):
        return entry
    return {**entry, "attachments": [_compact_attachment(a) for a in entry["attachments"]]}


def _compact_event(event):
    if not isinstance(event, dict):
        return event
    updated = None
    for key in ("decision", "feedback"):
        val = event.get(key)
        if isinstance(val, dict) and val.get("attachments"):
            if updated is None:
                updated = dict(event)
            updated[key] = _compact_record(val)
    return event if updated is None else updated


def _compact_summary(item):
    record = {k: item.get(k) for k in ("id", "title", "revision", "fingerprint", "phase", "protected", "decision", "feedback", "playback_errors")}
    if record.get("decision"):
        record["decision"] = _compact_record(record["decision"])
    if record.get("feedback"):
        record["feedback"] = _compact_record(record["feedback"])
    if item.get("superseded"):
        record["superseded"] = [_compact_record(entry) for entry in item["superseded"]]
    if item.get("error"):
        record["error"] = item["error"]
    return record


class Session:
    indexed = False

    def __init__(self, root, registry=None, state=None, *, _resolved=None):
        if _resolved is not None:
            self.root, self.directory, self.registry = _resolved
            self.path = self.directory / "session.json"
            self.active_path = self.path
            return
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise ReviewError("checkout root must exist")
        self.directory = Path(state).expanduser().resolve() if state else self.root / ".mask" / "attended-review"
        self.path = self.directory / "session.json"
        self.active_path = self.path
        self.registry = Path(registry or os.environ.get("ATTENDED_REVIEW_REGISTRY", Path.home() / ".mask" / "attended-review-resources")).resolve()
        if state:
            protected = [self.root]
            common = subprocess.run(["git", "-C", str(self.root), "rev-parse", "--git-common-dir"],
                                    capture_output=True, text=True)
            if common.returncode == 0:
                common_path = Path(common.stdout.strip())
                protected.append((common_path if common_path.is_absolute() else self.root / common_path).resolve())
                worktrees = subprocess.run(["git", "-C", str(self.root), "worktree", "list", "--porcelain"],
                                           capture_output=True, text=True)
                if worktrees.returncode != 0:
                    raise ReviewError("cannot inspect source worktrees for external state")
                protected.extend(Path(line.removeprefix("worktree ")).resolve() for line in worktrees.stdout.splitlines()
                                 if line.startswith("worktree "))
            for location in (self.directory, self.registry):
                if any(location == root or location in root.parents or root in location.parents for root in protected):
                    raise ReviewError("explicit state and registry must be separate from the source repository")

    @contextmanager
    def transaction(self, *, release_legacy_hosted=False):
        # One lock order, including across processes and independent worktrees.
        with lock(self.registry / ".lock"):
            with lock(self.directory / ".lock"):
                state = read_json(self.path)
                if state is not None and state.get("checkout") != str(self.root):
                    raise ReviewError("session state belongs to another source checkout")
                self.check_version(state)
                resources = read_json(self.registry / "resources.json", {})
                before_state = json.dumps(state, sort_keys=True)
                before_resources = json.dumps(resources, sort_keys=True)
                yield state, resources
                # Publish acquisitions before readiness, and invalidation before
                # releases. A crash at either boundary leaves conservative claims.
                retained = retain_claims(json.loads(before_resources), resources)
                if json.dumps(retained, sort_keys=True) != before_resources:
                    atomic_json(self.registry / "resources.json", retained)
                if state is not None and json.dumps(state, sort_keys=True) != before_state:
                    atomic_json(self.path, state)
                if resources != retained:
                    atomic_json(self.registry / "resources.json", resources)

    def load(self):
        with lock(self.directory / ".lock"):
            state = read_json(self.path)
            if state is None:
                raise ReviewError("No attended session; run init with a manifest")
            if state.get("checkout") != str(self.root):
                raise ReviewError("session state belongs to another source checkout")
            self.check_version(state)
            return state

    @staticmethod
    def check_version(state):
        if state is not None and state.get("schema_version") not in (1, VERSION, QUESTION_VERSION, COMPARE_VERSION):
            raise ReviewError("Unsupported session state; resume with a compatible attended-review helper")

    @staticmethod
    def upgrade(state, version=VERSION):
        """Raise the state's required helper version; never lower it."""
        version = max(version, state.get("schema_version", 1))
        state["schema_version"] = version
        state["runtime_format"] = f"attended-review.state.v{version}"
        state["minimum_helper_version"] = version

    @staticmethod
    def event(state, kind, *, at=None, **fields):
        state["sequence"] += 1
        state["events"].append({"sequence": state["sequence"], "time": at or now(), "kind": kind, **fields})

    def owner(self, state, cid):
        return {"checkout": str(self.root), "session": state["id"], "candidate": cid}

    def acquire(self, state, resources, item):
        owner = self.owner(state, item["id"])
        for key in item["resources"]:
            entries = resources.get(key, [])
            version = item.get("resource_versions", {}).get(key)
            conflicts = [v for v in entries if not (v["session"] == state["id"] and v["candidate"] == item["id"]) and not (version and v.get("version") == version and v.get("shareable") is True and not item.get("prepare"))]
            if conflicts:
                raise ReviewError(f"Resource {key!r} protected by {conflicts[0]['checkout']} candidate {conflicts[0]['candidate']}; explicitly release there first")
        for key in item["resources"]:
            entries = resources.setdefault(key, [])
            claim = {**owner, "version": item.get("resource_versions", {}).get(key), "shareable": not bool(item.get("prepare"))}
            if claim not in entries:
                entries.append(claim)
        item["protected"] = True

    def release(self, state, resources, item):
        owner = self.owner(state, item["id"])
        for key in list(resources):
            resources[key] = [v for v in resources[key] if any(v.get(k) != value for k, value in owner.items())]
            if not resources[key]:
                del resources[key]
        item["protected"] = False

    def initialize(self, value, *, hosted=False):
        value = manifest(value)
        report = question_report(value)
        if report["refused"]:
            raise ManifestRefused(report)
        with self.initialization(hosted=hosted) as state:
            self.apply_manifest(state, value)
        return {**self.status(), "checks": report}

    def seed(self):
        return {"schema_version": 1, "id": secrets.token_hex(16), "checkout": str(self.root),
                "sequence": 0, "paused": False, "host": None}

    @contextmanager
    def initialization(self, *, hosted=False):
        if hosted:
            raise ReviewError("Hosted review requires a new SQLite session directory")
        with lock(self.registry / ".lock"), lock(self.directory / ".lock"):
            state = read_json(self.path)
            if state is not None and state.get("checkout") != str(self.root):
                raise ReviewError("session state belongs to another source checkout")
            if state is None:
                state = {**self.seed(), "candidates": {}, "events": [], "history": []}
            yield state
            atomic_json(self.path, state)

    def apply_manifest(self, state, value):
        self.check_version(state)
        if value["schema_version"] in (VERSION, QUESTION_VERSION):
            # An older helper would publish a build question without its launch check.
            compared = any("compare" in candidate for candidate in value["candidates"])
            self.upgrade(state, COMPARE_VERSION if compared else value["schema_version"])
        for candidate in value["candidates"]:
            cid = candidate["id"]
            fingerprint = canonical(candidate)
            previous = state["candidates"].get(cid)
            if previous and previous["fingerprint"] != fingerprint:
                if previous.get("protected"):
                    raise ReviewError(f"{cid} is protected; resume-development for its affected paths/resources before replacing its candidate")
                state["history"].append(previous)
                previous = None
            if previous:
                # Changing protection/preparation definitions must be deliberate too.
                if previous.get("protected") and any(previous.get(k) != candidate.get(k) for k in ("resources", "resource_versions", "paths", "prepare")):
                    raise ReviewError(f"{cid} protection changed; release it before updating")
                if "comparison_group" not in candidate:
                    previous.pop("comparison_group", None)
                previous.update(candidate)
            else:
                state["candidates"][cid] = {**candidate, "fingerprint": fingerprint, "phase": "waiting", "protected": False, "decision": None, "observations": []}
                state["handed_back"] = None
            self.event(state, "candidate", candidate=cid, fingerprint=fingerprint)

    def status(self, after=None, full=False):
        state = self.load()
        cards = [dict(item) if full else _compact_summary(item) for item in state["candidates"].values()]
        events = [e for e in state["events"] if e["sequence"] > after] if after is not None else None
        if events is not None and not full:
            events = [_compact_event(e) for e in events]
        return self.format_status(state, cards, events)

    def format_status(self, state, cards, events=None):
        result = {"schema_version": state["schema_version"], "session": state["id"],
                  "checkout": state["checkout"], "sequence": state["sequence"], "paused": state["paused"],
                  "handed_back": state.get("handed_back"), "candidates": cards}
        result["candidates"].sort(key=lambda c: (c["phase"] != "ready", bool(c["decision"]), c["id"]))
        if events is not None:
            result["events"] = events
        if state.get("host"):
            result["host"] = state["host"]
        warning = None if state.get("hosted") else HubPublisher(self).warning(state["id"])
        if state.get("hosted"):
            result["mode"] = "hosted"
        if warning:
            result["hub"] = {"warning": warning}
        return result

    def page_status(self, after=None, material=True):
        """What the live page reads.

        Inline images make a session megabytes long, and a page re-reading all
        of it after every answer, over a slow link, holds the answer controls
        until it arrives. A poll names the sequence it holds and is told only
        that nothing changed; a refresh can leave out what the page already
        holds, marking each candidate whose material it left out.
        """
        result = self.status(full=True)
        result.pop("host", None)
        result.pop("hub", None)
        if after is not None and result["sequence"] == after:
            return {"session": result["session"], "sequence": result["sequence"], "unchanged": True}
        if not material:
            for record in result["candidates"]:
                omitted = [key for key in MATERIAL if key in record]
                for key in (*MATERIAL, *HISTORY):
                    record.pop(key, None)
                if omitted:
                    record["material_omitted"] = omitted
        return result

    def ready(self, cid, evidence=None):
        with self.transaction() as (state, resources):
            item = self.item(state, cid)
            if item.get("decision"):
                return
            if item["phase"] in ("preparing", "cancelling"):
                raise ReviewError("Wait for preparation to finish or cancel before marking ready")
            self.acquire(state, resources, item)
            item["phase"] = "ready"
            item.pop("error", None)
            state["handed_back"] = None
            if evidence:
                item["observations"].append({"time": now(), "evidence": evidence})
            self.event(state, "ready", candidate=cid)

    @staticmethod
    def item(state, cid):
        if state is None or cid not in state["candidates"]:
            raise ReviewError(f"Unknown candidate {cid}")
        return state["candidates"][cid]

    def preparation_state(self, selected):
        return self.load()

    def preparation_candidate(self, cid):
        return self.load()["candidates"][cid]

    def prepare(self, selected=None, include_slow=False, max_items=None):
        snapshot = self.preparation_state(selected)
        candidates = [v for v in snapshot["candidates"].values() if not selected or v["id"] in selected]
        candidates.sort(key=lambda v: (bool(v.get("prepare")), v.get("prepare", {}).get("speed", "quick") == "slow", v["id"]))
        processed = 0
        epoch = snapshot.get("preparation_epoch", 0)
        for candidate in candidates:
            cid = candidate["id"]
            if candidate["phase"] in ("ready", "preparing", "cancelling") or candidate.get("decision"):
                continue
            preparation_id = None
            prep = candidate.get("prepare")
            if prep and prep.get("speed") == "slow" and not include_slow:
                continue
            if max_items is not None and processed >= max_items:
                break
            if candidate.get("kind") == "build" and not prep:
                # Static publication never checked that the launch starts, stays open
                # and lands on the surface under review. It waits for a launch check.
                with self.transaction() as (state, _):
                    item = self.item(state, cid)
                    if item["phase"] == "waiting" and not item.get("decision") and item.get("error") != LAUNCH_CHECK_PENDING:
                        item["error"] = LAUNCH_CHECK_PENDING
                        self.event(state, "preparation-stopped", candidate=cid, reason=LAUNCH_CHECK_PENDING)
                continue
            try:
                with self.transaction() as (state, resources):
                    if state.get("preparation_epoch", 0) != epoch:
                        break
                    item = self.item(state, cid)
                    if item.get("preparation_epoch", 0) != candidate.get("preparation_epoch", 0):
                        continue
                    if item["phase"] in ("ready", "preparing", "cancelling") or item.get("decision"):
                        continue
                    prep = item.get("prepare")
                    self.acquire(state, resources, item)
                    item["phase"] = "preparing"
                    item["preparation_id"] = secrets.token_hex(8)
                    preparation_id = item["preparation_id"]
                    self.event(state, "preparing", candidate=cid)
                processed += 1
                evidence = "Static review material prepared"
                if prep:
                    # Argument arrays only; this is an explicit driver command, never HTTP.
                    self.directory.mkdir(parents=True, exist_ok=True)
                    log = self.directory / f"prepare-{preparation_id}.log"
                    with log.open("wb") as output:
                        process = subprocess.Popen(prep["argv"], cwd=self.root, stdout=output, stderr=subprocess.STDOUT, start_new_session=os.name != "nt", creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0)
                        deadline = time.monotonic() + prep.get("timeout_seconds", 300)
                        try:
                            while process.poll() is None:
                                if time.monotonic() >= deadline:
                                    raise ReviewError(f"Preparation timed out; see {log}")
                                current = self.preparation_candidate(cid)
                                if current.get("preparation_id") != preparation_id or current["phase"] != "preparing":
                                    raise ReviewError("Preparation interrupted by review-start or resume-development")
                                time.sleep(0.15)
                        except BaseException:
                            stop_preparation(process)
                            raise
                    if process.returncode:
                        raise ReviewError(f"Preparation exited {process.returncode}; see {log}")
                    evidence = f"Preparation exit 0; log {log}"
                with self.transaction() as (state, resources):
                    item = self.item(state, cid)
                    if state.get("preparation_epoch", 0) != epoch or item.get("preparation_id") != preparation_id or item["phase"] != "preparing":
                        raise ReviewError("Preparation interrupted before publication")
                    item["phase"] = "ready"
                    item.pop("error", None)
                    state["handed_back"] = None
                    item["observations"].append({"time": now(), "evidence": evidence})
                    self.event(state, "ready", candidate=cid)
            except (ReviewError, OSError, KeyboardInterrupt) as exc:
                with self.transaction() as (state, resources):
                    item = self.item(state, cid)
                    if item["phase"] != "ready" and (preparation_id is None or item.get("preparation_id") == preparation_id):
                        item["phase"] = "waiting"
                        item["error"] = str(exc) or "Preparation interrupted"
                        self.release(state, resources, item)
                        self.event(state, "preparation-stopped", candidate=cid, reason=item["error"])
                if isinstance(exc, KeyboardInterrupt):
                    break
        return self.status()

    def observe(self, cid, evidence):
        require_text(evidence, "evidence")
        with self.local_edit() as state:
            item = self.item(state, cid)
            item["observations"].append({"time": now(), "evidence": evidence})
            self.event(state, "observation", candidate=cid, evidence=evidence)
        return self.status()

    @staticmethod
    def validate_feedback(value):
        if not isinstance(value.get("note", ""), str):
            raise ReviewError("feedback note must be text")
        attachments = value.get("attachments", [])
        if not isinstance(attachments, list) or len(attachments) > MAXIMUM_ATTACHMENTS:
            raise ReviewError(f"feedback carries at most {MAXIMUM_ATTACHMENTS} attachments")
        for attachment in attachments:
            if not isinstance(attachment, dict) or set(attachment) - {"name", "data"}:
                raise ReviewError("an attachment is a name and an inline data URL")
            require_text(attachment.get("name"), "attachment name")
            data = attachment.get("data", "")
            if isinstance(data, str) and data.startswith(SOUND_PREFIX):
                sound_bytes(data)
                continue
            if not isinstance(data, str) or not data.startswith("data:image/"):
                raise ReviewError("attachments require an inline image or sound example")
            if len(data) > MAXIMUM_ATTACHMENT_BYTES:
                raise ReviewError("attachment exceeds the per-image bound")

    @staticmethod
    def repeated(item, key, record, id_key, history):
        records = [*item.get(history, []), item.get(key)]
        if key == "decision":
            records.extend(item.get("superseded", []))
        matches = [previous for previous in records if previous and previous.get(id_key) == record[id_key]]
        if any({k: v for k, v in previous.items() if k not in ("saved_at", "actor")} == record for previous in matches):
            return True
        if matches:
            raise ReviewError(f"{id_key} was already used for different content")
        return False

    def save_feedback(self, state, item, clean, update_answer=True, *, at=None, actor="human"):
        self.upgrade(state)
        previous = item.get("feedback")
        if previous:
            item.setdefault("feedback_history", []).append(previous)
        saved = {**clean, "saved_at": at or now(), "actor": actor}
        item["feedback"] = saved
        if update_answer and item.get("decision"):
            item.setdefault("superseded", []).append(item["decision"])
            item["decision"] = {**item["decision"], "note": clean.get("note", ""),
                                "attachments": clean.get("attachments", []), "saved_at": now()}
        self.event(state, "feedback", at=at, candidate=item["id"], feedback=saved)

    def save_decision(self, state, item, clean, version=VERSION, *, at=None, actor="human"):
        item.setdefault("decision_history", []).append(clean)
        withdrawn = clean["outcome"] == "withdrawn"
        if item.get("decision"):
            item.setdefault("superseded", []).append(item["decision"])
            if withdrawn and not item.get("feedback"):
                previous = item["decision"]
                self.save_feedback(state, item, {"candidate": item["id"], "fingerprint": item["fingerprint"],
                    "feedback_id": "retained:" + clean["decision_id"], "note": previous.get("note", ""),
                    "attachments": previous.get("attachments", [])}, update_answer=False)
        if withdrawn:
            item["decision"] = None
        else:
            item["decision"] = {**clean, "saved_at": at or now(), "actor": actor}
            if version == VERSION or "note" in clean or "attachments" in clean:
                self.save_feedback(state, item, {"candidate": item["id"], "fingerprint": item["fingerprint"],
                    "feedback_id": "answer:" + clean["decision_id"], "note": clean.get("note", ""),
                    "attachments": clean.get("attachments", [])}, update_answer=False, at=at, actor=actor)
        self.event(state, "decision", at=at, candidate=item["id"], decision=item["decision"], withdrawn=withdrawn)

    @contextmanager
    def local_edit(self):
        with self.transaction() as (state, _):
            yield state

    def head(self):
        return self.load()

    def publication_snapshot(self):
        state = self.load()
        return state, hub_counts(state)

    def intake(self, payload):
        if len(json.dumps(payload).encode("utf-8")) > MAXIMUM_REQUEST_BYTES:
            raise ReviewError("Intake exceeds the 20 MiB request bound")
        version = payload.get("schema_version") if isinstance(payload, dict) else None
        if version not in (1, VERSION) or not isinstance(payload.get("decisions"), list):
            raise ReviewError("intake requires schema_version 1 or 2 and decisions array")
        if version == 1 and set(payload).intersection({"feedback", "diagnostics"}):
            raise ReviewError("feedback-aware intake requires schema_version 2")
        feedback = payload.get("feedback", [])
        diagnostics = payload.get("diagnostics", [])
        if not isinstance(feedback, list) or not isinstance(diagnostics, list):
            raise ReviewError("feedback and diagnostics must be arrays")
        accepted, saved_feedback, saved_diagnostics = [], [], []
        with self.local_edit() as state:
            if state is None or payload.get("session") != state["id"]:
                raise ReviewError("Intake belongs to a different session")
            self.require_local(state)
            if version == 2:
                self.upgrade(state)
            # The transaction publishes only after every supplied entry validates.
            for kind, entries, id_key in (("decision", payload["decisions"], "decision_id"),
                                           ("feedback", feedback, "feedback_id"),
                                           ("diagnostic", diagnostics, "diagnostic_id")):
                for entry in entries:
                    if not isinstance(entry, dict):
                        raise ReviewError(f"{kind} must be an object")
                    item = self.item(state, entry.get("candidate"))
                    if entry.get("fingerprint") != item["fingerprint"]:
                        raise ReviewError(f"Stale {kind} for {item['id']}; prepare the current candidate")
                    if item["phase"] != "ready" or not item.get("protected"):
                        raise ReviewError(f"{item['id']} is not prepared/protected")
                    require_text(entry.get(id_key), id_key)
                    keys = ("candidate", "fingerprint", id_key)
                    if kind == "diagnostic":
                        require_text(entry.get("message"), "playback error message")
                        if len(entry["message"]) > 2000:
                            raise ReviewError("playback error message exceeds 2000 characters")
                        clean = {k: entry[k] for k in (*keys, "message")}
                        previous = next((v for v in item.get("playback_errors", []) if v["diagnostic_id"] == clean[id_key]), None)
                        if previous:
                            if previous != clean:
                                raise ReviewError("diagnostic_id was already used for different content")
                            continue
                        self.upgrade(state)
                        item.setdefault("playback_errors", []).append(clean)
                        self.event(state, "playback-error", candidate=item["id"], diagnostic=clean)
                        saved_diagnostics.append(item["id"])
                        continue
                    self.validate_feedback(entry)
                    fields = (*keys, "note", "attachments")
                    if kind == "decision":
                        if entry.get("outcome") not in ("accept", "reject", "select", "withdrawn"):
                            raise ReviewError("outcome must be accept, reject, select or withdrawn")
                        if "options" in item and entry["outcome"] == "accept":
                            raise ReviewError("Selection group requires select or reject")
                        if entry["outcome"] == "select":
                            selected = entry.get("selected")
                            if "options" not in item or not isinstance(selected, list) or not selected or any(not isinstance(v, str) for v in selected) or len(selected) != len(set(selected)) or any(v not in item["options"] for v in selected):
                                raise ReviewError("selected must name nonempty unique group options")
                        fields += ("outcome", "selected")
                    clean = {k: entry[k] for k in fields if k in entry}
                    history = "decision_history" if kind == "decision" else "feedback_history"
                    if self.repeated(item, kind, clean, id_key, history):
                        continue
                    current_id = (item.get("feedback") or {}).get("feedback_id")
                    if "expected_feedback_id" in entry and entry["expected_feedback_id"] != current_id:
                        raise ReviewError("Feedback changed elsewhere; export your draft before reconciling")
                    if kind == "feedback":
                        self.save_feedback(state, item, clean)
                        saved_feedback.append(item["id"])
                        continue
                    self.save_decision(state, item, clean, version)
                    accepted.append(item["id"])
        return {"accepted": accepted, "feedback_saved": saved_feedback, "diagnostics_saved": saved_diagnostics,
                "sequence": state["sequence"]}

    def hand_back(self):
        """The reviewer has finished. Nothing is decided here; the driver is told."""
        with self.transaction() as (state, _):
            if state is None:
                raise ReviewError("No session")
            decided = sorted(cid for cid, item in state["candidates"].items() if item.get("decision"))
            pending = sorted(cid for cid, item in state["candidates"].items() if not item.get("decision"))
            feedback_pending = sorted(cid for cid in pending if state["candidates"][cid].get("feedback"))
            handed_back = now()
            state["handed_back"] = handed_back
            self.event(state, "handed-back", decided=decided, pending=pending, feedback_pending=feedback_pending)
        return {"handed_back": handed_back, "decided": decided, "pending": pending, "feedback_pending": feedback_pending}

    def wait(self, after=None, kinds=("handed-back", "decision"), timeout=None, interval=0.5):
        """Block until the human acts; host orchestration determines whether the driver resumes.

        Only the file's modification time is polled while idle. The session file
        is read under the ordinary lock, and only when that time has moved.
        """
        kinds = tuple(kinds) or ("handed-back", "decision")
        state = self.load()
        cursor = state["sequence"] if after is None else after
        deadline = None if timeout is None else time.monotonic() + timeout
        seen = None
        while True:
            try:
                stamp = self.path.stat().st_mtime_ns
            except FileNotFoundError:
                raise ReviewError("Session file removed while waiting") from None
            if stamp != seen:
                seen = stamp
                state = self.load()
                events = [_compact_event(e) for e in state["events"] if e["sequence"] > cursor and e["kind"] in kinds]
                if events:
                    return {"session": state["id"], "sequence": state["sequence"], "handed_back": state.get("handed_back"), "events": events}
            if deadline is not None and time.monotonic() >= deadline:
                raise WaitTimeout(f"No {'/'.join(kinds)} event after sequence {cursor} within {timeout:g}s", state["sequence"])
            time.sleep(interval)

    def pause(self, paused=True, interrupt=False):
        with self.local_edit() as state:
            if state is None:
                raise ReviewError("No session")
            state["paused"] = paused
            if not paused:
                state["handed_back"] = None
            if interrupt:
                state["preparation_epoch"] = state.get("preparation_epoch", 0) + 1
                for item in state["candidates"].values():
                    if item["phase"] == "preparing":
                        item["phase"] = "cancelling"
            self.event(state, "paused" if paused else "review-start", interrupt_preparation=interrupt)
        return self.status()

    def resume_development(self, paths=(), resource_keys=(), selected=(), all_candidates=False, preparation_stopped=False):
        if not (paths or resource_keys or selected or all_candidates):
            raise ReviewError("Select affected --paths, --resources or --candidate; --all explicitly releases everything")
        with self.transaction(release_legacy_hosted=True) as (state, resources):
            if state is None:
                raise ReviewError("No session")
            affected = []
            for item in state["candidates"].values():
                overlap = all_candidates or item["id"] in selected or set(resource_keys).intersection(item["resources"]) or any(fnmatch.fnmatch(p, pattern) or p == pattern or p.startswith(pattern.rstrip("/") + "/") for p in paths for pattern in item["paths"])
                if overlap:
                    item["preparation_epoch"] = item.get("preparation_epoch", 0) + 1
                    if item["phase"] in ("preparing", "cancelling") and not preparation_stopped:
                        item["phase"] = "cancelling"
                    else:
                        self.release(state, resources, item)
                        item["preparation_id"] = None
                        if not item.get("decision"):
                            item["phase"] = "waiting"
                    affected.append(item["id"])
            if affected:
                state["handed_back"] = None
            self.event(state, "resume-development", candidates=affected, preparation_stopped=preparation_stopped)
        return {"affected": affected, "status": self.status()}

    def conflicts(self, paths=(), resource_keys=()):
        result = []
        with lock(self.registry / ".lock"):
            resources = read_json(self.registry / "resources.json", {})
            if paths:
                if self.indexed:
                    if self.store.initialized():
                        with self.store.connection() as db:
                            self.store.header(db)
                            cards = self.store.working_cards(db, ())
                    else:
                        cards = []
                else:
                    with lock(self.directory / ".lock"):
                        state = read_json(self.path)
                        if state is not None:
                            if state.get("checkout") != str(self.root):
                                raise ReviewError("session state belongs to another source checkout")
                            self.check_version(state)
                            cards = list(state["candidates"].values())
                        else:
                            cards = []
                for item in cards:
                    if item.get("protected") and any(fnmatch.fnmatch(p, pattern) or p == pattern or p.startswith(pattern.rstrip("/") + "/") for p in paths for pattern in item["paths"]):
                        result.append({"candidate": item["id"], "checkout": str(self.root), "reason": "protected paths"})
            for key in resource_keys:
                result.extend({**v, "resource": key} for v in resources.get(key, []))
        return {"conflicts": result}

    def html(self, output):
        snapshot = self.status(full=True)
        if snapshot.get("mode") == "hosted":
            raise ReviewError("Hosted sessions use the hub collaboration page")
        snapshot.pop("host", None)
        snapshot.pop("hub", None)
        # A static file cannot know what was decided after it was written; it
        # says when it was written so nobody mistakes its silence for a record.
        snapshot["generated_at"] = now()
        text = review_page()
        data = json.dumps(snapshot, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
        text = text.replace("/*SESSION_DATA*/null", data)
        destination = Path(output).resolve()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        return {"html": str(destination), "session": snapshot["session"]}

    @staticmethod
    def require_local(state):
        if state.get("hosted"):
            raise ReviewError("Hosted sessions use the hub collaboration page for decisions and Hand Back")


class SQLiteSession(Session):
    """The ordinary driver and HTTP API backed by indexed active state."""

    indexed = True

    def __init__(self, root, registry=None, state=None, *, _resolved=None):
        from review_store import DATABASE, SQLiteStore

        super().__init__(root, registry, state, _resolved=_resolved)
        self.active_path = self.directory / DATABASE
        self.store = SQLiteStore(self.active_path, self.root, ReviewError)

    @contextmanager
    def initialization(self, *, hosted=False):
        # Arbitrate first initialization with running legacy helpers.
        with lock(self.registry / ".lock"), lock(self.directory / ".lock"):
            if self.path.exists() and not self.active_path.exists():
                raise ReviewError("Existing JSON session; retry init to use its current runtime")
            if hosted is None and not self.store.initialized():
                from hosted_review import hosted_defaults

                hosted = bool(hosted_defaults(self.root, hub_origin))
            seed = self.seed()
            if hosted:
                seed["hosted"] = True
                seed["hosted_directory"] = self.store.hosted_directory()
            with self.store.edit(seed=seed) as state:
                if hosted is not None and bool(state.get("hosted")) != hosted:
                    raise ReviewError("Session mode is fixed at first init; use a new state directory")
                if state.get("hosted") and state.get("hosted_bound"):
                    raise ReviewError("Hosted package is immutable; use a new state directory for a new review")
                yield state

    @contextmanager
    def local_edit(self, *, release_legacy_hosted=False):
        with self.store.edit(release_legacy_hosted=release_legacy_hosted) as state:
            self.check_version(state)
            yield state

    @contextmanager
    def transaction(self, *, release_legacy_hosted=False):
        with lock(self.registry / ".lock"):
            path = self.registry / "resources.json"
            original = read_json(path, {})
            resources = {key: list(entries) for key, entries in original.items()}
            with self.local_edit(release_legacy_hosted=release_legacy_hosted) as state:
                yield state, resources
                retained = retain_claims(original, resources)
                if retained != original:
                    atomic_json(path, retained)
            if resources != retained:
                atomic_json(path, resources)

    def head(self):
        with self.store.connection() as db:
            return self.store.header(db)

    def preparation_state(self, selected):
        with self.store.connection() as db:
            state = self.store.header(db)
            rows = self.store.working_cards(db, selected)
            return {**state, "candidates": {card["id"]: card for card in rows}}

    def preparation_candidate(self, cid):
        return self.preparation_state([cid])["candidates"][cid]

    def status(self, after=None, full=False):
        state, cards, events = self.store.status(full, after)
        return self.format_status(state, cards, events if after is not None else None)

    def page_status(self, after=None, material=True):
        if material:
            state, cards, _ = self.store.status(full=True, after=after, page=True)
        else:
            state, cards = self.store.page(after)
        if after == state["sequence"]:
            return {"session": state["id"], "sequence": after, "unchanged": True}
        result = self.format_status(state, cards)
        result.pop("host", None)
        result.pop("hub", None)
        return result

    def changes(self, after, limit):
        state, cards, more = self.store.changes(after, limit)
        return {"cursor": state["sequence"], "has_more": more, "candidates": cards,
                "paused": state["paused"], "handed_back": state.get("handed_back")}

    def card_material(self, cid, fingerprint):
        return self.store.selected_material(cid, fingerprint)

    def publication_snapshot(self):
        return self.store.publication()

    def recover_export(self):
        sequence = self.store.pending_export()
        if sequence is not None:
            self.export(sequence)

    def export(self, sequence):
        try:
            return self.store.publish_export(sequence, self.path)
        except (OSError, ReviewError) as exc:
            raise ReviewError(f"Hand Back archive is pending. Retry Hand Back to resume: {exc}") from exc

    def hand_back(self):
        return self.export(self.store.enqueue_export(now()))

    def wait(self, after=None, kinds=("handed-back", "decision"), timeout=None, interval=0.5):
        self.recover_export()
        kinds = tuple(kinds) or ("handed-back", "decision")
        try:
            st = self.active_path.stat()
            seen = (st.st_mtime_ns, st.st_size)
        except FileNotFoundError:
            raise ReviewError("Session database removed while waiting") from None
        state, events = self.store.wait_snapshot(after, kinds)
        cursor = state["sequence"] if after is None else after
        if after is not None and events:
            return {"session": state["id"], "sequence": state["sequence"],
                    "handed_back": state.get("handed_back"), "events": events}
        deadline = None if timeout is None else time.monotonic() + timeout
        last_check = time.monotonic()
        while True:
            now_mono = time.monotonic()
            if deadline is not None and now_mono >= deadline:
                raise WaitTimeout(f"No {'/'.join(kinds)} event after sequence {cursor} within {timeout:g}s", state["sequence"])
            sleep_for = interval if deadline is None else min(interval, max(0.0, deadline - now_mono))
            if sleep_for > 0:
                time.sleep(sleep_for)
            try:
                st = self.active_path.stat()
                stamp = (st.st_mtime_ns, st.st_size)
            except FileNotFoundError:
                raise ReviewError("Session database removed while waiting") from None
            now_mono = time.monotonic()
            if stamp != seen or now_mono - last_check >= 5.0:
                seen = stamp
                last_check = now_mono
                state, events = self.store.wait_snapshot(cursor, kinds)
                if events:
                    return {"session": state["id"], "sequence": state["sequence"],
                            "handed_back": state.get("handed_back"), "events": events}


def retain_claims(original, resources):
    retained = {key: list(entries) for key, entries in original.items()}
    for key, entries in resources.items():
        union = retained.setdefault(key, [])
        union.extend(entry for entry in entries if entry not in union)
    return retained


def open_session(root, registry=None, state=None, *, initialize=False):
    from review_store import DATABASE

    legacy = Session(root, registry, state)
    if (legacy.directory / DATABASE).exists() or initialize and not legacy.path.exists():
        return SQLiteSession(root, registry, state, _resolved=(legacy.root, legacy.directory, legacy.registry))
    return legacy


HUB_RECORD = "attended-review.hub-record.v1"
HUB_METADATA = "attended-review.hub-publisher.v1"
HUB_DEADLINE_SECONDS = 3
HUB_HEARTBEAT_SECONDS = 300
HUB_LABEL_LIMIT = 200
TS_NET = re.compile(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.ts\.net")


def hub_origin(value):
    """A Tailscale Serve HTTPS origin, validated before any configuration changes."""
    problem = ReviewError("hub must be a Tailscale Serve HTTPS origin such as https://hub.example.ts.net or https://hub.example.ts.net:8443")
    if not isinstance(value, str) or any(c in value for c in "?#@\\") or any(ord(c) <= 32 for c in value):
        raise problem
    parts = urllib.parse.urlsplit(value)
    try:
        port = parts.port
    except ValueError:
        raise problem from None
    host = parts.hostname or ""
    expected = host + ("" if parts.port is None else f":{port}")
    if parts.scheme != "https" or parts.path not in ("", "/") or not TS_NET.fullmatch(host) \
            or parts.netloc.lower() != expected or port == 0:
        raise problem
    return f"https://{host}" + ("" if port in (None, 443) else f":{port}")


HUB_CONFIG = "attended-review.hub-config.v1"
HUB_CONFIG_LIMIT = 64 * 1024


def hub_config_path(environ=os.environ):
    """The per-user machine default: explicit override, else the platform config directory."""
    if environ.get("ATTENDED_REVIEW_HUB_CONFIG"):
        return Path(environ["ATTENDED_REVIEW_HUB_CONFIG"]).expanduser()
    if os.name == "nt" and environ.get("APPDATA"):
        return Path(environ["APPDATA"]) / "attended-review" / "hub.json"
    base = environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base and os.path.isabs(base) else Path.home() / ".config") / "attended-review" / "hub.json"


def machine_hub(path=None):
    """(origin, None) when valid, (None, problem) when unusable, (None, None) when absent.

    Problems are redacted: they never repeat the file's content.
    """
    try:
        with open(path or hub_config_path(), "rb") as stream:
            raw = stream.read(HUB_CONFIG_LIMIT + 1)
    except (FileNotFoundError, RuntimeError):  # RuntimeError: no home directory, so no file
        return None, None
    except OSError:
        return None, "unreadable"
    if len(raw) > HUB_CONFIG_LIMIT:
        return None, "larger than 64 KiB"
    try:
        value = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        return None, "not valid JSON"
    if not isinstance(value, dict) or value.get("schema") != HUB_CONFIG or set(value) != {"schema", "hub"}:
        return None, f"expected exactly the keys schema ({HUB_CONFIG}) and hub"
    try:
        return hub_origin(value["hub"]), None
    except ReviewError:
        return None, "hub is not a Tailscale Serve HTTPS origin"


def machine_file_present():
    try:
        return hub_config_path().exists()
    except (OSError, RuntimeError):
        return False


def hub_config(action, url=None):
    """Manage the machine default; no session is involved."""
    path = hub_config_path()
    if action == "set":
        origin = hub_origin(url)
        if path.parent.is_symlink() or path.is_symlink():
            raise ReviewError(f"refusing a symlinked hub config location: {path}")
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        atomic_json(path, {"schema": HUB_CONFIG, "hub": origin})  # mkstemp: owner-only 0600
        return {"path": str(path), "hub": origin}
    if action == "clear":
        try:
            path.unlink()
            return {"path": str(path), "cleared": True}
        except FileNotFoundError:
            return {"path": str(path), "cleared": False}
    origin, problem = machine_hub(path)
    result = {"path": str(path), "hub": origin, "configured": origin is not None}
    if problem:
        result["warning"] = f"machine hub config: {problem}; nothing is published from it"
    return result


def serving_harness(environ=os.environ):
    """Which harness launched this host; later CLI callers never relabel it."""
    if environ.get("CLAUDECODE") == "1":
        return "claude"
    if environ.get("CODEX_THREAD_ID") or environ.get("CODEX_SANDBOX"):
        return "codex"
    return "unknown"


def repository_label(root):
    """The checkout name, plus only the basename of its origin remote."""
    label = root.name or "checkout"
    try:
        remote = subprocess.run(["git", "-C", str(root), "config", "--get", "remote.origin.url"],
                                capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        remote = ""
    name = re.split(r"[/:]", remote.rstrip("/"))[-1].removesuffix(".git") if remote else ""
    if re.fullmatch(r"[A-Za-z0-9._-]{1,100}", name) and name not in (label, ".", ".."):
        label = f"{label} ({name})"
    return label[:HUB_LABEL_LIMIT]


def hub_counts(state):
    """Each current candidate belongs to exactly one count; feedback alone is no answer."""
    counts = {"waiting": 0, "ready": 0, "answered": 0, "total": 0}
    for item in state["candidates"].values():
        if item.get("decision"):
            counts["answered"] += 1
        elif item["phase"] == "ready" and item.get("protected"):
            counts["ready"] += 1
        else:
            counts["waiting"] += 1
        counts["total"] += 1
    return counts


def hub_state(state, counts, url):
    if url is None:
        return "stopped"
    if state.get("handed_back"):
        return "handed-back"
    if state.get("paused"):
        return "paused"
    if counts["ready"]:
        return "ready"
    return "preparing" if counts["waiting"] else "idle"


def hub_address(host, port):
    """Disposable fixtures may redirect only the TCP connection to loopback.

    TLS still verifies the configured hub name, so a capability reaches only a
    holder of that name's certificate.
    """
    value = os.environ.get("ATTENDED_REVIEW_HUB_FIXTURE_CONNECT")
    if not value:
        return host, port
    match = re.fullmatch(r"127\.0\.0\.1:(\d{1,5})", value)
    if not match:
        raise ReviewError("fixture connection must be 127.0.0.1:PORT")
    return "127.0.0.1", int(match.group(1))


def heartbeat_seconds():
    value = os.environ.get("ATTENDED_REVIEW_HUB_FIXTURE_HEARTBEAT")
    try:
        return min(max(float(value), .2), HUB_HEARTBEAT_SECONDS) if value else HUB_HEARTBEAT_SECONDS
    except ValueError:
        return HUB_HEARTBEAT_SECONDS


def put_record(origin, record):
    """One HTTPS attempt within a total deadline; no redirects, retries or credentials."""
    parts = urllib.parse.urlsplit(origin)
    deadline = time.monotonic() + HUB_DEADLINE_SECONDS
    def remaining():
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("deadline")
        return left
    body = json.dumps(record, separators=(",", ":")).encode()
    raw = socket.create_connection(hub_address(parts.hostname, parts.port or 443), timeout=remaining())
    try:
        stream = ssl.create_default_context().wrap_socket(raw, server_hostname=parts.hostname)
    except BaseException:
        raw.close()
        raise
    with stream:
        stream.settimeout(remaining())
        stream.sendall((f"PUT /api/sessions/{record['session_id']} HTTP/1.1\r\nHost: {parts.netloc}\r\n"
                        f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n"
                        "User-Agent: attended-review-hub-publisher/1\r\nConnection: close\r\n\r\n").encode() + body)
        # The response is a receipt or an error, never an instruction: read its status only.
        response = b""
        while b"\r\n" not in response and len(response) < 1024:
            stream.settimeout(remaining())
            chunk = stream.recv(1024)
            if not chunk:
                break
            response += chunk
    match = re.match(rb"HTTP/1\.[01] (\d{3}) ", response)
    if not match:
        raise ConnectionError("invalid hub response")
    return int(match.group(1))


def delivery_problem(exc=None, status=None):
    """A concise diagnostic that never contains the record or its capability."""
    if status is not None:
        return f"redirect refused (HTTP {status})" if 300 <= status < 400 else f"hub returned HTTP {status}"
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "certificate verification failed"
    if isinstance(exc, ssl.SSLError):
        return "TLS failure"
    if isinstance(exc, TimeoutError):
        return f"no response within the {HUB_DEADLINE_SECONDS}-second deadline"
    if isinstance(exc, ConnectionRefusedError):
        return "connection refused"
    if isinstance(exc, socket.gaierror):
        return "hub name did not resolve"
    if isinstance(exc, ReviewError):
        return str(exc)
    return f"delivery failed ({type(exc).__name__})"


class HubPublisher:
    """Optional best-effort session summaries for a review hub.

    Configuration, ordering and diagnostics live in hub.json beside the session,
    outside its event stream. Publication never fails or delays a review command.
    """

    def __init__(self, session):
        self.session = session
        self.path = session.directory / "hub.json"
        self.lock_path = session.directory / ".hub-lock"

    def read(self):
        value = read_json(self.path)
        return value if isinstance(value, dict) and value.get("schema") == HUB_METADATA else None

    def configure(self, choice):
        """Apply serve's --hub/--no-hub/environment choice.

        None keeps the saved choice (a destination or an explicit disable); without
        one, or when the saved destination came from the machine file, the machine
        default applies. A missing machine file leaves unconfigured sessions untouched.
        """
        machine = None
        if choice is None:
            machine = machine_hub()[0]
            if machine is None and not self.path.exists():
                return
        try:
            with lock(self.lock_path, 1):
                state = self.session.head()
                meta = self.read()
                mine = meta if meta and meta.get("session") == state["id"] else None
                fresh = {"schema": HUB_METADATA, "session": state["id"], "publication_revision": 0, "served": False}
                if choice == ("disable", None):
                    # Cancels pending delivery. A request already sent is not retracted.
                    if mine is None:
                        # Saved only when there is a machine default for it to outrank.
                        if not machine_file_present():
                            return
                        meta = fresh
                    elif not meta.get("hub") and "source" not in meta:
                        return  # Already explicitly disabled.
                    meta["hub"] = None
                    meta.pop("source", None)
                    meta.pop("warning", None)
                elif choice is not None:
                    meta = mine or fresh
                    meta["hub"] = choice[1]
                    meta.pop("source", None)
                elif mine is not None and mine.get("source") != "machine":
                    if not mine.get("hub"):
                        return  # A saved explicit disable outranks the machine default.
                elif machine is not None:
                    meta = mine or fresh
                    if meta.get("hub") != machine:
                        meta.pop("warning", None)
                    meta["hub"] = machine
                    meta["source"] = "machine"
                elif mine is not None and mine.get("hub"):
                    # The machine default this followed is gone or invalid.
                    mine["hub"] = None
                    mine.pop("warning", None)
                else:
                    return
                # A new request makes a running host resend the current snapshot.
                meta["requested_at"] = now()
                atomic_json(self.path, meta)
        except (ReviewError, OSError, ValueError):
            pass

    def assign(self, url=None, served=False, harness=None, force=False):
        """Persist the current snapshot under a larger revision when it changed.

        The revision is assigned while holding the publisher lock and reading the
        committed session, so no concurrent publisher numbers an older snapshot higher.
        Returns (destination, record) to send, or None.
        """
        with lock(self.lock_path, 1):
            meta = self.read()
            if not meta or not meta.get("hub"):
                return None
            state, counts = self.session.publication_snapshot()
            if meta.get("session") != state["id"]:
                return None
            before = json.dumps(meta, sort_keys=True)
            if served:
                meta["served"] = True
            if harness:
                meta["harness"] = harness
            if meta.get("served"):
                if not meta.get("repo"):
                    meta["repo"] = repository_label(self.session.root)
                url = url if isinstance(url, str) and url.startswith("https://") and "#token=" in url else None
                current = {"schema": HUB_RECORD, "session_id": state["id"], "repo": meta["repo"],
                           "machine": socket.gethostname()[:HUB_LABEL_LIMIT], "harness": meta.get("harness", "unknown"),
                           "url": url, "state": hub_state(state, counts, url), "counts": counts,
                           "sequence": state["sequence"]}
                previous = {k: v for k, v in (meta.get("record") or {}).items() if k not in ("publication_revision", "updated_at")}
                if previous != current:
                    meta["publication_revision"] = meta.get("publication_revision", 0) + 1
                    meta["record"] = {**current, "publication_revision": meta["publication_revision"], "updated_at": now()}
                    force = True
            if json.dumps(meta, sort_keys=True) != before:
                atomic_json(self.path, meta)
            return (meta["hub"], meta["record"]) if force and meta.get("served") else None

    def deliver(self, destination, record):
        try:
            status = put_record(destination, record)
            problem = None if 200 <= status < 300 else delivery_problem(status=status)
        except (OSError, ValueError, ReviewError) as exc:
            problem = delivery_problem(exc)
        try:
            with lock(self.lock_path, 1):
                meta = self.read()
                if not meta or meta.get("hub") != destination:
                    return  # Disabled or redirected since this attempt began.
                if problem:
                    meta["warning"] = {"time": now(), "message": f"hub {destination}: {problem}"}
                elif record["publication_revision"] >= meta.get("publication_revision", 0):
                    meta.pop("warning", None)
                else:
                    return
                atomic_json(self.path, meta)
        except (ReviewError, OSError, ValueError):
            pass

    def publish(self, url=None, **options):
        """Assign and send once, swallowing every publisher failure."""
        try:
            pending = self.assign(url, **options)
        except (ReviewError, OSError, ValueError, KeyError, TypeError):
            return
        if pending:
            self.deliver(*pending)

    def warning(self, session_id):
        try:
            meta = self.read() if self.path.exists() else None
            if meta and meta.get("warning"):
                return meta["warning"]
            if meta and meta.get("session") == session_id and meta.get("source") != "machine":
                return None  # An explicit session choice; the machine file is irrelevant.
        except (OSError, ValueError):
            return None
        if not machine_file_present():
            return None
        problem = machine_hub()[1]
        return {"time": now(), "message": f"machine hub config: {problem}; nothing is published from it"} if problem else None


def publish_after_command(session):
    """A mutating CLI command makes one bounded attempt only when no host is running."""
    publisher = HubPublisher(session)
    try:
        meta = publisher.read() if publisher.path.exists() else None
        if not meta or not meta.get("hub") or not meta.get("served"):
            return
        state = session.head()
        if state.get("hosted"):
            return
        host = state.get("host")
        if host:
            try:
                if host_request(host, "/api/ping").get("token") == host["token"]:
                    return  # The running host publishes this committed change.
            except (OSError, ValueError, AttributeError):
                pass
    except (ReviewError, OSError, ValueError):
        return
    publisher.publish()


class HubWorker(threading.Thread):
    """The host's single bounded publisher; it coalesces to the latest snapshot."""

    def __init__(self, session, public):
        super().__init__(daemon=True)
        self.publisher = HubPublisher(session)
        self.public = public
        self.harness = serving_harness()
        self.wake = threading.Event()
        self.stopping = threading.Event()
        # Once finish() holds this, no live snapshot can be numbered after the stopped one.
        self.guard = threading.Lock()

    def stamps(self):
        result = []
        for path in (self.publisher.session.active_path, self.publisher.path):
            try:
                result.append(path.stat().st_mtime_ns)
            except OSError:
                result.append(None)
        return tuple(result)

    def run(self):
        seen, config, last = None, None, time.monotonic()
        while not self.stopping.is_set():
            self.wake.wait(.25)
            self.wake.clear()
            if self.stopping.is_set():
                return
            url = self.public.get("url")
            heartbeat = url is not None and time.monotonic() - last >= heartbeat_seconds()
            key = (self.stamps(), url)
            if key == seen and not heartbeat:
                continue
            seen = key
            try:
                meta = self.publisher.read() if key[0][1] is not None else None
            except (OSError, ValueError):
                meta = None
            if not meta or not meta.get("hub"):
                config = None
                continue
            requested = (meta["hub"], meta.get("requested_at"))
            try:
                with self.guard:
                    if self.stopping.is_set():
                        return
                    pending = self.publisher.assign(url, served=url is not None, harness=self.harness if url else None,
                                                    force=heartbeat or requested != config)
            except (ReviewError, OSError, ValueError, KeyError, TypeError):
                continue
            config = requested
            if pending:
                last = time.monotonic()
                self.publisher.deliver(*pending)

    def finish(self):
        """Attempt one final stopped snapshot, spending at most one delivery deadline."""
        with self.guard:
            self.stopping.set()
        self.wake.set()
        self.publisher.publish()
        self.join(timeout=.5)


def host_request(host, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{host['port']}{path}", data=data, headers={"Authorization": f"Bearer {host['token']}", "Content-Type": "application/json", "Origin": f"http://127.0.0.1:{host['port']}"})
    with urllib.request.urlopen(request, timeout=2) as response:
        return json.loads(response.read())


class TailscaleServe:
    """Own one CLI foreground session, never the node's persistent configuration."""

    def __init__(self, executable, port):
        self.executable = executable
        self.port = port
        self.process = None
        self.logs = tempfile.TemporaryDirectory(prefix="attended-review-tailscale-")
        self.log_path = Path(self.logs.name) / "serve.log"
        self.output = self.log_path.open("wb")
        self.session_id = None

    def query(self, *args):
        try:
            result = subprocess.run([self.executable, *args], stdin=subprocess.DEVNULL,
                                    capture_output=True, text=True, timeout=3)
        except subprocess.TimeoutExpired as exc:
            raise ReviewError("Tailscale status timed out") from exc
        if result.returncode:
            raise ReviewError(f"Tailscale status failed: {result.stderr.strip()}")
        value = json.loads(result.stdout)
        if not isinstance(value, dict):
            raise ReviewError("Unsupported Tailscale status response")
        return value

    def log(self):
        with self.log_path.open("rb") as stream:
            stream.seek(max(0, self.log_path.stat().st_size - 6000))
            return stream.read().decode("utf-8", errors="replace").strip()

    @staticmethod
    def occupied(config, port):
        # Inspect both persistent and every foreground/VIP mapping. Conservatively
        # refuse any use of this port rather than replacing even a sibling path.
        for key in ("TCP", "Web", "AllowFunnel"):
            mappings = config.get(key) or {}
            if not isinstance(mappings, dict):
                raise ReviewError("Unsupported Tailscale Serve configuration")
            if any(str(entry).rsplit(":", 1)[-1] == str(port) for entry in mappings):
                return True
        for key in ("Foreground", "Services"):
            children = config.get(key) or {}
            if not isinstance(children, dict):
                raise ReviewError("Unsupported Tailscale Serve configuration")
            for child in children.values():
                if not isinstance(child, dict):
                    raise ReviewError("Unsupported Tailscale Serve configuration")
                if TailscaleServe.occupied(child, port):
                    return True
        return False

    def start(self, local_port):
        config = self.query("serve", "status", "--json")
        if self.occupied(config, self.port):
            raise ReviewError(f"Tailscale port {self.port} already has a mapping; choose another --tailscale-port")
        status = self.query("status", "--json")
        node = status.get("Self")
        if not isinstance(node, dict):
            raise ReviewError("Tailscale must provide this node's status")
        dns = node.get("DNSName", "")
        if not isinstance(dns, str):
            raise ReviewError("Tailscale must provide this node's full ts.net DNS name")
        dns = dns.rstrip(".")
        if status.get("BackendState") != "Running" or not node.get("Online"):
            raise ReviewError("Tailscale must already be running and online")
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.ts\.net", dns):
            raise ReviewError("Tailscale must provide this node's full ts.net DNS name")
        self.authority = dns + (f":{self.port}" if self.port != 443 else "")
        self.origin = f"https://{self.authority}"
        target = f"http://127.0.0.1:{local_port}"
        self.process = subprocess.Popen(
            [self.executable, "serve", "--bg=false", f"--https={self.port}", target],
            stdin=subprocess.DEVNULL, stdout=self.output, stderr=subprocess.STDOUT,
            start_new_session=os.name != "nt")
        deadline = time.monotonic() + 8
        previous = set((config.get("Foreground") or {}))
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise ReviewError(f"Tailscale Serve exited before readiness: {self.log()}")
            log = self.log()
            if "https://login.tailscale.com/" in log:
                raise ReviewError(f"Tailscale requires human consent; no settings were enabled: {log}")
            current = self.query("serve", "status", "--json")
            foreground = current.get("Foreground") or {}
            if not isinstance(foreground, dict) or any(not isinstance(owned, dict) for owned in foreground.values()):
                raise ReviewError("Unsupported Tailscale foreground configuration")
            for identity, owned in foreground.items():
                web = owned.get("Web") or {}
                if not isinstance(web, dict):
                    raise ReviewError("Unsupported Tailscale foreground configuration")
                endpoint = web.get(f"{dns}:{self.port}") or {}
                if not isinstance(endpoint, dict):
                    raise ReviewError("Unsupported Tailscale foreground configuration")
                handlers = endpoint.get("Handlers")
                if (identity not in previous and handlers == {"/": {"Proxy": target}}
                        and (owned.get("TCP") or {}).get(str(self.port)) == {"HTTPS": True}
                        and not owned.get("AllowFunnel")):
                    self.session_id = identity
                    others = {**current, "Foreground": {key: value for key, value in current["Foreground"].items() if key != identity}}
                    if self.occupied(others, self.port):
                        raise ReviewError(f"Tailscale port {self.port} was claimed concurrently; owned route will be stopped")
                    return
            time.sleep(.1)
        raise ReviewError(f"Tailscale Serve did not register the expected foreground route: {self.log()}")

    def close(self):
        try:
            if self.process is None:
                return
            if self.process.poll() is None:
                if os.name == "nt":
                    self.process.terminate()
                else:
                    # Include shell launchers: Serve handles Ctrl+C by closing
                    # its foreground watcher. This group belongs to this host.
                    os.killpg(self.process.pid, signal.SIGINT)
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        self.process.kill()
                    else:
                        os.killpg(self.process.pid, signal.SIGKILL)
                    self.process.wait(timeout=3)
            else:
                self.process.wait()
            # Removal belongs to Tailscale's foreground-session lifetime. Never
            # run reset/off against configuration another owner may now use.
            if self.session_id:
                # The daemon can retain a foreground mapping briefly after its
                # CLI exits. Allow eventual removal of this exact session only.
                deadline = time.monotonic() + 8
                while True:
                    if self.session_id not in (self.query("serve", "status", "--json").get("Foreground") or {}):
                        return
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise ReviewError(f"Tailscale foreground session {self.session_id} still appears; inspect serve status before retrying")
                    time.sleep(min(.1, remaining))
        finally:
            self.output.close()
            self.logs.cleanup()


def serve(session, tailscale=False, tailscale_port=None, tailscale_bin="tailscale", hub=None):
    session.require_local(session.head())
    if tailscale_port is not None and (not tailscale or not 1 <= tailscale_port <= 65535):
        raise ReviewError("--tailscale-port requires --tailscale and a port between 1 and 65535")
    token = secrets.token_urlsafe(32)
    transport = None
    transport_ready = threading.Event()
    # Only the registered HTTPS capability is ever published, never the loopback URL.
    public = {"url": None}
    publisher = None
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def answer(self, status, value, content_type="application/json"):
            body = json.dumps(value).encode() if content_type == "application/json" else value.encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type + "; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; media-src data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                # The page went away (reloaded or closed) before reading the
                # reply. Nothing is lost: an intake was already published.
                self.close_connection = True

        def permitted(self):
            expected = f"127.0.0.1:{self.server.server_port}"
            authority = self.headers.get("Host")
            remote = self.server.remote
            allowed_origin = f"http://{expected}"
            if remote:
                if not transport_ready.is_set():
                    self.answer(403, {"error": "Transport is starting or stopping"})
                    return False
                expected = transport.authority
                allowed_origin = transport.origin
            if authority != expected:
                self.answer(403, {"error": "Unexpected host"})
                return False
            origin = self.headers.get("Origin")
            if (origin is not None or remote and self.command == "POST") and origin != allowed_origin:
                self.answer(403, {"error": "Unexpected origin"})
                return False
            if remote and urllib.parse.urlsplit(self.path).path in {"/api/ping", "/api/stop"}:
                self.answer(403, {"error": "Local control endpoint"})
                return False
            if self.path != "/" and not secrets.compare_digest(self.headers.get("Authorization", ""), f"Bearer {token}"):
                self.answer(403, {"error": "Missing session token"})
                return False
            return True

        def do_GET(self):
            if not self.permitted():
                return
            try:
                self.get_review()
            except (ReviewError, OSError, ValueError) as exc:
                self.answer(400, {"error": str(exc)})

        def get_review(self):
            parsed = urllib.parse.urlsplit(self.path)
            query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
            if self.path == "/":
                html = review_page()
                html = html.replace("/*INDEXED*/false", "true") if session.indexed else html
                self.answer(200, html, "text/html")
            elif self.path == "/api/ping":
                self.answer(200, {"token": token})
            elif parsed.path == "/api/status":
                if (set(query) - {"after", "material"} or any(len(v) != 1 for v in query.values())
                        or query.get("material", ["include"])[0] not in ("include", "omit")
                        or not re.fullmatch(r"\d{1,18}", query.get("after", ["0"])[0])):
                    raise ReviewError("status takes after=SEQUENCE and material=include|omit")
                after = int(query["after"][0]) if "after" in query else None
                default_material = "omit" if session.indexed else "include"
                self.answer(200, session.page_status(after, query.get("material", [default_material])[0] == "include"))
            elif session.indexed and parsed.path == "/api/changes":
                if (set(query) - {"after", "limit"} or any(len(v) != 1 for v in query.values())
                        or not re.fullmatch(r"\d{1,18}", query.get("after", [""])[0])
                        or not re.fullmatch(r"[1-9]\d{0,2}", query.get("limit", ["100"])[0])):
                    raise ReviewError("changes takes after=SEQUENCE and optional limit=1..200")
                limit = int(query.get("limit", ["100"])[0])
                if limit > 200:
                    raise ReviewError("changes limit must be at most 200")
                self.answer(200, session.changes(int(query["after"][0]), limit))
            elif session.indexed and parsed.path == "/api/card-material":
                if (set(query) != {"id", "fingerprint"} or any(len(v) != 1 for v in query.values())
                        or not re.fullmatch(r"[0-9a-f]{64}", query["fingerprint"][0])):
                    raise ReviewError("card material requires id and fingerprint")
                self.answer(200, session.card_material(query["id"][0], query["fingerprint"][0]))
            else:
                self.answer(404, {"error": "Unknown endpoint"})

        def do_POST(self):
            if not self.permitted():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAXIMUM_REQUEST_BYTES:
                    raise ReviewError("Request must be between 1 byte and the intake bound")
                value = json.loads(self.rfile.read(length))
                if not isinstance(value, dict):
                    raise ReviewError("Request must be a JSON object")
                if self.path == "/api/decisions":
                    result = session.intake(value)
                elif self.path == "/api/pause":
                    result = session.pause()
                elif self.path == "/api/hand-back":
                    result = session.hand_back()
                elif self.path == "/api/start":
                    result = session.pause(False, interrupt=bool(value.get("interrupt", True)))
                elif self.path == "/api/stop":
                    result = {"stopped": True}
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                else:
                    self.answer(404, {"error": "Unknown endpoint"})
                    return
                self.answer(200, result)
                if publisher:
                    publisher.wake.set()
            except (ReviewError, ValueError, TypeError) as exc:
                self.answer(400, {"error": str(exc)})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.remote = False
    host = {"port": server.server_port, "token": token, "pid": os.getpid(), "hostname": socket.gethostname()}
    host["url"] = f"http://127.0.0.1:{host['port']}/#token={token}"
    host["local_url"] = host["url"]
    attached = None
    with session.local_edit() as state:
        if state is None:
            server.server_close()
            raise ReviewError("No session")
        previous = state.get("host")
        if previous:
            try:
                ping = host_request(previous, "/api/ping")
            except (OSError, ValueError):
                ping = None
            if isinstance(ping, dict) and ping.get("token") == previous["token"]:
                server.server_close()
                prior_transport = previous.get("tailscale")
                if tailscale and (not prior_transport or tailscale_port is not None and prior_transport["port"] != tailscale_port):
                    raise ReviewError("Existing host has a different transport; stop it locally before restarting with --tailscale")
                attached = previous
        if attached is None:
            state["host"] = host
    # Outside review locks; the running host picks up the saved choice.
    HubPublisher(session).configure(hub)
    if attached is not None:
        print(json.dumps({"attached": True, **attached}), flush=True)
        return
    publisher = HubWorker(session, public)
    publisher.start()
    servers = [server]
    if tailscale:
        # A distinct loopback listener makes local control unreachable through
        # Serve even when a remote caller forges the original Host header.
        proxy = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        proxy.remote = True
        servers.append(proxy)
    workers = [threading.Thread(target=item.serve_forever, kwargs={"poll_interval": .1}) for item in servers]
    def interrupted(*_):
        raise KeyboardInterrupt
    previous_term = signal.signal(signal.SIGTERM, interrupted)
    for worker in workers:
        worker.start()
    try:
        if tailscale:
            transport = TailscaleServe(tailscale_bin, tailscale_port or server.server_port)
            transport.start(proxy.server_port)
            transport_ready.set()
            host["url"] = f"{transport.origin}/#token={token}"
            host["tailscale"] = {"origin": transport.origin, "port": transport.port,
                                 "foreground_session": transport.session_id, "pid": transport.process.pid}
            with session.local_edit() as state:
                state["host"] = host
            public["url"] = host["url"]
            publisher.wake.set()
        print(json.dumps({"hosting": True, **host}), flush=True)
        while workers[0].is_alive():
            workers[0].join(timeout=.2)
            if transport and transport.process.poll() is not None:
                raise ReviewError(f"Tailscale Serve stopped; reopen serve to resume: {transport.log()}")
    finally:
        transport_ready.clear()
        public["url"] = None
        for item in servers:
            item.shutdown()
        for worker in workers:
            worker.join()
        for item in servers:
            item.server_close()
        signal.signal(signal.SIGTERM, previous_term)
        try:
            if transport:
                transport.close()
        finally:
            try:
                with session.local_edit() as state:
                    if state and (state.get("host") or {}).get("token") == token:
                        state["host"] = None
            finally:
                publisher.finish()


PUBLISHING_COMMANDS = {"init", "prepare", "ready", "observe", "import", "start", "pause", "hand-back", "resume-development"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=os.getcwd())
    parser.add_argument("--state", help="External session directory; source checks and preparation retain --repo-root")
    parser.add_argument("--registry", help="Shared resource registry; all drivers using a resource must use the same registry")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    p.add_argument("--manifest", required=True)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--hosted", dest="hosted", action="store_const", const=True,
                      help="Select hub-hosted decisions for a new session")
    mode.add_argument("--legacy", dest="hosted", action="store_const", const=False,
                      help="Select local decisions and optional pass-through publication for a new session")
    sub.add_parser("check", help="Report question-rule violations without touching a session; exit 1 when init would refuse").add_argument("--manifest", required=True)
    sub.add_parser("project-config", help="Show this checkout's default review mode and hosted producer route")
    sub.add_parser("sound-examples").add_argument("--output", required=True)
    p = sub.add_parser("status"); p.add_argument("--after", type=int); p.add_argument("--full", action="store_true")
    p = sub.add_parser("prepare"); p.add_argument("--candidate", action="append"); p.add_argument("--include-slow", action="store_true"); p.add_argument("--max-items", type=int)
    p = sub.add_parser("ready"); p.add_argument("candidate"); p.add_argument("--evidence", required=True)
    p = sub.add_parser("observe"); p.add_argument("candidate"); p.add_argument("--evidence", required=True)
    sub.add_parser("import").add_argument("--file", required=True, help="JSON path or - for stdin")
    sub.add_parser("html").add_argument("--output", required=True)
    sub.add_parser("pause")
    sub.add_parser("hand-back")
    p = sub.add_parser("wait", help="Block until the reviewer hands back or decides; the host owns driver continuation"); p.add_argument("--after", type=int, help="Sequence cursor; defaults to the current sequence"); p.add_argument("--kind", action="append", default=[], help="Event kind to wait for (repeatable); default handed-back and decision"); p.add_argument("--timeout", type=float, help="Seconds before giving up with exit 1 and the current sequence")
    p = sub.add_parser("start"); p.add_argument("--keep-preparing", action="store_true")
    p = sub.add_parser("resume-development"); p.add_argument("--paths", nargs="*", default=[]); p.add_argument("--resources", nargs="*", default=[]); p.add_argument("--candidate", action="append", default=[]); p.add_argument("--all", action="store_true"); p.add_argument("--preparation-stopped", action="store_true", help="Recovery attestation: driver has verified the interrupted preparation command tree is stopped")
    p = sub.add_parser("conflicts"); p.add_argument("--paths", nargs="*", default=[]); p.add_argument("--resources", nargs="*", default=[])
    p = sub.add_parser("serve")
    p.add_argument("--tailscale", action="store_true", help="Private HTTPS transport using an owned foreground Tailscale Serve session (default for legacy reviews)")
    p.add_argument("--tailscale-port", type=int, help="Unused HTTPS port on this node; defaults to the loopback host's ephemeral port")
    p.add_argument("--tailscale-bin", default="tailscale", help="Tailscale executable path")
    destination = p.add_mutually_exclusive_group()
    destination.add_argument("--hub", help="Publish private session summaries to this Tailscale Serve HTTPS origin; saved for later commands")
    destination.add_argument("--no-hub", action="store_true", help="Disable and clear hub publication for this session, overriding ATTENDED_REVIEW_HUB and the machine default")
    sub.add_parser("stop")
    p = sub.add_parser("hub-config", help="Machine-wide default hub for every session served on this machine; no session needed")
    action = p.add_subparsers(dest="action", required=True)
    action.add_parser("set", help="Save ORIGIN as this user's default hub").add_argument("url", metavar="ORIGIN")
    action.add_parser("show", help="Report the file location and its validated origin")
    action.add_parser("clear", help="Remove the machine default")
    from hosted_review import add_commands, describe_project, run as run_hosted
    add_commands(sub)
    args = parser.parse_args(argv)
    session = None
    command = args.command
    try:
        if command == "hub-config":
            print(json.dumps(hub_config(args.action, getattr(args, "url", None))))
            return 0
        if command == "project-config":
            print(json.dumps(describe_project(Path(args.repo_root).resolve(), hub_origin)))
            return 0
        if command == "check":
            report = question_report(manifest(read_json(Path(args.manifest))))
            print(json.dumps(report))
            return 1 if report["refused"] else 0
        session = open_session(args.repo_root, args.registry, args.state, initialize=command == "init")
        if command == "init": result = session.initialize(read_json(Path(args.manifest)), hosted=args.hosted)
        elif command in {"hosted-publish", "hosted-poll"}:
            result = run_hosted(session, args, hub_origin, canonical)
        elif command == "sound-examples": result = export_sounds(session, args.output)
        elif command == "status": result = session.status(args.after, args.full)
        elif command == "prepare": result = session.prepare(args.candidate, args.include_slow, args.max_items)
        elif command == "ready": session.ready(args.candidate, args.evidence); result = session.status()
        elif command == "observe": result = session.observe(args.candidate, args.evidence)
        elif command == "import": result = session.intake(json.load(sys.stdin) if args.file == "-" else read_json(Path(args.file)))
        elif command == "html": result = session.html(args.output)
        elif command == "pause": result = session.pause()
        elif command == "hand-back": result = session.hand_back()
        elif command == "wait": result = session.wait(args.after, args.kind, args.timeout)
        elif command == "start": result = session.pause(False, not args.keep_preparing)
        elif command == "resume-development": result = session.resume_development(args.paths, args.resources, args.candidate, args.all, args.preparation_stopped)
        elif command == "conflicts": result = session.conflicts(args.paths, args.resources)
        elif command == "serve":
            hub = ("disable", None) if args.no_hub else None
            if not args.no_hub and (args.hub is not None or os.environ.get("ATTENDED_REVIEW_HUB")):
                hub = ("set", hub_origin(args.hub if args.hub is not None else os.environ["ATTENDED_REVIEW_HUB"]))
            if session.indexed:
                session.recover_export()
            serve(session, args.tailscale, args.tailscale_port, args.tailscale_bin, hub)
            return 0
        elif command == "stop":
            host = session.head().get("host")
            result = host_request(host, "/api/stop", {}) if host else {"stopped": False, "reason": "No host"}
        print(json.dumps(result))
        return 0
    except KeyboardInterrupt:
        if command in {"hosted-publish", "hosted-poll"}:
            print(json.dumps({"error": "Hosted command interrupted; retry from the saved session"}), file=sys.stderr)
            return 130
        return 0
    except (ReviewError, OSError, ValueError) as exc:
        failure = {"error": str(exc)}
        if isinstance(exc, ManifestRefused):
            failure.update(exc.report)
        if isinstance(exc, WaitTimeout):
            failure["sequence"] = exc.sequence
        print(json.dumps(failure), file=sys.stderr)
        return 1
    finally:
        # After output: committed changes, including failures and cancellation.
        if session is not None and command in PUBLISHING_COMMANDS:
            publish_after_command(session)


if __name__ == "__main__":
    raise SystemExit(main())
