import subprocess, sys, os
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

def _run(args, cwd=SCRIPTS):
    return subprocess.run([sys.executable, "viz.py", *args], cwd=cwd,
                          capture_output=True, text=True)

def test_generates_self_contained_file(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/mini-tbox.ttl", "--out", str(out), "--no-reason"])
    assert r.returncode == 0, r.stderr
    html = out.read_text(encoding="utf-8")
    assert ":Pizza" in html
    assert "src=\"http" not in html

def test_reasoning_adds_inferred_edges(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/infer-mini.ttl", "--out", str(out)])
    assert r.returncode == 0, r.stderr
    assert '"inferred": true' in out.read_text(encoding="utf-8") or '"inferred":true' in out.read_text(encoding="utf-8")

def test_no_reason_flag_has_no_inferred(tmp_path):
    out = tmp_path / "v.html"
    _run(["testdata/infer-mini.ttl", "--out", str(out), "--no-reason"])
    assert '"inferred": true' not in out.read_text(encoding="utf-8")

def test_broken_ttl_fails_without_partial_output(tmp_path):
    out = tmp_path / "v.html"
    r = _run(["testdata/broken.ttl", "--out", str(out)])
    assert r.returncode != 0
    assert not out.exists()
    assert "error" in (r.stderr + r.stdout).lower()
