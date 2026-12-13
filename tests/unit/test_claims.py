import json
from harness.run_corpus import claim, done_images_all


def test_claim_is_exclusive(tmp_path):
    assert claim(tmp_path, "img@sha256:a", "C0") is True
    assert claim(tmp_path, "img@sha256:a", "C0") is False
    assert claim(tmp_path, "img@sha256:a", "C2") is True


def test_done_images_all_reads_every_results_file(tmp_path):
    (tmp_path / "results-a.jsonl").write_text(json.dumps({"image": "x", "condition": "C0"}) + "\n")
    (tmp_path / "results-b.jsonl").write_text(json.dumps({"image": "y", "condition": "C0"}) + "\nnot json\n")
    assert done_images_all([tmp_path / "results-a.jsonl", tmp_path / "results-b.jsonl", tmp_path / "missing.jsonl"]) == {("x", "C0"), ("y", "C0")}
