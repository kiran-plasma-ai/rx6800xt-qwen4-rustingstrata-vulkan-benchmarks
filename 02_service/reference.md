---
type: Reference
title: "Service: install, flags, log format"
description: "How to build and run RustingStrata for Qwen4-35B-A3B on Vulkan: fork, build, unit, what each flag does per --help, and how to read the log."
generated:
  by: "agent:jcode"
  at: "2026-12-08T10:45:00+01:00"
sources:
  - id: unit
    resource: "units/rustingstrata-iq2s.service"
    title: "the unit as installed and running"
    author: "human:joe"
  - id: fork
    resource: "https://github.com/kiran-plasma-ai/RustingStrata"
    title: "our fork of RustingStrata"
    author: "organization:kiran-plasma-ai"
  - id: upstream
    resource: "https://github.com/RustingStudio/RustingStrata"
    title: "upstream RustingStrata"
    author: "organization:RustingStudio"
  - id: help
    resource: "target/release/rustingstrata serve --help"
    title: "flag text quoted below, current build"
    author: "software:rustingstrata/1.7.0"
---

# Service

## Install

Source: **our fork** [kiran-plasma-ai/RustingStrata](https://github.com/kiran-plasma-ai/RustingStrata),
which tracks upstream [RustingStudio/RustingStrata](https://github.com/RustingStudio/RustingStrata).
The paths below assume the engine is at `$HOME/src/RustingStrata` and the
models under `$HOME/models`; change them to your layout. The unit file here
uses systemd's `%h` (home directory) where the installed one had a literal
absolute path, and drops the operator's LAN hostnames from `--allowed-hosts`.

```bash
git clone https://github.com/kiran-plasma-ai/RustingStrata $HOME/src/RustingStrata
cd $HOME/src/RustingStrata
cargo build --release          # -> target/release/rustingstrata
```

The binary that produced the 2026-12-08 numbers was built from the local tree
committed as `ba6ca30` (`git describe` = `v1.7.0-39-gba6ca30`). That work is not
pushed to the fork: `git branch --contains ba6ca30` shows only the local `main`
(14 commits ahead of `origin/main`) and `pr/rustingstrata-local`. So a fresh
clone of the fork builds the base engine, not the exact binary measured here.
Pin whatever revision you measure with and record it beside the numbers.

Needed on the box: a Rust toolchain, Mesa/Vulkan (`vulkaninfo --summary` should
list `AMD Radeon RX 6800 XT (RADV NAVI21)`), the weights and the PLE table:

```
$HOME/models/qwen4/iq2_s/UD-IQ2_S-1207/Qwen4-35B-A3B-UD-IQ2_S-00001-of-00002.gguf
$HOME/models/qwen4/engram-q8/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file
```

The weights are 25,540,333,856 B (25.5 GB, 23.8 GiB) across two shards; only the
first shard path is passed and the engine finds the rest.

Install the unit as a **user unit** and start it by hand. It is deliberately not
boot-enabled:

```bash
mkdir -p ~/.config/systemd/user
cp 02_service/units/rustingstrata-iq2s.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user start rustingstrata-iq2s.service
systemctl --user status rustingstrata-iq2s.service
systemctl --user stop rustingstrata-iq2s.service
```

The same command line without systemd (foreground, or for a one-flag change):

```bash
$HOME/src/RustingStrata/tools/logfilter-serve.sh \
  $HOME/src/RustingStrata/target/release/rustingstrata serve \
    --model $HOME/models/qwen4/iq2_s/UD-IQ2_S-1207/Qwen4-35B-A3B-UD-IQ2_S-00001-of-00002.gguf \
    --gpu --backend vulkan \
    --ctx 131072 --kv q4 --chunk 2048 --mtp 4 \
    --reasoning-effort high --short 32 --vram-margin 512 \
    --alias qwen4-iq2s-rs \
    --ple $HOME/models/qwen4/engram-q8/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file \
    --addr 0.0.0.0:8882 \
    --allowed-hosts host.docker.internal,172.17.0.1
```

`logfilter-serve.sh` keeps the one-line-per-request log and drops per-chunk
progress. `Slice=ai.slice` keeps the engine out of the desktop's CPU budget.

First startup line after `settings:` is the effective configuration, and it is
the fastest way to see what the calibration chose:

```
[08:25:10] settings: ctx 131072, kv q4, chunk 2048 (flag), mtp 4 (flag),
  short 32 (flag), threads 4 (default), cache-ram 4096 MB
```

`threads 4 (default)` matters: `--threads` is unset in the unit, so the engine
calibrated 4 expert threads on a 6-core CPU. Nobody has compared that with 6.

## Endpoints

| route | note |
|---|---|
| `POST /v1/chat/completions` | OpenAI-compatible, streaming or not; llama.cpp-style `timings` in the reply |
| `POST /v1/messages` | Anthropic-shaped, same model |
| `GET /v1/models` | reports the `--alias`, plus `n_ctx`, `n_ctx_train`, accepted `reasoning_effort` values |
| `GET /props` | `build_info`, `model_alias`, `n_ctx`, `total_slots`, `n_ctx_train` |
| `GET /` | chat page (`--no-webui` turns it into 404) |
| `GET /api/stats` | 200; live counters |
| `POST /api/load` | switch model from `--models-dir` |
| `GET /slots` | **404**: there is no slot listing to poll |
| `POST /slots/{id}?action=save\|restore` | 501 without `--slot-save-path` (not set here) |

Verified on 2026-12-08 against the running service: `/props`, `/v1/models`,
`/api/stats`, `/` return 200; `GET /slots` returns 404; `POST /slots/0?action=save`
returns 501. Anything that waits for an idle server by polling `GET /slots` will
hang or misread, so poll `/props` or the journal.

`/props` reports `build_info` as `rustingstrata 1.7.0`: a version, not a commit.
Record the checkout beside it, or the number cannot be traced later.

Clients get reasoning only if they ask: send
`chat_template_kwargs: {"enable_thinking": true, "preserve_thinking": true}`. A
top-level `reasoning_effort` alone is ignored by the engine; `/v1/models` lists
the values it does accept (`off`, `low`, `high`, `xhigh` on this build).

## Flags

Text in quotes is from `rustingstrata serve --help` on this build; "measured" is
what this box showed, and only the rows with a `03_results/` reference are
measured at all.

| flag | value here | what it does | measured |
|---|---|---|---|
| `--model` | `UD-IQ2_S-1207/...-00001-of-00002.gguf` | weights, 2 shards | - |
| `--gpu --backend vulkan` | vulkan | "GPU backend: cuda, vulkan or hip"; default is cuda if it loads, else vulkan | - |
| `--ctx` | 131072 | "GPU context length (KV cache size) in tokens"; default 4096. Model is trained to 1,048,576, so this is 1/8 of it | decode falls with prompt length, -19% >64K vs <15K |
| `--kv` | q4 | "KV cache format (GPU): f16, q8 (q8_0, half KV memory), q4 (q4_0, quarter KV memory), q2 ..."; default f16 | not isolated |
| `--chunk` | 2048 | "Prefill chunk in tokens (GPU; 0 = token by token)"; default calibrated, else 4096. Shorter chunks = shorter pauses for other slots, more overhead | not isolated |
| `--mtp` | 4 | "Speculative decoding with the model's MTP draft head, N drafts per step (GPU; greedy output unchanged...)"; default calibrated, else 0 | decode 99 -> 161 tok/s, but **the build changed in the same restart** |
| `--spec-draft-n-max` | default 16 | drafts verified per step | - |
| `--reasoning-effort` | high | effort for a request that names none; a request's own value wins | - |
| `--ple` | `engram-Q8_0.gguf_file` | the GGUF holding the PLE n-gram table (`per_layer_token_embd`) for weights without one (`-noPLE`), or a different quant of that table | - |
| `--short` | 32 | "Prompts shorter than this skip the batched prefill" | - |
| `--vram-margin` | 512 | "VRAM left free after placing expert layers, in MB" | 15.3 of 15.98 GiB used in practice |
| `--alias` | `qwen4-iq2s-rs` | the name in `/v1/models` and replies, whatever file is loaded | - |
| `--addr` | `0.0.0.0:8882` | bind address | - |
| `--allowed-hosts` | 4 hosts | extra `Host` names accepted for the chat page, model list and stats | - |
| `--parallel` | default 1 | "Requests answered at once (GPU)... MTP drafting is off" when >1 | unset, so 1 slot and MTP stays on |
| `--threads` | unset | "CPU threads for expert work"; default calibrated | startup line says 4 |
| `--usage-log` | unset | "Append one JSON line per chat request (time, key name, token counts, timings, how it finished)" | would replace the journal scraping; needs a restart |

Environment: `STRATA_MTP_ADAPT=1` (adapt MTP depth to acceptance),
`STRATA_NO_UPDATE_CHECK=1`, and
`LogFilterPatterns=~^\[[0-9:]+\] decode:` in the unit to drop per-chunk decode
progress lines at the journal boundary.

## Log format

One line per finished request, in the journal:

```
[10:00:46] done: key=open model=qwen4-iq2s-rs prompt=49499 tok (49381 cached)
  -> 152 tok in 1.05 s, decode 144.9 tok/s, prefill 92.5 tok/s,
  expert hit rate 100.0%, MTP drafts accepted 115/156 (73.7%), finish=tool_calls
```

| field | meaning |
|---|---|
| `prompt` / `(cached)` | prompt tokens, and how many came from the prefix cache |
| `-> N tok in X s` | completion tokens and **decode time only** (`N / decode_tps = X`) |
| `decode` | generation rate, the headline number |
| `prefill` | rate over the *uncached* part of the prompt |
| `expert hit rate` | MoE routing cache; 100% observed on single-request traffic |
| `MTP drafts accepted a/b` | speculative acceptance; decode tracks it (see 03_results) |
| `finish` | `tool_calls` / `stop` / `length` |

Startup lines carry the unit description and then the settings line quoted
above. A crash reads `Main process exited, code=exited, status=101/n/a` followed
by `Failed with result 'exit-code'`. Every stop recorded on 2026-12-08 reported
status 101, including the deliberate ones while flags were being changed (four
between 07:04 and 07:41), so the code alone does not distinguish a crash from an
operator restart; check the `Stopping ...` line that precedes it. No request
reached the journal during that 07:04-07:41 window.

```bash
journalctl --user -u rustingstrata-iq2s.service --no-pager -o short-iso \
  | grep -E 'done: key='
python3 _tools/tps.py --journal-unit rustingstrata-iq2s --since "-2 hours"
```
