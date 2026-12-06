"""A rule set over the bundled corpus that uses every declared kind once.

It is both a test fixture and a worked example of a consumer rule table.
"""

from __future__ import annotations

from cpp_architecture_rules import cmake_text
from cpp_architecture_rules.engine import RuleSet
from cpp_architecture_rules.rules import (
    CMakeForbid,
    CMakeRequire,
    Count,
    EffectOwner,
    Exists,
    Forbid,
    Lit,
    OnlyFiles,
    Procedure,
    Require,
    Sha256,
)

SOURCES = ("src/**/*.cpp", "src/**/*.hpp")
RUNNER = "src/host/src/process_runner.cpp"
RUNNER_HEADER = "src/host/src/process_runner.hpp"
PINNED = "src/core/include/demo/core/pinned.hpp"
PINNED_SHA256 = "8c3738972ec470fa6d8760eeb163845daec95d62483b2c43a8818686dbdf8a94"


def headers_have_pragma_once(context, rule):
    for path in context.scope(("src/**/*.hpp",)):
        code = context.read_view(path, "code")
        if code is not None and "#pragma once" not in code:
            yield f"{path} has no #pragma once"


def host_links_only_declared_targets(context, rule):
    text = context.read_view("src/host/CMakeLists.txt", "raw") or ""
    for invocation in cmake_text.invocations(text, "target_link_libraries", "demo_host"):
        for argument in invocation.arguments[1:]:
            if argument not in ("PRIVATE", "PUBLIC", "INTERFACE", "demo_core", "Qt6::Core"):
                yield f"demo_host links undeclared target {argument}"


def build() -> RuleSet:
    rules = RuleSet("sample", ("src",))
    rules.extend(
        [
            EffectOwner(
                id="process.owner",
                scope=SOURCES,
                view="code",
                pattern=r"\bQProcess\b",
                requires=("QProcess",),
                effect="QProcess",
                owners=(RUNNER, RUNNER_HEADER),
                message="{effect} ownership violation in {path}; only {owners} may use it",
            ),
            Forbid(
                id="core.no-qt-include",
                scope=("src/core/**",),
                exclude=("src/core/CMakeLists.txt",),
                view="bare",
                pattern=r"#[ \t]*include[ \t]*[<\"]Q",
                requires=("include",),
                message="Functional core includes Qt in {path}: {match}",
            ),
            Forbid(
                id="ui.no-raw-process-name",
                scope=("src/ui/**/*.cpp",),
                view="raw",
                pattern=Lit("QProcess::start"),
                message="{path} names {match}",
            ),
            Require(
                id="runner.merged-channels",
                path=RUNNER,
                view="code_compact",
                pattern=Lit("process.setProcessChannelMode(QProcess::MergedChannels);"),
                message="{path} must merge the tool's channels",
            ),
            Count(
                id="runner.one-process",
                path=RUNNER,
                view="code",
                pattern=Lit("QProcess process;"),
                expected=1,
                message="{path} constructs {count} processes; expected {expected}",
            ),
            Exists(
                id="core.cmake-exists",
                path="src/core/CMakeLists.txt",
                message="{path} is missing",
            ),
            Sha256(
                id="core.pinned-header",
                path=PINNED,
                digest=PINNED_SHA256,
                message="{path} changed: sha256 {actual}, pinned {expected}",
            ),
            OnlyFiles(
                id="host.waiters",
                scope=SOURCES,
                view="code",
                pattern=Lit("waitForFinished"),
                expected=frozenset({RUNNER}),
                message="{path} waits for a process; only {expected} may",
                missing_message="{path} no longer waits for its process",
            ),
            CMakeRequire(
                id="host.links-qt-core",
                path="src/host/CMakeLists.txt",
                command="target_link_libraries",
                target="demo_host",
                pattern=Lit("Qt6::Core"),
                message="{path}: {target} must link Qt6::Core",
            ),
            CMakeForbid(
                id="core.links-no-qt",
                path="src/core/CMakeLists.txt",
                command="target_link_libraries",
                target="demo_core",
                pattern=r"\bQt[0-9]*::",
                message="{path}: {target} links {match}",
            ),
            Procedure(
                id="headers.pragma-once",
                function=headers_have_pragma_once,
            ),
            Procedure(
                id="host.declared-links",
                function=host_links_only_declared_targets,
                needs=("src/host/CMakeLists.txt",),
            ),
        ]
    )
    return rules
