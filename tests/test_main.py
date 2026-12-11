import sys
from pathlib import Path

from desktop_cat import main as m


def test_launch_command_for_the_exe_is_the_exe_itself(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Apps\Lara\Lara.exe")
    assert m._launch_command() == (r"C:\Apps\Lara\Lara.exe", [])


def test_launch_command_from_source_uses_pythonw_and_run_py(monkeypatch):
    monkeypatch.delattr(sys, "frozen", raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\venv\Scripts\python.exe")
    monkeypatch.setattr(sys, "argv", [r"C:\proj\run.py"])
    exe, args = m._launch_command()
    assert exe.lower().endswith("pythonw.exe")
    assert args == [str(Path(r"C:\proj\run.py").resolve())]


def test_assets_dir_inside_the_exe_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert m._assets_dir() == tmp_path / "assets"
