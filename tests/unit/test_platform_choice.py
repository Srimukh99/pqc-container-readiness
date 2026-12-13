from harness import run_corpus as rc
from harness import docker_ops as d


def _fake(monkeypatch, arch_after, pull_raises=None):
    calls = []
    def pull(image, platform):
        calls.append(platform)
        if pull_raises and platform == "linux/arm64":
            raise d.DockerError(pull_raises)
    monkeypatch.setattr(d, "pull_if_missing", pull)
    monkeypatch.setattr(d, "local_platform", lambda image: arch_after)
    return calls


def test_single_arch_amd64_image_pulled_quietly_runs_emulated(monkeypatch):
    calls = _fake(monkeypatch, "linux/amd64")
    assert rc.resolve_platform("ib/haproxy@sha256:x", "linux/arm64") == "linux/amd64"


def test_no_matching_manifest_falls_back_to_amd64(monkeypatch):
    calls = _fake(monkeypatch, "linux/amd64", pull_raises="no matching manifest for linux/arm64")
    assert rc.resolve_platform("x", "linux/arm64") == "linux/amd64"
    assert calls == ["linux/arm64", "linux/amd64"]


def test_platform_mismatch_error_also_falls_back(monkeypatch):
    _fake(monkeypatch, "linux/amd64", pull_raises="image with reference x was found but does not match the specified platform")
    assert rc.resolve_platform("x", "linux/arm64") == "linux/amd64"


def test_native_arm64_kept(monkeypatch):
    _fake(monkeypatch, "linux/arm64")
    assert rc.resolve_platform("x", "linux/arm64") == "linux/arm64"


def test_pull_has_a_time_limit(monkeypatch):
    seen = {}
    def fake_run(cmd, capture_output=True, text=True, timeout=None):
        class R: returncode = 1; stdout = ""; stderr = ""
        if cmd[1] == "pull":
            seen["timeout"] = timeout
            raise d.subprocess.TimeoutExpired(cmd, timeout)
        return R()
    monkeypatch.setattr(d.subprocess, "run", fake_run)
    import pytest
    with pytest.raises(d.DockerError, match="pull timed out"):
        d.pull_if_missing("huge/image@sha256:x", "linux/arm64")
    assert seen["timeout"] == d.PULL_TIMEOUT_S


def test_malformed_local_platform_is_ignored(monkeypatch):
    _fake(monkeypatch, "/")            # e.g. a Helm chart artifact has no os/arch
    assert rc.resolve_platform("x", "linux/arm64") == "linux/arm64"
    _fake(monkeypatch, "linux/")
    assert rc.resolve_platform("x", "linux/arm64") == "linux/arm64"
