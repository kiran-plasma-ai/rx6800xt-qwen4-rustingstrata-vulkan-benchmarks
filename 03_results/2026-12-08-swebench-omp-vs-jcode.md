---
type: Report
title: "Two coding harnesses through this server: omp and jcode on 11 SWE-bench instances"
description: "22 graded cells against rustingstrata 1.7.0 with MTP 4: omp 9/11, jcode 8/11, opposite cost profiles, and a prefix-cache ratio that explains the token counts."
generated:
  by: "agent/jcode"
  at: "2026-12-08T11:57:00+01:00"
sources:
  - id: cells
    resource: "data/swebench-rs17-20261208.csv"
    title: "22 per-cell rows: instance, harness, verdict, wall, turns, tokens, cache ratio, patch size, load"
    author: "harness-context-eval-proxy/analysis/swe_cells.py"
  - id: unit
    resource: "../02_service/units/rustingstrata-iq2s.service"
    title: "the engine flags both harnesses talked to"
    author: "human:joe"
---

# omp vs jcode, 11 instances

The point of this run was not the score. It was to see what the server looks like
from two different coding agents on the same engine, same flags, same prompt
family, and to find out which side of the pipeline the time actually goes to.

Both harnesses ran against `rustingstrata 1.7.0`, `--mtp 4`, `--ctx 131072`,
`--kv q4`, `--chunk 2048`, Vulkan, on the box described in
`../01_hardware/reference.md`. Both were configured to actually reason
(`chat_template_kwargs {enable_thinking, preserve_thinking}`), because a
thinking-capable model that is never asked to think measures the wrong thing.

## Method

- 11 SWE-bench-Verified instances, one run each per harness, temperature 0.
- 2700 s hard cap per cell; omp hit it once (django-13112) and that cell counts
  as a failure, which is the honest reading of "did not finish".
- Grading by the official SWE-bench evaluation harness in docker, `f2p` and
  `p2p` both required.
- 22 cells graded. A run began with 48 planned; it was stopped early once the
  pattern was clear, so 11 of the intended instances were reached by both
  harnesses.

## Result

| metric | omp | jcode |
|---|---|---|
| resolved | **9 / 11** | 8 / 11 |
| wall median | **125 s** | 315 s |
| wall total | 86 min | 76 min |
| prompt tokens, median | 0.67M | 0.99M |
| prompt tokens, total | 17.4M | 11.7M |
| turns, median | 30 | 26 |
| prefix-cache ratio, median | **0.96** | 0.80 |
| GPU utilisation, mean | 52% | **92%** |
| peak load1, median | 2.0 | 1.6 |

They disagree on exactly one instance.

| instance | omp | jcode |
|---|---|---|
| astropy-13579 | pass 295 s, 2.07M tok, 58 turns | pass 395 s, 0.99M, 38 |
| django-11555 | pass 105 s, 0.61M, 25 | pass 940 s, 2.67M, 58 |
| django-13112 | **fail** 2700 s (cap), 6.34M, 110 | **fail** 1445 s, 2.86M, 71 |
| django-13410 | pass 30 s, 0.09M, 6 | pass 40 s, 0.12M, 8 |
| matplotlib-24627 | pass 250 s, 1.46M, 42 | pass 840 s, 2.12M, 54 |
| requests-5414 | pass 85 s, 0.19M, 9 | pass 30 s, 0.11M, 8 |
| pytest-7205 | pass 100 s, 0.67M, 30 | pass 75 s, 0.25M, 16 |
| scikit-learn-25102 | pass 1306 s, 4.72M, 80 | pass 315 s, 0.99M, 26 |
| sphinx-11510 | **pass** 125 s, 0.80M, 31 | **fail** 430 s, 1.42M, 49 |
| sympy-21930 | **fail** 60 s, 0.19M, 12 | **fail** 25 s, 0.11M, 8 |
| sympy-22714 | pass 130 s, 0.23M, 13 | pass 25 s, 0.09M, 7 |

## Findings

**Cost profile, not just cost.** omp is 2.5x faster on the median cell but spends
its budget in bursts: two cells (1306 s and 2700 s) hold most of its 17.4M total
prompt tokens, while jcode is slower per cell and much more uniform. Median and
total point in opposite directions, so a single number cannot describe either
harness.

**omp keeps a 0.96 prefix-cache ratio against jcode's 0.80.** omp re-sends its
retained reasoning, which inflates its token counts, but it re-sends a stable
prefix, so nearly all of it is served from the cache and never reaches the
prefill path. That is why "omp used 4.7M tokens on one cell" and "omp is the
cheap one per cell" are both true.

**omp's wall clock is not GPU-bound, jcode's nearly is.** Mean GPU utilisation
52% against 92%. From the GPU's point of view omp is idle half the time, so
faster decode would not shorten an omp cell; for jcode it would.

**Two failures belong to the model, not the harness.** Both fail django-13112 and
sympy-21930. The single disagreement is sphinx-11510, where jcode spent 3.4x the
wall clock and 1.8x the tokens and still produced a patch that does not pass.

**Machine contention did not decide anything.** Median peak load1 was 2.0 (omp)
and 1.6 (jcode) on 12 threads, no timeouts from swap, no OOM. The one cap hit was
a runaway generation loop, not a starved box.

## What this does not establish

- n = 11 instances, one run each, single model, temperature 0. One disagreement
  is one cell, not a ranking.
- The comparison is harness vs harness on one engine build. It does not separate
  "thinking enabled" from MTP 4 from the build itself.
- 48 cells were planned and 24 (the kimi phase) never ran.
- Wall clock here includes harness overhead, not only server time; the
  server-side rates are in `2026-12-08-rates.md`.

## Raw

`data/swebench-rs17-20261208.csv`, 22 rows, one per cell: verdict, wall seconds,
turns, cumulative prompt tokens, prefix-cache ratio, patch bytes, exit code, peak
load1, GPU utilisation. The harness and its runner live in a separate repository;
the CSV is the export that makes these tables reproducible here.
