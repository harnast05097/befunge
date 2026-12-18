import io
import threading
import subprocess
import sys

from befunge import Befunge, __file__ as interpreter_file, run_debugger


def run_cli(tmp_path, source, input_text=""):
    program = tmp_path / "program.bf"
    program.write_text(source, encoding="ascii")
    return subprocess.run(
        [sys.executable, interpreter_file, str(program)],
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def test_program_uses_stdin_and_writes_stdout(tmp_path):
    result = run_cli(tmp_path, "&.@", "42\n")
    assert result.returncode == 0
    assert result.stdout == "42 "
    assert result.stderr == ""


def test_debugger_step_command_executes_one_instruction():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("1.@", stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("s\ns\nq\n"))
    assert output.getvalue() == "1 "
    assert "Direction   : >" in trace.getvalue()
    assert "Instruction : 1" in trace.getvalue()
    assert "Step        : 0" in trace.getvalue()
    assert "Step        : 1" in trace.getvalue()
    assert "String mode : False" in trace.getvalue()


def test_empty_debugger_command_does_not_execute_a_step():
    vm = Befunge("1.@")
    run_debugger(vm, io.StringIO("\ns\nq\n"))
    assert vm.stack == [1]
    assert (vm.x, vm.y) == (1, 0)


def test_debugger_explains_space_in_string_mode():
    trace = io.StringIO()
    vm = Befunge('" " @', stderr=trace)
    run_debugger(vm, io.StringIO("s\ns\ns\ns\nq\n"))
    assert "Instruction : no-op" in trace.getvalue()
    assert "Instruction : push char 32 ( )" in trace.getvalue()
    assert "String mode : True" in trace.getvalue()


def test_debugger_controls_do_not_consume_program_input():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge(
        "&.@",
        stdin=io.StringIO("42\n"),
        stdout=output,
        stderr=trace,
    )
    run_debugger(vm, io.StringIO("s\ns\ns\nq\n"))
    assert output.getvalue() == "42 "


def test_debugger_continue_stops_at_breakpoint():
    output, trace = io.StringIO(), io.StringIO()
    vm = Befunge("1.2.@", stdout=output, stderr=trace)
    run_debugger(vm, io.StringIO("b 3 0\nc\nq\n"))
    assert output.getvalue() == "1 "
    assert (vm.x, vm.y) == (3, 0)
    assert "Stopped at breakpoint." in trace.getvalue()


def test_debugger_continue_stops_before_instruction_at_current_breakpoint():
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
    assert "Breakpoint cleared." not in trace.getvalue()


def test_debugger_continue_runs_until_halt():
    output = io.StringIO()
    vm = Befunge("1.@", stdout=output)
    run_debugger(vm, io.StringIO("c\n"))
    assert output.getvalue() == "1 "
    assert vm.halted


def test_debugger_reset_restores_program_state():
    vm = Befunge("1.@")
    vm.field[0][0] = "9"
    run_debugger(vm, io.StringIO("s\nr\nq\n"))
    assert vm.stack == []
    assert (vm.x, vm.y) == (0, 0)
    assert vm.field[0][0] == "1"
    assert not vm.halted


def test_character_input_and_output(tmp_path):
    result = run_cli(tmp_path, "~,@", "Z")
    assert result.returncode == 0
    assert result.stdout == "Z"


def test_output_is_flushed_before_waiting_for_character_input(tmp_path):
    program = tmp_path / "program.bf"
    program.write_text('" ?",,~,@', encoding="ascii")
    process = subprocess.Popen(
        [sys.executable, interpreter_file, str(program)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    received = []
    reader = threading.Thread(
        target=lambda: received.append(process.stdout.read(2)),
        daemon=True,
    )
    reader.start()
    try:
        reader.join(timeout=2)
        assert not reader.is_alive(), "program did not flush its prompt"
        assert received == ["? "]
        process.stdin.write("Z")
        process.stdin.flush()
        rest, stderr = process.communicate(timeout=2)
        assert process.returncode == 0
        assert rest == "Z"
        assert stderr == ""
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=2)
        process.stdin.close()
        process.stdout.close()
        process.stderr.close()


def test_missing_program_reports_error(tmp_path):
    result = subprocess.run(
        [sys.executable, interpreter_file, str(tmp_path / "missing.bf")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert "missing.bf" in result.stderr
