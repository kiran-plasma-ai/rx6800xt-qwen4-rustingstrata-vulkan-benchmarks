# Log

## 2026-12-08

- Renamed from `rs-qwen4-6800xt` to `rx6800xt-qwen4-rustingstrata-vulkan-benchmarks`.
  Absolute home paths in the docs and the unit became `$HOME/...` and `%h/...`,
  and the operator's LAN hostnames were trimmed from `--allowed-hosts`; the
  numbers are unaffected, the flags are the same.

- Repo created to hold the engine-side work separately from the harness
  comparison, which stays in its own repo.
- Seeded with the measurements already taken: 2,212 request lines from the
  service journal spanning the pre-1.7.0 binary (MTP 0) and 1.7.0 (MTP 4), plus
  the install path, flag and log-format facts. See
  `03_results/2026-12-08-rates.md`.
- Scope narrowed to installation, results and analysis. The active rate probe
  and the protocol scaffolding were removed; `_tools/tps.py` stays because it
  regenerates the numbers from the journal.
- Open: the 99 -> 161 tok/s decode step is unattributed because the build and
  `--mtp` changed together. What settles it: one idle restart of
  1.7.0 with `--mtp 0`, every other flag unchanged, ~30 requests, then the same
  with `--mtp 4`. It needs a service restart, so it waits for the harness matrix
  to finish.
- Open: SWE-bench harness results (omp / jcode / kimi) will land here later as
  `03_results/swebench-*.md`.
- Open: `--kv` and `--chunk` have never been measured in isolation.
- Open: the 1.7.0 window contains two binaries (07:41 `v1.7.0-37-g4796415`,
  08:24 onward `ba6ca30`/`v1.7.0-39-gba6ca30`); only one request predates the
  swap, so the reported 1.7.0 numbers are the post-08:24 binary.
- Open: `--threads` is unset, so the engine calibrated 4 expert threads on a
  6-core CPU. Never compared with 6.
- Open: `--usage-log <file>` would replace journal scraping with one JSON line
  per request. Not in the unit; needs a restart.
- Open: nothing samples GPU temperature or power during a run, so throttling is
  unexcluded over long spans.
- Open: host snapshot is `01_hardware/output/host-20261208.json`; regenerate
  after any driver, kernel or GPU change.
