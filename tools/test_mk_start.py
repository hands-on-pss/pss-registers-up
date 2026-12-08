"""Tests for tools/mk-start.py:  python -m pytest tools -q"""
import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location(
    "mk_start", os.path.join(os.path.dirname(__file__), "mk-start.py"))
mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mk)


def test_region_becomes_todo_with_hint():
    src = ("action a {\n"
           "    exec body {\n"
           "        // EXERCISE-BEGIN: poll until DONE is set\n"
           "        repeat while (x == 0) { }\n"
           "        // EXERCISE-END\n"
           "    }\n"
           "}\n")
    out, n = mk.strip_exercises(src)
    assert n == 1
    assert out == ("action a {\n"
                   "    exec body {\n"
                   "        // TODO: poll until DONE is set\n"
                   "    }\n"
                   "}\n")


def test_plain_todo_and_hash_leader():
    out, n = mk.strip_exercises("a: 1\n# EXERCISE-BEGIN\nb: 2\n# EXERCISE-END\nc: 3\n")
    assert (out, n) == ("a: 1\n# TODO\nc: 3\n", 1)


def test_no_markers_unchanged():
    src = "component pss_top { }\n"
    assert mk.strip_exercises(src) == (src, 0)


@pytest.mark.parametrize("src, msg", [
    ("// EXERCISE-BEGIN\nx\n", "never closed"),
    ("x\n// EXERCISE-END\n", "without EXERCISE-BEGIN"),
    ("// EXERCISE-BEGIN\n// EXERCISE-BEGIN\n// EXERCISE-END\n// EXERCISE-END\n", "inside the region"),
])
def test_unbalanced_markers_refused(src, msg):
    with pytest.raises(mk.MarkerError, match=msg):
        mk.strip_exercises(src, "f.pss")


def test_make_start_copies_tree_and_writes_nothing_on_error(tmp_path):
    lab = tmp_path / "lab"
    (lab / "pss").mkdir(parents=True)
    (lab / "flow.yaml").write_text("package: {name: x}\n")
    (lab / "pss" / "a.pss").write_text("// EXERCISE-BEGIN: t\nbody\n// EXERCISE-END\n")
    out = tmp_path / "start"
    assert mk.make_start(str(lab), str(out)) == 1
    assert (out / "pss" / "a.pss").read_text() == "// TODO: t\n"
    assert (out / "flow.yaml").read_text() == "package: {name: x}\n"

    (lab / "pss" / "b.pss").write_text("// EXERCISE-BEGIN\n")
    out2 = tmp_path / "start2"
    with pytest.raises(mk.MarkerError):
        mk.make_start(str(lab), str(out2))
    assert not out2.exists()
