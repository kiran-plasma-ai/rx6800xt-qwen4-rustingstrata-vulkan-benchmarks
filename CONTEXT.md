---
type: Workspace Contract
title: "rx6800xt-qwen4-rustingstrata-vulkan-benchmarks - install, then measure what it did"
description: "Three stages: the machine, the service that runs on it, and the results the service log yields."
generated:
  by: "agent/1.0"
  at: "2026-12-08T10:10:00+01:00"
stale_after: "2027-06-01"
---

# rx6800xt-qwen4-rustingstrata-vulkan-benchmarks

One question: how fast is this model on this GPU with this engine, and what
exactly do the flags buy. This repo carries installation instructions, the
numbers already measured, and the analysis that produced them. No benchmark
harness lives here.

| Stage | Job |
|---|---|
| `01_hardware` | Pin the machine: GPU, driver, VRAM, power |
| `02_service` | Pin the instrument: unit file, flags, endpoints, log format |
| `03_results` | The measured numbers, with the caveats that limit them |

## Products

| Product | Path |
|---|---|
| the exact unit that served | `02_service/units/rustingstrata-iq2s.service` |
| dated measurement | `03_results/<date>-<what>.md` |
| per-request rows behind a number | `03_results/data/*.csv` (`_tools/tps.py` writes them) |

## Status

A number counts when the file that states it also names the engine checkout
(`/props` reports only `rustingstrata 1.7.0`, no commit), the `--mtp` / `--kv` /
`--ctx` in force, and the sample size.
`log.md` records what changed and what is still open.
