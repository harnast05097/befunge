"""Тесты точки входа и командной строки пакета befunge."""

import io
import subprocess
import sys


def run_cli(tmp_path, source, input_text=""):
    program = tmp_path / "program.bf"
    program.write_text(source, encoding="ascii")
    return subprocess.run(
        [sys.executable, "-m", "befunge", str(program)],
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


def test_character_input_and_output(tmp_path):
    result = run_cli(tmp_path, "~,@", "Z")
    assert result.returncode == 0
    assert result.stdout == "Z"


def test_missing_program_reports_error(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "befunge", str(tmp_path / "missing.bf")],
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert "missing.bf" in result.stderr
