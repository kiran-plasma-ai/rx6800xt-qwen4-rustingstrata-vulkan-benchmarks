---
type: Reference
title: "rx6800xt-qwen4-rustingstrata-vulkan-benchmarks"
description: "Install and run Qwen4-35B-A3B UD-IQ2_S on rustingstrata over Vulkan on an RX 6800 XT, plus the measured rates."
generated:
  by: "agent/1.0"
  at: "2026-12-08T10:10:00+01:00"
---

# rx6800xt-qwen4-rustingstrata-vulkan-benchmarks

How to run **Qwen4-35B-A3B (UD-IQ2_S) on rustingstrata over Vulkan on an AMD
RX 6800 XT**, and how fast it actually goes: decode rate, prefill cost, what the
flags change, and what the GPU does while it runs.

- Engine: **our fork** [kiran-plasma-ai/RustingStrata](https://github.com/kiran-plasma-ai/RustingStrata)
  (upstream [RustingStudio/RustingStrata](https://github.com/RustingStudio/RustingStrata)),
  checkout `$HOME/src/RustingStrata`, Vulkan backend only. The binary
  behind these numbers is the local tree `ba6ca30` (`v1.7.0-39-gba6ca30`), which
  is not pushed; the fork's `main` is 14 commits behind it.
- Service: [02_service/units/rustingstrata-iq2s.service](02_service/units/rustingstrata-iq2s.service),
  a hand-started user unit in `ai.slice` on `0.0.0.0:8882`.
- Agent-readable version of this README: [llms.txt](llms.txt).

This repo holds the server. The coding harnesses that drive it live in their own
repository; what they did through this server on 2026-12-08 is written up below.

![llm-visuals dashboard attached to the running server](03_results/rx6800xt-qwen4-rustingstrata-vulkan-benchmarks_llm-visuals.png)

Live view during an agent run, from [llm-visuals](https://github.com/kiran-plasma-ai/llm-visuals)
attached to this server: 190 tok/s decode at the moment of capture, GPU 98%,
263 W, 74 °C, 15.3 of 16.0 GiB VRAM, and the per-request rows behind the log
lines described below. The dashboard's context panel aggregates a longer window
than this repo's measurements and is not the source of any table here.

## Install and run

```bash
# engine
git clone https://github.com/RustingStudio/RustingStrata $HOME/src/RustingStrata
cd $HOME/src/RustingStrata && cargo build --release

# service (user unit, started by hand, never boot-enabled)
mkdir -p ~/.config/systemd/user
cp 02_service/units/rustingstrata-iq2s.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start rustingstrata-iq2s.service

# is it up, and what is it running
curl -s 127.0.0.1:8882/props | python3 -m json.tool
curl -s 127.0.0.1:8882/v1/models | python3 -m json.tool     # qwen4-iq2s-rs

systemctl --user stop rustingstrata-iq2s.service
```

Full detail, including the no-systemd command line, model paths and endpoints:
[02_service/reference.md](02_service/reference.md).

## The rig

| piece | value |
|---|---|
| GPU | AMD Radeon RX 6800 XT (NAVI21, 16 GB), RADV / Mesa 26.3.1, Vulkan 1.4.363 |
| CPU | AMD Ryzen 5 5600X (6c/12t) |
| kernel | 7.3.7-2-cachyos |
| engine | rustingstrata 1.7.0, Vulkan, `--ctx 131072 --kv q4 --chunk 2048 --mtp 4` |
| weights | `Qwen4-35B-A3B-UD-IQ2_S` (2 shards, 25.5 GB), PLE sidecar `engram-Q8_0` |
| endpoint | OpenAI-compatible `/v1/chat/completions`, llama.cpp-style `timings` |

## Numbers (2026-12-08)

| measurement | value |
|---|---|
| decode, MTP 4 | **161 tok/s** median (129-189 p10-p90, max 224), n=545 |
| decode, previous build / MTP 0 | 99 tok/s median (96-101 p10-p90), n=1666 |
| MTP draft acceptance | 76.5% median (59-95 p10-p90) |
| decode vs prompt length | 174 tok/s <15K, 141 tok/s >64K (-19%), acceptance 85% -> 73% |
| cold prefill | 944 tok/s median (1.7.0); 1,217 (previous build) |
| prefill vs decode time | 0.83 h prefill against 0.42 h decode in the 1.7.0 window |
| prefix cache hit (agent traffic) | 88-93% of prompt tokens |
| VRAM | 15.33 GiB of 15.98 GiB, `--vram-margin 512` |
| engine RSS | 7.1 GiB idle-ish, 13.4 GiB under an agent workload |

The 99 -> 161 tok/s step is **confounded**: the build and `--mtp 4` changed in the
same restart, and no 1.7.0-without-MTP sample exists (zero requests reached the
journal during the MTP-0 window). Detail, the binary split inside the 1.7.0
period, and the limits: [03_results/2026-12-08-rates.md](03_results/2026-12-08-rates.md).

## Harness comparison (2026-12-08)

Two coding harnesses drove this server through 11 SWE-bench instances each, both
asked to reason, on the flags above:

| metric | omp | jcode |
|---|---|---|
| resolved | **9 / 11** | 8 / 11 |
| wall median | **125 s** | 315 s |
| prompt tokens, median | 0.67M | 0.99M |
| prefix-cache ratio | **0.96** | 0.80 |
| GPU utilisation | 52% | **92%** |

They fail the same two instances and disagree once. omp is faster per cell but
bursty: two cells hold most of its tokens, and its cache ratio explains why a
large token count still arrives cheap. Its cells are not GPU-bound, so faster
decode would not shorten them. Details, per-instance table and caveats:
[03_results/2026-12-08-swebench-omp-vs-jcode.md](03_results/2026-12-08-swebench-omp-vs-jcode.md).

## Layout

```
01_hardware/   GPU, driver, VRAM, power sources, host snapshot
02_service/    install, endpoints, the systemd unit, every flag, log format
03_results/    dated measurement write-ups, screenshots, csv rows behind them
_tools/        tps.py (journal lines -> per-request rates)
index.md       bundle index
llms.txt       install + run + numbers in one file
log.md         what changed, what is open
```

## Rules

1. One change at a time. Build, `--mtp`, `--kv` and `--ctx` are separate
   variables; changing two together produces an unattributable number.
2. The service is started by hand and is not boot-enabled. Never restart it
   under a running benchmark.
3. A rate measured with another client in flight is not a rate.
4. `in X s` in the engine log is decode time only; prefill is separate.
5. Keep the flags with the number (the unit file is copied into
   `02_service/units/` for exactly this reason).
