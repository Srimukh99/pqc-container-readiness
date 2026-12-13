from harness import run_image as ri


def test_harness_sha_reads_git_head_without_the_git_binary(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("53315dd0123456789abcdef0123456789abcdef0\n")   # detached HEAD
    monkeypatch.setattr(ri, "REPO", tmp_path)
    monkeypatch.setattr(ri.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no git")))
    assert ri._harness_sha() == "53315dd0123456789abcdef0123456789abcdef0"


def test_harness_sha_follows_a_branch_ref(tmp_path, monkeypatch):
    (tmp_path / ".git" / "refs" / "heads").mkdir(parents=True)
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/loop3-phase1\n")
    (tmp_path / ".git" / "refs" / "heads" / "loop3-phase1").write_text("abc123\n")
    monkeypatch.setattr(ri, "REPO", tmp_path)
    monkeypatch.setattr(ri.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(OSError("no git")))
    assert ri._harness_sha() == "abc123"
