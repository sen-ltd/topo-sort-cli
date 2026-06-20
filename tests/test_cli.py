"""Integration tests for the CLI."""

from pathlib import Path

import pytest

from src.cli import main


def write(tmp_path: Path, text: str) -> str:
    f = tmp_path / "deps.txt"
    f.write_text(text)
    return str(f)


def test_orders_and_exit_zero(tmp_path, capsys):
    path = write(tmp_path, "a: b\nb: c\nc:\n")
    code = main([path])
    out = capsys.readouterr().out.split()
    assert code == 0
    assert out == ["c", "b", "a"]


def test_cycle_exits_one_and_reports(tmp_path, capsys):
    path = write(tmp_path, "a: b\nb: a\n")
    code = main([path])
    err = capsys.readouterr().err
    assert code == 1
    assert "cycle" in err
    assert "->" in err


def test_reverse_flag(tmp_path, capsys):
    path = write(tmp_path, "a: b\nb: c\nc:\n")
    code = main([path, "--reverse"])
    out = capsys.readouterr().out.split()
    assert code == 0
    assert out == ["a", "b", "c"]


def test_numbered_flag(tmp_path, capsys):
    path = write(tmp_path, "a: b\nb:\n")
    code = main([path, "--numbered"])
    out = capsys.readouterr().out
    assert code == 0
    assert "1." in out and "2." in out


def test_stdin(monkeypatch, capsys):
    import io
    monkeypatch.setattr("sys.stdin", io.StringIO("x: y\ny:\n"))
    code = main([])
    out = capsys.readouterr().out.split()
    assert code == 0
    assert out == ["y", "x"]


def test_missing_file(capsys):
    code = main(["/no/such/file.txt"])
    assert code == 2
    assert "cannot read" in capsys.readouterr().err


def test_empty_input(tmp_path, capsys):
    path = write(tmp_path, "\n# just a comment\n")
    code = main([path])
    assert code == 2
    assert "no nodes" in capsys.readouterr().err


def test_malformed_input(tmp_path, capsys):
    path = write(tmp_path, "this has no colon\n")
    code = main([path])
    assert code == 2
    assert "error" in capsys.readouterr().err
