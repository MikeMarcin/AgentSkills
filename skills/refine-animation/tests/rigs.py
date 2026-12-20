"""Synthetic metres, Y up, Z forward. These thresholds and maps belong to this exercise."""

from refine_animation import digest, encode

MARKER = [.15, 1.34, .76]
PAD = [-.11, 0, .20]
SOURCE = dict(id="hinge-biped/1", kind="hinge", arm=[.34, .35], leg=[.46, .45],
              names=dict(root="origin", body="pelvis", shoulder="clavicle", tip="hand",
                         plant="left", rear="right"))
CEDAR = dict(id="small/1", kind="hinge", arm=[.34, .28], leg=[.46, .45],
             names=dict(root="base", body="hips", shoulder="arm_socket", tip="palm",
                        plant="leading", rear="trailing"))
REED = dict(id="mechanism/1", kind="tripod",
            names=dict(root="pivot", body="box", tip="tool", plant="padA", rear="padB", third="padC"))


def performance():
    keys = {
        "origin": [[0, 0, 0, 0]],
        "pelvis": [[0, 0, .85, -.06], [4, -.03, .76, -.04], [6, -.05, .81, .02],
                   [12, -.08, .83, .10], [15, -.07, .80, .12], [22, 0, .84, .03]],
        "clavicle": [[0, .15, 1.37, -.07], [4, .15, 1.27, -.08], [6, .15, 1.32, 0],
                      [12, .15, 1.37, .12], [15, .15, 1.34, .16], [22, .15, 1.36, .04]],
        "hand": [[0, .15, .94, .12], [4, .15, .99, .04], [6, .15, 1.10, .18],
                 [12, *MARKER], [15, .15, 1.29, .80], [22, .15, 1, .19]],
        "left": [[0, -.11, 0, -.16], [3, -.11, .12, .02], [6, *PAD], [16, *PAD]],
        "right": [[0, .11, 0, -.16]],
    }
    return encode(dict(rig=SOURCE, curves=keys, count=25, track="weight-shift",
                       timebase=dict(numerator=1, denominator=24)))


def edit_plan(target):
    plan = dict(revision="step-v1", source_sha256=digest(performance()),
                source_rest=digest(SOURCE), target_rest=digest(target),
                brief="step on 6, touch on 12, follow through on 15, settle on 22", edits={})
    if target["kind"] == "hinge":
        plan.update(route="retarget", map={name: target["names"][role]
                                         for role, name in SOURCE["names"].items()})
        # Shift the shoulder forward through extension to compensate for the shorter forearm.
        plan["edits"]["arm_socket"] = [[0, .15, 1.37, -.07], [4, .15, 1.27, -.08],
                                      [6, .15, 1.32, 0], [12, .15, 1.37, .18],
                                      [15, .15, 1.34, .22], [22, .15, 1.36, .04]]
    else:
        plan.update(route="hand-key", exceptions=["no wrist chain", "third support", "sliding tool"],
                    beats={
                        "pivot": [[0, 0, 0, 0]],
                        "box": [[0, 0, .74, -.04], [4, 0, .58, -.08], [6, 0, .65, 0],
                                [12, 0, .95, .09], [15, 0, .84, .11], [22, 0, .74, .03]],
                        "tool": [[0, .15, .91, .14], [4, .15, .78, .08], [6, .15, .90, .24],
                                 [12, *MARKER], [15, .15, 1.32, .81], [22, .15, .91, .18]],
                        "padA": [[0, -.11, 0, -.08], [3, -.11, .09, .06], [6, *PAD], [16, *PAD]],
                        "padB": [[0, .24, 0, -.18]],
                        "padC": [[0, -.23, 0, -.21]],
                    })
    return plan
