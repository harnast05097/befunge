"""Compact Befunge-93 interpreter."""

import argparse
import random
import sys
from pathlib import Path
from typing import Optional, TextIO

W, H = 80, 25
DIRS = ((1, 0), (-1, 0), (0, -1), (0, 1))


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
        while (c := self.stream.read(1)) and not c.isspace():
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
        self.stdin = Reader(stdin if stdin is not None else sys.stdin)
        self.stdout = stdout if stdout is not None else sys.stdout
        self.stderr = stderr if stderr is not None else sys.stderr
        self.rng = rng if rng is not None else random.Random()
        self.stack: list[int] = []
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
        elif op == ",":
            self.stdout.write(chr(self.pop() & 0xFF))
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


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a Befunge-93 program.")
    parser.add_argument("program", type=Path)
    args = parser.parse_args(argv)
    try:
        Befunge(args.program.read_text(encoding="ascii")).run()
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
