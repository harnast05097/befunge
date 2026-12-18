"""Точка входа и интерфейс командной строки."""

import argparse
import sys
from pathlib import Path
from typing import Optional

from .debugger import run_debugger
from .interpreter import Befunge


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a Befunge-93 program.")
    parser.add_argument("program", type=Path)
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Start the interactive debugger",
    )
    args = parser.parse_args(argv)
    try:
        vm = Befunge(args.program.read_text(encoding="ascii"))
        if args.debug:
            step_device = "CONIN$" if sys.platform == "win32" else "/dev/tty"
            with open(step_device, encoding="utf-8") as command_input:
                run_debugger(vm, command_input)
        else:
            vm.run()
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())