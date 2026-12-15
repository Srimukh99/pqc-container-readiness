"""Loop 3 M8: score the eBPF observation against the sealed predictions and check the observers against each other.

Per observed row:
  mechanism   bpftrace's groups_set_by (and list / legacy curve) vs PREDICTIONS.json
  tetragon    the set of cmd-92 group lists Tetragon saw == the set bpftrace saw (any origin), and both saw or both
              missed the legacy set_tmp_ecdh call
  ecapture    'no_capture' when eCapture recorded no ServerHello (no reading); otherwise the set of groups in completed ServerHellos eCapture captured (HelloRetryRequests excluded) == the set
              of groups the frozen probes completed with
Usage: python -m analysis.ebpf_summary RESULTS.jsonl PREDICTIONS.json OUT_PREFIX
"""
from __future__ import annotations

import json
import sys
from collections import Counter

LIST_KINDS = ("ctx_groups_list", "ssl_groups_list")


def score_mechanism(rec: dict, pred: dict) -> str | None:
    """'match' / 'miss' / None (no prediction or nothing observed)."""
    if not pred or pred.get("groups_set_by") is None or rec.get("status") != "observed":
        return None
    obs = rec.get("observed") or {}
    if obs.get("groups_set_by") != pred["groups_set_by"]:
        return "miss"
    if "app_group_list" in pred and pred["app_group_list"] not in obs.get("app_group_lists", []):
        return "miss"
    if pred.get("list_has_x25519") is False and any("X25519" in l for l in obs.get("app_group_lists", [])):
        return "miss"
    if "legacy_curve" in pred and pred["legacy_curve"] not in obs.get("legacy_curves", []):
        return "miss"
    return "match"


def tetragon_agrees(rec: dict) -> bool | None:
    tg = rec.get("tetragon")
    if not tg or rec.get("status") != "observed":
        return None
    bt_lists = {e["value"] for e in rec.get("events", []) if e["kind"] in LIST_KINDS}
    bt_legacy = any(e["kind"] == "ctx_tmp_ecdh" for e in rec.get("events", []))
    tg_legacy = any(c.endswith("cmd4") for c in tg.get("other_group_calls", []))
    return set(tg.get("group_lists_in_order", [])) == bt_lists and bt_legacy == tg_legacy


def wire_groups(rec: dict) -> set[int]:
    return {g for w in rec.get("wire", []) for g in (w.get("selected") or {}).values() if g is not None}


def ecapture_agrees(rec: dict) -> bool | None:
    ec = rec.get("ecapture")
    if not ec or rec.get("status") != "observed":
        return None
    seen = {h["group"] for h in ec.get("server_hello_groups", []) if not h["hrr"] and h["group"] is not None}
    want = wire_groups(rec)
    if not seen:
        return "no_capture" if want else None   # eCapture recorded no ServerHello: no reading, not a disagreement
    return seen == want


def summarize(records: list[dict], predictions: dict) -> dict:
    preds = predictions["predictions"]
    rows, mech, tg, ec, status = [], Counter(), Counter(), Counter(), Counter()
    for r in records:
        p = preds.get(r["image"], {})
        m, t, e = score_mechanism(r, p), tetragon_agrees(r), ecapture_agrees(r)
        st = r.get("status")
        if st == "error" and "no matching manifest for linux/arm64" in (r.get("error") or ""):
            st = "skipped_not_arm64"   # no arm64 build: the pull says so before anything runs
        status[st] += 1
        mech[m] += 1
        tg[t] += 1
        ec[e] += 1
        o = r.get("observed") or {}
        rows.append({"image": r["image"].split("@")[0], "status": r.get("status"), "platform": r.get("platform"),
                     "groups_set_by": o.get("groups_set_by"), "app_lists": o.get("app_group_lists"),
                     "legacy": o.get("legacy_curves"), "conf_groups": o.get("conf_groups"),
                     "predicted": p.get("groups_set_by"), "mechanism": m, "tetragon_agrees": t,
                     "ecapture_agrees": e, "wire_groups": sorted(wire_groups(r)),
                     "libs": r.get("libs_mapped"), "go": r.get("go_binary")})
    key = lambda c: {str(k): v for k, v in c.items()}
    return {"rows": rows, "status": key(status), "mechanism": key(mech), "tetragon_agrees": key(tg),
            "ecapture_agrees": key(ec)}


def to_md(s: dict) -> str:
    out = ["# Loop 3 M8: server-side eBPF observation", "",
           f"Status: {s['status']}  ", f"Mechanism vs sealed prediction: {s['mechanism']}  ",
           f"Tetragon agrees with bpftrace: {s['tetragon_agrees']}  ", f"eCapture agrees with the wire: {s['ecapture_agrees']}",
           "", "| image | status | groups set by | app list / legacy / config | predicted | mech | tetragon | ecapture | wire |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in s["rows"]:
        detail = "; ".join(x for x in (",".join(r["app_lists"] or []), ",".join(r["legacy"] or []),
                                        ",".join(r["conf_groups"] or [])) if x)
        out.append(f"| {r['image']} | {r['status']} | {r['groups_set_by']} | {detail} | {r['predicted']} | "
                   f"{r['mechanism']} | {r['tetragon_agrees']} | {r['ecapture_agrees']} | {r['wire_groups']} |")
    return "\n".join(out) + "\n"


def main() -> None:
    recs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    s = summarize(recs, json.load(open(sys.argv[2])))
    json.dump(s, open(sys.argv[3] + ".json", "w"), indent=1)
    open(sys.argv[3] + ".md", "w").write(to_md(s))
    print(json.dumps({k: v for k, v in s.items() if k != "rows"}))


if __name__ == "__main__":
    main()
