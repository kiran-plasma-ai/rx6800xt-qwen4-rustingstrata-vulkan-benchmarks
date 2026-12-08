---
type: Reference
title: "Hardware: RX 6800 XT, driver, VRAM, power"
description: "The machine side of every number: GPU, RADV version, the VRAM ceiling the flags push against, and the sysfs readouts that show throttling."
generated:
  by: "agent:jcode"
  at: "2026-12-08T10:50:00+01:00"
sources:
  - id: snapshot
    resource: "output/host-20261208.json"
    title: "captured 2026-12-08 10:07 while the service was running"
    author: "agent:jcode"
  - id: unit
    resource: "../02_service/units/rustingstrata-iq2s.service"
    title: "the flags this hardware is driven with"
    author: "human:joe"
---

# Hardware

## GPU

| item | value |
|---|---|
| card | AMD Radeon RX 6800 XT (NAVI21, `[1002:73bf]` rev c1) |
| VRAM | 17,163,091,968 B = 15.98 GiB |
| used while serving | 16,460,828,672 B = 15.33 GiB (96% of it) |
| Vulkan | 1.4.363, `AMD Radeon RX 6800 XT (RADV NAVI21)` |
| driver | Mesa 26.3.1 (`Mesa 26.3.1-arch3.5`) |
| backend | `--backend vulkan`; the engine has cuda / vulkan / hip and defaults to cuda if it loads, so vulkan is explicit here |

VRAM is the binding constraint, not compute. At `--ctx 131072 --kv q4
--vram-margin 512` the model plus KV cache plus expert slots leaves ~0.65 GiB
free, so a larger context, a higher `--kv` precision, or a second slot will fail
to load rather than run slowly.

## Host

| item | value |
|---|---|
| CPU | AMD Ryzen 5 5600X, 6 cores / 12 threads |
| expert threads actually used | 4, chosen by engine calibration (`threads 4 (default)`); `--threads` is unset |
| kernel | 7.3.7-2-cachyos |
| RAM | 31 GiB, plus 31 GiB zram swap |
| engine RSS | 7.1 GiB idle-ish, 13.4 GiB under an agent workload; expert residency moves it, so never quote one number without the workload |

## Readouts

```bash
# utilisation, VRAM, clocks
cat /sys/class/drm/card*/device/gpu_busy_percent
cat /sys/class/drm/card*/device/mem_info_vram_used
cat /sys/class/drm/card*/device/mem_info_vram_total
cat /sys/class/drm/card*/device/pp_dpm_sclk        # current DPM level

# power (microwatts)
cat /sys/class/drm/card*/device/hwmon/hwmon*/power1_average
cat /sys/class/drm/card*/device/hwmon/hwmon*/power1_cap

# thermal
cat /sys/class/drm/card*/device/hwmon/hwmon*/temp1_input      # edge, millidegrees
cat /sys/class/drm/card*/device/hwmon/hwmon*/temp2_input      # junction
```

Why these matter for measurement:

- A junction-temperature rise shows up as a decode-rate drop with no flag
  change. No thermal sampling was done for the 2026-12-08 numbers, so a
  throttling component is not excluded there.
- The GPU is shared with the desktop compositor: a few percent of utilisation
  and some VRAM, plus CPU contention on a 6-core box. Record whether the
  session was active.
- zram is normally in use. Before blaming the engine for a slowdown, check swap.

## What must be recorded with a number

GPU model, Mesa/radv version, kernel, the unit file from
`../02_service/units/`, the engine checkout (not just `/props`, which reports
`rustingstrata 1.7.0` with no commit), whether the desktop session was active,
and the ambient temperature if the run was long.
