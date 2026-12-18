"""Чтение целых чисел и символов."""

from typing import TextIO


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
                raise ValueError(f"invalid integer: {''.join(tok)!r}")
            tok.append(c)
        elif not c.isdigit():
            raise ValueError(f"invalid integer: {''.join(tok)!r}")
        while (c := self.stream.read(1)) and c.isdigit():
            tok.append(c)
        if c:
            self.buf = c
        try:
            return int("".join(tok))
        except ValueError as err:
            raise ValueError(
                f"invalid integer: {''.join(tok)!r}"
            ) from err