"""Дебаггер Befunge-93."""

from typing import Optional, TextIO

from .interpreter import Befunge, H, W

DIRECTION_COMMANDS = {
    (1, 0): ">",
    (-1, 0): "<",
    (0, -1): "^",
    (0, 1): "v",
}


def run_debugger(vm: Befunge, command_input: TextIO) -> None:
    """Выполняет пошаговую отладку и обрабатывает команды пользователя."""
    breakpoint: Optional[tuple[int, int]] = None
    steps = 0
    while not vm.halted:
        op = vm.field[vm.y][vm.x]
        if vm.string_mode and op != '"':
            operation = f"character {ord(op)} ({op})"
        elif op == " ":
            operation = "no operation"
        else:
            operation = op
        status = (
            ("Step", steps),
            ("Position", f"({vm.x}, {vm.y})"),
            ("Direction", DIRECTION_COMMANDS[(vm.dx, vm.dy)]),
            ("Command", operation),
            ("Stack", vm.stack),
            ("String mode", vm.string_mode),
            ("Breakpoint", breakpoint),
        )
        vm.stderr.write(
            "\n" + "\n".join(f"{label:<14}: {value}" for label, value in status)
            + "\nCommands: s = step, c = continue, r = reset\n"
            "          b x y = breakpoint, b off = remove, q = quit\n"
            "> "
        )
        vm.stderr.flush()
        line = command_input.readline()
        if not line:
            raise RuntimeError("debugger command input is closed")
        args = line.strip().lower().split()
        if not args:
            continue
        command = args[0]

        if command in {"s", "step"}:
            vm.step()
            steps += 1
        elif command in {"c", "continue"}:
            while not vm.halted:
                if breakpoint == (vm.x, vm.y):
                    vm.stderr.write("Stopped at breakpoint.\n")
                    break
                vm.step()
                steps += 1
        elif command in {"r", "reset"}:
            vm.reset()
            steps = 0
        elif command in {"b", "breakpoint"}:
            if len(args) == 2 and args[1] == "off":
                breakpoint = None
                vm.stderr.write("Breakpoint removed.\n")
            elif len(args) == 3:
                try:
                    x, y = int(args[1]), int(args[2])
                except ValueError:
                    vm.stderr.write("Breakpoint coordinates must be integers.\n")
                else:
                    if 0 <= x < W and 0 <= y < H:
                        breakpoint = (x, y)
                        vm.stderr.write(f"Breakpoint set at ({x}, {y}).\n")
                    else:
                        vm.stderr.write(
                            f"Coordinates must be within "
                            f"0..{W - 1}, 0..{H - 1}.\n"
                        )
            else:
                vm.stderr.write("Usage: b x y | b off\n")
            vm.stderr.flush()
        elif command in {"q", "quit", "exit"}:
            break
        else:
            vm.stderr.write(
                "Unknown command. Use s, c, r, b x y, b off or q.\n"
            )
            vm.stderr.flush()