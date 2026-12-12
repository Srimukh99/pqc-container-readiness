import csv
from corpus.loop3.resolve import targets, merge, hub_repo


def test_hub_repo_normalises_official_and_namespaced():
    assert hub_repo("nginx:latest") == ("library/nginx", "latest")
    assert hub_repo("bitnamilegacy/redis:latest") == ("bitnamilegacy/redis", "latest")
    assert hub_repo("cgr.dev/chainguard/nginx:latest") is None
    assert hub_repo("docker.io/library/nginx:1.27") == ("library/nginx", "1.27")


def test_targets_classify_and_attach_repo1_path(tmp_path):
    cand = tmp_path / "c.csv"
    with open(cand, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["product", "images", "wave"]); w.writeheader()
        w.writerow({"product": "nginx", "images": "nginx:latest|registry1.dso.mil/ironbank/opensource/nginx/nginx:latest|cgr.dev/chainguard/nginx:latest", "wave": "1"})
        w.writerow({"product": "later", "images": "later:latest", "wave": "2"})
    projects = [{"path_with_namespace": "dsop/opensource/nginx/nginx", "default_branch": "development"}]
    rows = targets(cand, projects, max_wave=1)
    assert [(r["kind"], r["image"]) for r in rows] == [
        ("hub", "nginx:latest"),
        ("registry1", "registry1.dso.mil/ironbank/opensource/nginx/nginx:latest"),
        ("other", "cgr.dev/chainguard/nginx:latest")]
    assert rows[1]["repo1_path"] == "dsop/opensource/nginx/nginx" and rows[1]["branch"] == "development"


def test_merge_keeps_one_row_per_image_and_counts_status(tmp_path):
    res = tmp_path / "r.tsv"
    res.write_text("image\tstatus\tref\tdigest\n"
                   "nginx:latest\tok\tnginx:latest\tsha256:aa\n"
                   "registry1.dso.mil/ironbank/x/y:latest\tok\tregistry1.dso.mil/ironbank/x/y:1.2\tsha256:bb\n"
                   "foo:latest\tnotfound\t\t\n")
    pinned, counts = merge(res)
    assert pinned["registry1.dso.mil/ironbank/x/y:latest"] == "registry1.dso.mil/ironbank/x/y:1.2@sha256:bb"
    assert "foo:latest" not in pinned
    assert counts == {"ok": 2, "notfound": 1}
