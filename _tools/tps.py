#!/usr/bin/env python3
"""Turn rustingstrata request logs into per-request rates and a summary.

The engine logs one line per finished request:

  [10:00:46] done: key=open model=qwen4-iq2s-rs prompt=49499 tok (49381 cached)
    -> 152 tok in 1.05 s, decode 144.9 tok/s, prefill 92.5 tok/s,
    expert hit rate 100.0%, MTP drafts accepted 115/156 (73.7%), finish=tool_calls

"In X s" is decode time only. The token counts, cache split and MTP acceptance
are what this tool keeps.

Usage
  tps.py --journal-unit rustingstrata-iq2s [--since "2 hours ago"]
  tps.py --file /path/to/log [--window NAME:ISO:ISO ...] [--csv out.csv]

Writes a CSV and prints a summary per window. Windows default to engine
revisions inferred from the log (the unit description records the flags), and
can be overridden, e.g.
  --window "mtp0,2026-12-08T07:04:00+01:00,2026-12-08T07:41:00+01:00"

Stdlib only.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import re
import statistics
import subprocess
import sys

REQ = re.compile(
    r"^(?P<ts>\S+) .*?\[(?P<hms>\d\d:\d\d:\d\d)\] done: key=(?P<key>\S+) model=(?P<model>\S+) "
    r"prompt=(?P<prompt>\d+) tok \((?P<cached>\d+) cached\) -> (?P<comp>\d+) tok in (?P<sec>[\d.]+) s, "
    r"decode (?P<dec>[\d.]+) tok/s, prefill (?P<pre>[\d.]+) tok/s, expert hit rate (?P<hit>[\d.]+)%"
    r"(?:, MTP drafts accepted (?P<acc>\d+)/(?P<tot>\d+))?"
)
START = re.compile(r"^(?P<ts>\S+) .*?(?:Started RustingStrata server \((?P<desc>[^)]*)\)|"
                   r"listening on (?P<addr>\S+))")


def read_lines(args) -> list[str]:
    if args.file:
        return open(args.file, errors="replace").read().splitlines()
    cmd = ["journalctl", "--user", "-u", args.journal_unit, "--no-pager", "-o", "short-iso"]
    if args.since:
        cmd += ["--since", args.since]
    if args.until:
        cmd += ["--until", args.until]
    out = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if out.returncode != 0 and not out.stdout:
        sys.exit(f"journalctl failed: {out.stderr.strip()[:200]}")
    return out.stdout.splitlines()


def parse(lines):
    rows, marks = [], []
    for line in lines:
        m = REQ.search(line)
        if m:
            d = m.groupdict()
            rows.append({
                "ts": d["ts"],
                "ts_utc": datetime.datetime.fromisoformat(d["ts"]).astimezone(datetime.timezone.utc)
                .isoformat(timespec="seconds"),
                "key": d["key"],
                "model": d["model"],
                "prompt_tok": int(d["prompt"]),
                "cached_tok": int(d["cached"]),
                "new_tok": int(d["prompt"]) - int(d["cached"]),
                "completion_tok": int(d["comp"]),
                "decode_s": float(d["sec"]),
                "decode_tps": float(d["dec"]),
                "prefill_tps": float(d["pre"]),
                "expert_hit_pct": float(d["hit"]),
                "mtp_accept_pct": round(100 * int(d["acc"]) / int(d["tot"]), 1) if d["tot"] else "",
                "mtp_drafts": int(d["tot"]) if d["tot"] else 0,
            })
            continue
        s = START.search(line)
        if s and s.group("desc"):
            marks.append((s.group("ts"), s.group("desc")))
    return rows, marks


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))]


def summarize(name, rows):
    if not rows:
        print(f"\n== {name}: no requests")
        return
    dec = [r["decode_tps"] for r in rows]
    comp = sum(r["completion_tok"] for r in rows)
    dsec = sum(r["decode_s"] for r in rows)
    prompt = sum(r["prompt_tok"] for r in rows)
    cached = sum(r["cached_tok"] for r in rows)
    cold = [r["prefill_tps"] for r in rows if r["cached_tok"] == 0]
    mtp = [r["mtp_accept_pct"] for r in rows if r["mtp_accept_pct"] != ""]
    print(f"\n== {name}: n={len(rows)}  {rows[0]['ts'][:16]} .. {rows[-1]['ts'][:16]}")
    print(f"   completion {comp/1e3:.1f}K tok in {dsec/3600:.2f}h decode = {comp/dsec if dsec else 0:.1f} tok/s effective")
    print(f"   decode tok/s: median {statistics.median(dec):6.1f}  p10 {pct(dec,.1):6.1f}  "
          f"p90 {pct(dec,.9):6.1f}  min {min(dec):6.1f}  max {max(dec):6.1f}")
    print(f"   prompt {prompt/1e6:.2f}M tok, cache hit {100*cached/max(prompt,1):.1f}%, "
          f"new tokens prefilled {sum(r['new_tok'] for r in rows)/1e6:.2f}M")
    if cold:
        print(f"   cold prefill tok/s: median {statistics.median(cold):.0f}  n={len(cold)}")
    if mtp:
        print(f"   MTP acceptance %: median {statistics.median(mtp):.1f}  p10 {pct(mtp,.1):.1f}  "
              f"p90 {pct(mtp,.9):.1f}  (requests with drafts: {len(mtp)}/{len(rows)})")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--file")
    ap.add_argument("--journal-unit", default="rustingstrata-iq2s")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--window", action="append", default=[],
                    help="NAME,ISO_START,ISO_END (repeatable; commas because ISO stamps contain colons)")
    ap.add_argument("--csv")
    args = ap.parse_args(argv[1:])

    lines = read_lines(args)
    rows, marks = parse(lines)
    if not rows:
        sys.exit("no request lines found")

    print(f"parsed {len(rows)} requests; {len(marks)} engine start markers")
    for ts, desc in marks:
        print(f"  {ts}  {desc[:80]}")

    windows = []
    for spec in args.window:
        name, start, end = [p.strip() for p in spec.split(",", 2)]
        windows.append((name, datetime.datetime.fromisoformat(start), datetime.datetime.fromisoformat(end)))
    if not windows:
        # default: split on the mtp telemetry boundary, which is the only
        # unambiguous in-log marker of a serving-mode change
        mtp_rows = [r for r in rows if r["mtp_drafts"]]
        plain = [r for r in rows if not r["mtp_drafts"]]
        windows = [("no MTP drafts", None, None, plain), ("MTP drafts present", None, None, mtp_rows)]
        for name, _, _, v in windows:
            summarize(name, v)
    else:
        for name, start, end in windows:
            v = [r for r in rows if start <= datetime.datetime.fromisoformat(r["ts"]) < end]
            summarize(name, v)

    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        print(f"\nwrote {len(rows)} rows -> {args.csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
