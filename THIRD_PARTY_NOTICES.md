# Third-Party Licenses & Notices

This repository (`ps5-webkit-autoloader`) is licensed under the **GNU General Public License v3.0** (`GPL-3.0`); see [LICENSE](LICENSE).

Build profiles under `profiles/*.json` download pinned, unmodified upstream ELF payloads at build time and bundle them as standalone executables inside the generated installer ELFs (each spawned in its own separate process via `elfldr_spawn()`). Below are the licenses, copyright notices, and corresponding source locations for all third-party components used by this project.

## Submodules, Libraries & Runtime Components

| Component | Upstream Repository | License | Notes |
|---|---|---|---|
| **ps5-webkit-autoloader** (upstream base) | [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) | `GPL-3.0` | Base installer & repository |
| **ps5-webkit-remote-loader** | [itsPLK/ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) | `MIT` | `Copyright (c) 2026 itsPLK` |
| **Wobkot** (vendored in remote-loader) | [ufm42/wobkot](https://github.com/ufm42/wobkot) | `MIT` | `Copyright (c) 2026 ufm42` |
| **ps5-elfldr** | [ps5-payload-dev/elfldr](https://github.com/ps5-payload-dev/elfldr) | `GPL-3.0` | `Copyright (C) 2024 John Törnblom` |
| **ps5-payload-sdk** | [ps5-payload-dev/sdk](https://github.com/ps5-payload-dev/sdk) | `GPL-3.0` | Toolchain, CRT & libraries (including GNU `libmicrohttpd`, `LGPL-2.1-or-later`) |
| **Relapse-RDR2-Fix** (reference) | [skimasklover/Relapse-RDR2-Fix](https://github.com/skimasklover/Relapse-RDR2-Fix) | `GPL-3.0-or-later` | Independent diagnosis of the `SceShellCore` `SERVICE_ID_ADDCONT_ADD_*` whitespace exception referenced by `launcher/shellcore_guard.c` |
| **ps5-syslang** (reference) | [owendswang/ps5-syslang](https://github.com/owendswang/ps5-syslang) | `GPL-3.0-or-later` | Preserved-context `xsave64`/`xrstor64` thread bootstrap pattern referenced by `launcher/shellui_hide_boot.S` |
| **SQLite** (amalgamation `3.46.1`, downloaded on demand) | [sqlite.org](https://www.sqlite.org/) | `Public Domain` | Embedded SQLite engine linked into installers whose profile enables `display_location` or `sort_priority` (`src/home_placement.c`) |

## Embedded Profile Payloads (Downloaded at Build Time)

### `kstuff-ng` (`profiles/kstuff-ng.json`)
- **Upstream & Corresponding Source:** [EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng) (pinned tag in `profiles/kstuff-ng.json`)
- **License:** `GPL-3.0`

### `ps5-linux` (`profiles/ps5-linux.json`)
- **Upstream & Corresponding Source:** [VivaLaVent/ps5-bazzite-deck](https://github.com/VivaLaVent/ps5-bazzite-deck) (`loader/`, building [ps5-linux/ps5-linux-loader](https://github.com/ps5-linux/ps5-linux-loader) `14276a7` with `0BSD`-licensed patches)
- **License:** `GPL-3.0`
- **Icon (`assets/ps5-linux-icon.png`):** Resized from the official `logo.webp` in [ps5-linux/ps5-linux-loader](https://github.com/ps5-linux/ps5-linux-loader) (`GPL-3.0`).

### `elfldr` (`profiles/elfldr.json`)
- **Upstream & Corresponding Source:** [ps5-payload-dev/elfldr](https://github.com/ps5-payload-dev/elfldr) (pinned tag in `profiles/elfldr.json`)
- **License:** `GPL-3.0`

### `pswloader` (`profiles/pswloader.json`) — Noncommercial Notice
- **Upstream:** [mr-Native/PSWloader](https://github.com/mr-Native/PSWloader) (pinned tag in `profiles/pswloader.json`)
- **License:** **`PolyForm-Noncommercial-1.0.0`** — <https://polyformproject.org/licenses/noncommercial/1.0.0>
- **Required Notice (verbatim):**

```text
Required Notice: Copyright (c) 2026, the authors of PSWloader (https://github.com/mr-Native/PSWloader)
```

> **Note:** `PSWloader.elf` is **not** licensed under GPL-3.0 and is restricted to **noncommercial use** under the PolyForm Noncommercial License 1.0.0. In the compiled `webkit-autoloader-pswloader_*.elf` release binary, `PSWloader.elf` is bundled unmodified as an independent executable aggregate spawned in a separate OS process, separate from the GPL-3.0 installer and launcher components.

## Trademarks & Icon Artwork

- **`assets/pswloader-icon.png`** uses the Windows 11 emblem, which is a trademark and copyrighted artwork of **Microsoft Corporation**. This project is not affiliated with or endorsed by Microsoft Corporation.
- **PlayStation** and **PS5** are registered trademarks of Sony Interactive Entertainment Inc.
