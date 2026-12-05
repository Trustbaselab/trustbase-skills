#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verifiable Data Specification (VDS) validator v0.1

Validates records against the three-layer model:
  public   - displayable content
  sourced  - provenance and judgement (confidence, source_url, quote, a_track)
  evidence - physical proof (hashes, snapshots, hash_recipe)

Exit codes:
  0  all records pass
  1  violations found
  2  file format error

Usage:
  python validate.py data.json
  python validate.py data.json --strict     # treat D/E as violations
  python validate.py data.json --json       # machine-readable output
  python validate.py data.json --list policies   # validate one list only
"""
import json
import re
import sys
import argparse

VALID_GRADES = {"A", "B", "C", "D", "E"}
VALID_TRACKS = {"A1", "A2"}
SHA256_RE = re.compile(r"^(sha256:)?[a-f0-9]{64}$")

# fields that indicate a record uses the three-layer structure
LAYER_KEYS = ("public", "sourced", "evidence")


def find_record_lists(obj):
    """Return [(list_name, records)] for every list of dicts in the document."""
    out = []
    if isinstance(obj, list):
        out.append(("(root)", obj))
        return out
    if not isinstance(obj, dict):
        return out
    for k, v in obj.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            out.append((k, v))
    return out


def is_vds_record(rec):
    """A record participates in VDS if it has at least one layer or a confidence."""
    if not isinstance(rec, dict):
        return False
    if any(isinstance(rec.get(k), dict) for k in LAYER_KEYS):
        return True
    if isinstance(rec.get("sourced"), dict) and "confidence" in rec["sourced"]:
        return True
    return "confidence" in rec


def get_layer(rec, name):
    v = rec.get(name)
    return v if isinstance(v, dict) else {}


def validate_record(rec, strict=False):
    """Return (list_of_violations, has_evidence)."""
    v = []
    rid = rec.get("id") or "(no id)"
    pub = get_layer(rec, "public")
    src = get_layer(rec, "sourced")
    ev = get_layer(rec, "evidence")

    # ---- identity ----
    if not rec.get("id"):
        v.append("%s: missing required field 'id'" % rid)

    # ---- sourced layer ----
    grade = src.get("confidence")
    if grade is None:
        # allow legacy flat records
        grade = rec.get("confidence")
    if grade not in VALID_GRADES:
        v.append("%s: confidence must be one of A/B/C/D/E, got %r" % (rid, grade))
        return v, False

    url = src.get("source_url") or rec.get("source_url")
    quote = src.get("quote") or rec.get("quote")
    source = src.get("source") or src.get("issuer") or pub.get("issuer")

    if grade in ("A", "B"):
        if not url:
            v.append("%s: grade %s requires 'source_url'" % (rid, grade))
        elif not str(url).startswith(("http://", "https://")):
            v.append("%s: source_url is not an http(s) URL" % rid)

    if grade == "A":
        if not quote:
            v.append("%s: grade A requires a verbatim 'quote'" % rid)
        if not source:
            v.append("%s: grade A requires a 'source' or 'issuer'" % rid)

    # A1/A2 track
    track = src.get("a_track")
    if grade == "A":
        if track is None:
            v.append("%s: grade A should declare a_track (A1/A2)" % rid)
        elif track not in VALID_TRACKS:
            v.append("%s: a_track must be A1 or A2, got %r" % (rid, track))

    # ---- evidence layer ----
    has_evidence = False
    snap = ev.get("snapshot_sha256")
    if snap:
        if not SHA256_RE.match(str(snap)):
            v.append("%s: evidence.snapshot_sha256 is not a valid sha256" % rid)
        else:
            has_evidence = True

    sh = ev.get("source_sha256") or ev.get("source_hash")
    if sh and not SHA256_RE.match(str(sh)):
        v.append("%s: evidence source hash is not a valid sha256" % rid)

    rh = ev.get("record_hash")
    if rh and not SHA256_RE.match(str(rh)):
        v.append("%s: evidence.record_hash is not a valid sha256" % rid)

    if grade == "A":
        if not ev:
            v.append("%s: grade A requires an 'evidence' layer" % rid)
        else:
            if not rh and not sh:
                v.append("%s: grade A evidence requires record_hash or source_sha256" % rid)
            if not ev.get("hash_recipe"):
                v.append("%s: grade A evidence requires 'hash_recipe' (so others can recompute)" % rid)

    # ---- retention ----
    if strict and grade in ("D", "E"):
        v.append("%s: grade %s present in --strict mode" % (rid, grade))

    return v, has_evidence


def main():
    ap = argparse.ArgumentParser(description="VDS validator v0.1")
    ap.add_argument("path", help="path to the JSON data file")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--strict", action="store_true", help="treat D/E as violations")
    ap.add_argument("--list", dest="only_list", help="validate only this top-level list")
    args = ap.parse_args()

    try:
        with open(args.path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("ERROR: file not found: %s" % args.path, file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print("ERROR: invalid JSON: %s" % e, file=sys.stderr)
        return 2

    lists = find_record_lists(data)
    if args.only_list:
        lists = [(n, r) for n, r in lists if n == args.only_list]
    if not lists:
        print("ERROR: no record list found", file=sys.stderr)
        return 2

    # flatten, keeping provenance of which list each record came from
    records = []
    skipped = 0
    for name, lst in lists:
        for rec in lst:
            if is_vds_record(rec):
                records.append((name, rec))
            else:
                skipped += 1

    if not records:
        print("ERROR: no VDS-compatible records found "
              "(need 'public'/'sourced'/'evidence' layer or 'confidence')", file=sys.stderr)
        return 2

    dist = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "?": 0}
    violations = []
    with_evidence = 0
    per_list = {}

    for name, rec in records:
        src = get_layer(rec, "sourced")
        g = src.get("confidence") or rec.get("confidence")
        g = g if g in VALID_GRADES else "?"
        dist[g] += 1
        vs, ev = validate_record(rec, strict=args.strict)
        violations.extend(vs)
        if ev:
            with_evidence += 1
        st = per_list.setdefault(name, {"n": 0, "viol": 0, "evid": 0})
        st["n"] += 1
        st["viol"] += len(vs)
        st["evid"] += 1 if ev else 0

    total = len(records)
    coverage = (with_evidence * 100.0 / total) if total else 0.0
    a_ratio = ((dist["A"] + dist["B"]) * 100.0 / total) if total else 0.0

    result = {
        "file": args.path,
        "total_records": total,
        "skipped_non_vds": skipped,
        "distribution": dist,
        "evidence_coverage_pct": round(coverage, 1),
        "a_or_b_pct": round(a_ratio, 1),
        "violation_count": len(violations),
        "violations": violations[:500],
        "per_list": per_list,
        "passed": len(violations) == 0,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("=" * 64)
        print("VDS 校验报告  %s" % args.path)
        print("=" * 64)
        print("  参与校验记录    %d" % total)
        if skipped:
            print("  跳过（非 VDS）  %d" % skipped)
        print("  置信度分布      A=%d  B=%d  C=%d  D=%d  E=%d  未标=%d"
              % (dist["A"], dist["B"], dist["C"], dist["D"], dist["E"], dist["?"]))
        print("  物证覆盖率      %.1f%%   (有冻结快照哈希的占比)" % coverage)
        print("  A/B 级占比      %.1f%%" % a_ratio)
        print("  违规数          %d" % len(violations))
        print()
        print("  分模块：")
        for name, st in sorted(per_list.items(), key=lambda x: -x[1]["n"]):
            print("    %-24s %6d 条   物证 %5.1f%%   违规 %d"
                  % (name, st["n"], st["evid"] * 100.0 / st["n"], st["viol"]))
        print()
        if violations:
            print("  违规清单（最多显示 40 条）：")
            for item in violations[:40]:
                print("    - %s" % item)
            if len(violations) > 40:
                print("    ... 另有 %d 条" % (len(violations) - 40))
            print()
            print("  结果：未通过")
        else:
            print("  结果：全部通过")

    return 0 if len(violations) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
