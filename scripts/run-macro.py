#!/usr/bin/env python3
"""CLI runner invoked by Cinnamon custom keybindings to execute a saved macro."""

from __future__ import annotations

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from cinammon_addon.macros import execute_macro, find_macro_by_id, run_repeat_worker


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: run-macro.py [--repeat-worker] <macro_id>", file=sys.stderr)
        return 2

    worker_mode = False
    if sys.argv[1] == "--repeat-worker":
        if len(sys.argv) < 3:
            print("Usage: run-macro.py --repeat-worker <macro_id>", file=sys.stderr)
            return 2
        worker_mode = True
        macro_id = sys.argv[2]
    else:
        macro_id = sys.argv[1]

    macro = find_macro_by_id(macro_id)
    if macro is None:
        print(f"Macro not found: {macro_id}", file=sys.stderr)
        return 1
    if not macro.enabled:
        return 0

    if worker_mode:
        return run_repeat_worker(macro)

    ok, msg = execute_macro(macro)
    if not ok:
        print(msg, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
