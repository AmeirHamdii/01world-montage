import os
import stat
import sys

from o1montage import launcher as L


def test_each_platform_gets_its_own_file(tmp_path):
    for kind, name in (("linux", "01world-montage.desktop"), ("windows", "01world-montage.cmd"), ("mac", "01world-montage.command")):
        p = L.write(kind, tmp_path, python="/usr/bin/python3")
        assert p.name == name and p.is_file()
        body = p.read_text(encoding="utf-8")
        assert "/usr/bin/python3" in body and "-m o1montage ui" in body


def test_the_linux_shortcut_is_executable_and_has_no_terminal(tmp_path):
    p = L.write("linux", tmp_path, python="/usr/bin/python3")
    assert os.stat(p).st_mode & stat.S_IXUSR
    body = p.read_text(encoding="utf-8")
    assert "Terminal=false" in body and body.startswith("[Desktop Entry]")


def test_it_writes_to_the_platform_it_is_on(tmp_path):
    made = L.all_for_this_platform(tmp_path)
    assert len(made) == 1 and made[0].is_file()
    if sys.platform.startswith("win"):
        assert made[0].suffix == ".cmd"
    elif sys.platform == "darwin":
        assert made[0].suffix == ".command"
    else:
        assert made[0].suffix == ".desktop"
