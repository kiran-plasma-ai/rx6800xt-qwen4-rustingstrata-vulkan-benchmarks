---
type: Catalog
title: "rx6800xt-qwen4-rustingstrata-vulkan-benchmarks routing"
description: "Where to look for installation steps, the flags, the log format, or a measured number."
generated:
  by: "agent/1.0"
  at: "2026-12-08T10:10:00+01:00"
---

# rx6800xt-qwen4-rustingstrata-vulkan-benchmarks

Qwen4-35B-A3B on rustingstrata over Vulkan, RX 6800 XT. Read `CONTEXT.md`, then
only the file you need.

| You want to | Go to |
|---|---|
| install and start the service | `llms.txt`, or `02_service/reference.md` "Install" |
| know what a flag does or why `--mtp 4` | `02_service/reference.md` |
| read the engine log | `02_service/reference.md` "Log format" |
| know the GPU, driver, VRAM, power sources | `01_hardware/reference.md` |
| read the measured rates | `03_results/2026-12-08-rates.md` |
| turn journal lines into rates | `_tools/tps.py` |
| see the rows behind a number | `03_results/data/` |
| know what changed and what is open | `log.md` |

## Rules

1. Name the flags with every number; they are in `02_service/units/`.
2. The service is started by hand; never restart it under a running benchmark.
3. One variable per experiment: build, `--mtp`, `--kv`, `--ctx` are separate.
4. `in X s` in the log is decode time; prefill is reported separately.
5. A rate measured with another client in flight is not a rate.
