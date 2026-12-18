"""Тесты чтения ввода для модуля reader."""

import io

from befunge import Befunge


def run_program(source, input_text=""):
    output = io.StringIO()
    machine = Befunge(source, io.StringIO(input_text), output)
    machine.run()
    return output.getvalue()


def test_integer_and_character_input_share_stdin():
    output = io.StringIO()
    machine = Befunge("&~.@", io.StringIO("12\n"), output)
    machine.run()
    assert output.getvalue() == "10 "
    assert machine.stack == [12]


def test_integer_input_leaves_following_character_unread():
    assert run_program("&~.@", "12Z") == "90 "


def test_eof_character_input_pushes_minus_one():
    assert run_program("~.@") == "-1 "
