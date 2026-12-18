"""Тесты дебаггера."""

import io

from befunge import Befunge, run_debugger


def test_debugger_step_command_executes_one_instruction():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("1.@", stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("s\ns\nq\n"))
    assert output.getvalue() == "1 "
    assert "Direction" in trace.getvalue()
    assert "Command" in trace.getvalue()
    assert ": 0" in trace.getvalue()
    assert ": 1" in trace.getvalue()


def test_empty_debugger_command_does_not_execute_a_step():
    vm = Befunge("1.@")
    run_debugger(vm, io.StringIO("\ns\nq\n"))
    assert vm.stack == [1]
    assert (vm.x, vm.y) == (1, 0)


def test_debugger_explains_string_mode():
    trace = io.StringIO()
    vm = Befunge('" " @', stderr=trace)
    run_debugger(vm, io.StringIO("s\ns\ns\ns\nq\n"))
    assert "no operation" in trace.getvalue()
    assert "character 32" in trace.getvalue()
    assert "String mode" in trace.getvalue()


def test_debugger_controls_do_not_consume_program_input():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("&.@", stdin=io.StringIO("42\n"), stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("s\ns\ns\nq\n"))
    assert output.getvalue() == "42 "


def test_debugger_continue_stops_at_breakpoint():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("1.2.@", stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("b 3 0\nc\nq\n"))
    assert output.getvalue() == "1 "
    assert (vm.x, vm.y) == (3, 0)
    assert "Stopped at breakpoint." in trace.getvalue()


def test_debugger_continue_stops_before_current_breakpoint():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("1.@", stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("b 0 0\nc\nq\n"))
    assert output.getvalue() == ""
    assert (vm.x, vm.y) == (0, 0)
    assert not vm.halted
    assert "Stopped at breakpoint." in trace.getvalue()


def test_debugger_removes_breakpoint_only_with_b_off():
    trace = io.StringIO()
    vm = Befunge("1.@ ", stderr=trace)
    run_debugger(vm, io.StringIO("b 3 0\nb clear\nq\n"))
    assert "Usage: b x y | b off" in trace.getvalue()
    assert "Breakpoint removed." not in trace.getvalue()


def test_debugger_reset_restores_program_state():
    vm = Befunge("1.@")
    vm.field[0][0] = "9"
    run_debugger(vm, io.StringIO("s\nr\nq\n"))
    assert vm.stack == []
    assert (vm.x, vm.y) == (0, 0)
    assert vm.field[0][0] == "1"
    assert not vm.halted