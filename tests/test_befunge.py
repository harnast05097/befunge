import io
import random

import pytest

from befunge import Befunge, H, W


def run_program(source, input_text=""):
    output = io.StringIO()
    machine = Befunge(source, io.StringIO(input_text), output)
    machine.run()
    return output.getvalue(), machine


def test_fixed_playfield_and_padding():
    machine = Befunge("12\n3")
    assert len(machine.field) == H
    assert all(len(row) == W for row in machine.field)
    assert machine.field[0][:3] == ["1", "2", " "]
    assert machine.field[1][:2] == ["3", " "]


@pytest.mark.parametrize(
    ("source", "message"),
    [
        ("x" * (W + 1), "80 chars"),
        ("\n".join(["x"] * (H + 1)), "25 lines"),
        ("é", "ASCII"),
    ],
)
def test_invalid_programs_are_rejected(source, message):
    with pytest.raises(ValueError, match=message):
        Befunge(source)


def test_trailing_newline_does_not_add_a_playfield_row():
    machine = Befunge("x\n" * H)
    assert len(machine.field) == H


def test_ascii_control_characters_remain_playfield_cells():
    source = '"A\vB",,,@'
    assert run_program(source)[0] == "B\vA"


def test_instruction_pointer_wraps_at_edges():
    output = io.StringIO()
    machine = Befunge(".", stdout=output)
    machine.x = W - 1
    machine.field[0][W - 1] = "1"
    machine.step()
    assert machine.x == 0
    machine.step()
    assert output.getvalue() == "1 "


def test_step_limit_stops_infinite_program():
    with pytest.raises(RuntimeError, match="20 steps"):
        Befunge("v\n^").run(max_steps=20)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("23+.@", "5 "),
        ("32-.@", "1 "),
        ("23*.@", "6 "),
        ("0.@", "0 "),
        (".@", "0 "),
        ("03-2/.@", "-2 "),
        ("03-2%.@", "1 "),
        ("0!.@", "1 "),
        ("1!.@", "0 "),
        ("23`.@", "0 "),
        ("32`.@", "1 "),
        ("1#2.@", "1 "),
        ("a1.@", "1 "),
    ],
)
def test_arithmetic_stack_and_control_instructions(source, expected):
    assert run_program(source)[0] == expected


def test_division_by_zero_reads_result_from_stdin():
    assert run_program("10/.@", "7\n")[0] == "7 "


def test_modulo_by_zero_pushes_zero():
    assert run_program("10%.@")[0] == "0 "


def test_integer_and_character_input_share_stdin():
    output, machine = run_program("&~.@", "12\n")
    assert output == "10 "
    assert machine.stack == [12]


def test_integer_input_leaves_immediately_following_character_unread():
    assert run_program("&~.@", "12Z")[0] == "90 "


def test_eof_character_input_pushes_minus_one():
    assert run_program("~.@")[0] == "-1 "


def test_duplicate_swap_and_discard():
    assert run_program("5:.@")[0] == "5 "
    assert run_program("12\\..@")[0] == "1 2 "
    assert run_program("12$ .@")[0] == "1 "


def test_string_mode_outputs_characters():
    assert run_program('"!olleH",,,,,,@')[0] == "Hello!"


@pytest.mark.parametrize(
    ("instruction", "direction"),
    [
        (">", (1, 0)),
        ("<", (-1, 0)),
        ("^", (0, -1)),
        ("v", (0, 1)),
    ],
)
def test_direction_instructions(instruction, direction):
    machine = Befunge(instruction)
    machine.step()
    assert (machine.dx, machine.dy) == direction


@pytest.mark.parametrize(
    ("source", "stack", "direction"),
    [
        ("_", [0], (1, 0)),
        ("_", [1], (-1, 0)),
        ("|", [0], (0, 1)),
        ("|", [1], (0, -1)),
    ],
)
def test_conditional_directions(source, stack, direction):
    machine = Befunge(source)
    machine.stack.extend(stack)
    machine.step()
    assert (machine.dx, machine.dy) == direction


def test_random_direction_uses_selected_cardinal_direction():
    machine = Befunge("?", rng=random.Random(1))
    machine.step()
    directions = ((1, 0), (-1, 0), (0, -1), (0, 1))
    expected = directions[random.Random(1).randrange(4)]
    assert (machine.dx, machine.dy) == expected


def test_get_and_put_storage():
    assert run_program('"A"10g.@')[0] == "65 "
    assert run_program('"5"10p10g.@')[0] == "53 "


def test_storage_outside_playfield():
    assert run_program("99*0g.@")[0] == "0 "
    machine = Befunge("p")
    machine.stack.extend((65, 99, 0))
    machine.step()
    assert machine.field[0][0] == "p"


def test_falsey_streams_are_not_replaced_with_system_streams():
    class FalseyStream(io.StringIO):
        def __bool__(self):
            return False

    output = FalseyStream()
    machine = Befunge("&.@", stdin=FalseyStream("9\n"), stdout=output)
    machine.run()
    assert output.getvalue() == "9 "
