"""Compact Befunge-93 interpreter."""

import argparse
import random
import sys
from pathlib import Path
from typing import Optional, TextIO

W, H = 80, 25
DIRS = ((1, 0), (-1, 0), (0, -1), (0, 1))
DIRECTION_COMMANDS = {
    (1, 0): ">",
    (-1, 0): "<",
    (0, -1): "^",
    (0, 1): "v",
}


class Reader:
    def __init__(self, stream: TextIO) -> None:
        self.stream, self.buf = stream, ""

    def char(self) -> int:
        c = self.buf or self.stream.read(1)
        self.buf = ""
        return ord(c) if c else -1

    def int(self) -> int:
        c = self.buf or self.stream.read(1)
        self.buf = ""
        while c and c.isspace():
            c = self.stream.read(1)
        if not c:
            return 0
        tok = [c]
        if c in "+-":
            c = self.stream.read(1)
            if not c or not c.isdigit():
                raise ValueError(f"invalid integer input: {''.join(tok)!r}")
            tok.append(c)
        elif not c.isdigit():
            raise ValueError(f"invalid integer input: {''.join(tok)!r}")
        while (c := self.stream.read(1)) and c.isdigit():
            tok.append(c)
        if c:
            self.buf = c
        try:
            return int("".join(tok))
        except ValueError as err:
            raise ValueError(
                f"invalid integer input: {''.join(tok)!r}"
            ) from err


class Befunge:
    def __init__(
        self,
        source: str,
        stdin: Optional[TextIO] = None,
        stdout: Optional[TextIO] = None,
        stderr: Optional[TextIO] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        lines = source.replace("\r\n", "\n").split("\n")
        if lines[-1] == "" and source.endswith("\n"):
            lines.pop()
        if len(lines) > H:
            raise ValueError(f"program exceeds {H} lines")
        if any(len(line) > W for line in lines):
            raise ValueError(f"line exceeds {W} chars")
        if any(
            ord(ch) > 127
            for line in lines
            for ch in line
        ):
            raise ValueError("source must be ASCII only")

        self.field = (
            [list(line.ljust(W)) for line in lines]
            + [[" "] * W for _ in range(H - len(lines))]
        )
        self._initial_field = [row.copy() for row in self.field]
        self.stdin = Reader(stdin if stdin is not None else sys.stdin)
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stderr = stderr if stderr is not None else sys.stderr
        self.rng = rng if rng is not None else random.Random()
        self._initial_rng_state = self.rng.getstate()
        self.stack: list[int] = []
        self.x = self.y = 0
        self.dx, self.dy = 1, 0
        self.string_mode = self.halted = False

    def reset(self) -> None:
        self.field = [row.copy() for row in self._initial_field]
        self.rng.setstate(self._initial_rng_state)
        self.stack.clear()
        self.x = self.y = 0
        self.dx, self.dy = 1, 0
        self.string_mode = self.halted = False

    def pop(self) -> int:
        return self.stack.pop() if self.stack else 0

    def move(self, n: int = 1) -> None:
        self.x = (self.x + self.dx * n) % W
        self.y = (self.y + self.dy * n) % H

    def turn(self, d: int) -> None:
        self.dx, self.dy = DIRS[d]

    def step(self) -> None:
        if self.halted:
            return
        op = self.field[self.y][self.x]
        if self.string_mode and op != '"':
            self.stack.append(ord(op))
        elif "0" <= op <= "9":
            self.stack.append(int(op))
        elif op == '"':
            self.string_mode = not self.string_mode
        elif op in "+-*`":
            b, a = self.pop(), self.pop()
            self.stack.append(
                a + b
                if op == "+"
                else a - b
                if op == "-"
                else a * b
                if op == "*"
                else int(a > b)
            )
        elif op in "/%":
            div, num = self.pop(), self.pop()
            if div == 0:
                is_interactive = getattr(
                    self.stdin.stream, "isatty", lambda: False
                )()
                if op == "/" and is_interactive:
                    self.stderr.write(
                        "Division by zero; enter a value: "
                    )
                    self.stderr.flush()
                self.stack.append(0 if op == "%" else self.stdin.int())
            else:
                self.stack.append(
                    num // div if op == "/" else num % div
                )
        elif op == "!":
            self.stack.append(int(self.pop() == 0))
        elif op in "><^v":
            self.turn("><^v".index(op))
        elif op == "?":
            self.turn(self.rng.randrange(4))
        elif op == "_":
            self.turn(0 if self.pop() == 0 else 1)
        elif op == "|":
            self.turn(3 if self.pop() == 0 else 2)
        elif op == ":":
            v = self.pop()
            self.stack.extend((v, v))
        elif op == "\\":
            a, b = self.pop(), self.pop()
            self.stack.extend((a, b))
        elif op == "$":
            self.pop()
        elif op == ".":
            self.stdout.write(f"{self.pop()} ")
            self.stdout.flush()
        elif op == ",":
            self.stdout.write(chr(self.pop() & 0xFF))
            self.stdout.flush()
        elif op == "#":
            self.move()
        elif op == "g":
            y, x = self.pop(), self.pop()
            inside_field = 0 <= x < W and 0 <= y < H
            value = ord(self.field[y][x]) if inside_field else 0
            self.stack.append(value)
        elif op == "p":
            y, x, v = self.pop(), self.pop(), self.pop()
            if 0 <= x < W and 0 <= y < H:
                self.field[y][x] = chr(v & 0xFF)
        elif op == "&":
            self.stack.append(self.stdin.int())
        elif op == "~":
            self.stack.append(self.stdin.char())
        elif op == "@":
            self.halted = True
            return
        self.move()

    def run(self, max_steps: Optional[int] = None) -> None:
        steps = 0
        while not self.halted:
            if max_steps is not None and steps >= max_steps:
                raise RuntimeError(f"exceeded {max_steps} steps")
            self.step()
            steps += 1


def run_debugger(vm: Befunge, command_input: TextIO) -> None:
    breakpoint: Optional[tuple[int, int]] = None
    steps = 0
    while not vm.halted:
        op = vm.field[vm.y][vm.x]
        if vm.string_mode and op != '"':
            operation = f"push char {ord(op)} ({op})"
        elif op == " ":
            operation = "no-op"
        else:
            operation = op
        status = (
            ("Step", steps),
            ("Position", f"({vm.x}, {vm.y})"),
            ("Direction", DIRECTION_COMMANDS[(vm.dx, vm.dy)]),
            ("Instruction", operation),
            ("Stack", vm.stack),
            ("String mode", vm.string_mode),
            ("Breakpoint", breakpoint),
        )
        vm.stderr.write(
            "\n" + "\n".join(f"{label:<12}: {value}" for label, value in status)
            + "\nCommands: s = step, c = continue, r = reset\n"
            "          b x y = set breakpoint, b off = remove, q = quit\n"
            "> "
        )
        vm.stderr.flush()
        line = command_input.readline()
        if not line:
            raise RuntimeError("debugger input closed")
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
                vm.stderr.write("Breakpoint cleared.\n")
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
                            f"Coordinates must be within 0..{W - 1}, "
                            f"0..{H - 1}.\n"
                        )
            else:
                vm.stderr.write("Usage: b x y | b off\n")
            vm.stderr.flush()
        elif command in {"q", "quit", "exit"}:
            break
        else:
            vm.stderr.write(
                "Unknown command. Use s, c, r, b x y, b off, or q.\n"
            )
            vm.stderr.flush()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a Befunge-93 program.")
    parser.add_argument("program", type=Path)
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Run the interactive debugger",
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
