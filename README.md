<p align="center">
  <img src="./assets/icon.svg" width="128" />
</p>
<h1 align="center">PS5 Nano Loader</h1>

<p align="center">
  Minimal, self-contained PS5 homescreen WebKit payload loaders.<br>
  Supports firmwares <b>3.00&ndash;13.60</b> via Wobkot Relapse.
</p>

<p align="center">
  Fork of <a href="https://github.com/itsPLK/ps5-webkit-autoloader">itsPLK/ps5-webkit-autoloader</a> &middot;
  Other Autoloaders:
  <a href="https://github.com/itsPLK/ps5-y2jb-autoloader">Y2JB</a> |
  <a href="https://github.com/itsPLK/ps5-bdjb-autoloader">BD-JB</a> |
  <a href="https://github.com/itsPLK/ps5-lua-autoloader">Lua</a>
</p>

## Why PS5 Nano Loader?

WebKit exploits are usually loaded by pointing your PS5's DNS at a third-party server on the internet. If that server goes down, changes, or disappears, your setup breaks.

PS5 Nano Loader installs lightweight, single-purpose homescreen shortcuts directly on your PS5:

- **Self-contained cache, no third-party DNS.** After a one-time install, all files are stored in the console's local HTML5 AppCache. No external host is needed.
- **Fully offline after setup.** Once installed, just launch the shortcut from your PS5 homescreen — no PC, DNS server, or internet connection required (Wobkot Relapse runs fully offline).
- **Silent, one-shot execution.** Each shortcut embeds a single pinned, SHA-256-verified ELF payload. Opening it runs the WebKit exploit on a blank screen, spawns the payload in its own process, applies a RAM-only `SceShellCore` crash guard, and automatically returns to the PS5 homescreen.
- **Clean homescreen integration.** The default **kstuff-ng** shortcut is placed first in the **Games** tab and hides itself strictly in `SceShellUI` RAM once running, reappearing automatically after a reboot without modifying `app.db`.
- **Isolated and coexists with upstream.** Each profile uses its own PS5 Title ID and loopback AppCache port, so multiple shortcuts coexist cleanly with each other and with upstream `WebKit Autoloader` (`WKAL00001` / `18181`).

> Wobkot supports firmwares **3.00–13.60**, while each bundled payload only runs on the firmwares supported by that upstream release.

## Included Shortcuts (Profiles)

Pre-built installer ELFs for all included profiles are published on the [Releases](https://github.com/victorgmbraga/ps5-nano-loader/releases) page:

| Profile (`PROFILE=`) | Release ELF | Homescreen App | Placement | Title ID / Port | Bundled Payload |
|---|---|---|---|---|---|
| `kstuff-ng` *(default)* | `nano-loader-kstuff-ng_vN.elf` | **kstuff-ng** | Games tab (1st slot, auto-hides in RAM) | `WKKS00001` / `18182` | [EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng) `v1.05` |
| `pswloader` | `nano-loader-pswloader_vN.elf` | **PSWloader** | Media tab | `WKPW00001` / `18183` | [mr-Native/PSWloader](https://github.com/mr-Native/PSWloader) `v1.4-PRE3.1` |
| `ps5-linux` | `nano-loader-ps5-linux_vN.elf` | **PS5 Linux** | Media tab | `WKLN00001` / `18184` | [VivaLaVent/ps5-bazzite-deck](https://github.com/VivaLaVent/ps5-bazzite-deck) `v3.5.14` (`ps5-linux-loader` `14276a7` + patches) |
| `elfldr` | `nano-loader-elfldr_vN.elf` | **ELF Loader** | Media tab | `WKEL00001` / `18185` | [ps5-payload-dev/elfldr](https://github.com/ps5-payload-dev/elfldr) `v0.28` (`0.0.0.0:9021`) |
| `ftpsrv` | `nano-loader-ftpsrv_vN.elf` | **FTP Server** | Media tab | `WKFT00001` / `18186` | [ps5-payload-dev/ftpsrv](https://github.com/ps5-payload-dev/ftpsrv) `v0.23` (FTP on port `2121`) |
| `websrv` | `nano-loader-websrv_vN.elf` | **Web Server** | Media tab | `WKWS00001` / `18187` | [ps5-payload-dev/websrv](https://github.com/ps5-payload-dev/websrv) `v0.34` (Homebrew web hub on port `8080`) |
| `ps5-smbd` | `nano-loader-ps5-smbd_vN.elf` | **SMB Server** | Media tab | `WKSM00001` / `18188` | [Marice/ps5-smbd](https://github.com/Marice/ps5-smbd) `v0.3.0` (Windows SMB2/3 shares on port `445`, `ps5`/`ps5`) |
| `web-file-manager` | `nano-loader-web-file-manager_vN.elf` | **File Manager** | Media tab | `WKFM00001` / `18189` | [owendswang/ps5-web-file-manager](https://github.com/owendswang/ps5-web-file-manager) `v1.17` (Web UI on port `8888`) |
| `ps5save` | `nano-loader-ps5save_vN.elf` | **PS5Save** | Media tab | `WKSV00001` / `18190` | [heni0xyz/PS5Save](https://github.com/heni0xyz/PS5Save) `v4` (USB save backup daemon via `/mnt/usb0/backup.conf`) |

> **Compatibility note:**
> - Do **not** launch **PS5 Linux** or **PSWloader** after **kstuff-ng** in the same boot — always launch OS loaders from a clean reboot.
> - **ELF Loader**, **FTP Server**, **Web Server**, **SMB Server**, **File Manager**, and **PS5Save** all run standalone from a cold boot without `kstuff`. If you also want `kstuff-ng` in the same boot, launch utility daemons first (or send them through `ELF Loader`).

## Setup Instructions

You need an existing jailbreak to send the installer ELF.

1. Download the desired `nano-loader-<profile>_vN.elf` (for example `nano-loader-kstuff-ng_vN.elf`) from the [Releases](https://github.com/victorgmbraga/ps5-nano-loader/releases) page.
2. Send it to your PS5 using your existing payload loader (for example `elfldr`).
3. The installer silently opens the browser to cache the homescreen page, registers the shortcut app, closes the browser, and exits.
4. **Reboot once**, then launch the shortcut from the PS5 homescreen.

## How to Use

After the one-time install, launch the shortcut directly from the homescreen (**Games** tab for **kstuff-ng**; **Media** tab for all other profiles).

The browser stays intentionally blank during execution, starts the embedded payload automatically, and closes back to the homescreen. There is no `autoload.txt` or runtime payload configuration.

## How This Fork Differs

This project is a fork of [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader). It tracks upstream for WebKit/Wobkot exploit updates, but trades the general-purpose payload manager for smaller, single-purpose shortcuts:

| | Upstream (`ps5-webkit-autoloader`) | PS5 Nano Loader |
|---|---|---|
| **After the exploit** | Starts an `elfldr` daemon on port `9021` and loads payloads via Payload Manager or `autoload.txt` | Runs a one-shot embedded launcher per shortcut (no `autoload.txt` or Payload Manager; no open port except the optional `elfldr` profile on `0.0.0.0:9021`) |
| **Homescreen identity** | `WebKit Autoloader` (`WKAL00001`, AppCache port `18181`) | Dedicated Title ID, loopback port, and custom icon per profile — coexists with upstream without overwriting it |
| **Homescreen UX** | Browser UI with on-screen logs | Silent blank browser with automatic close back to Home, `SceShellCore` RAM guard, and Games-tab placement + RAM-only auto-hide for `kstuff-ng` |
| **Payload choice** | Any ELF/BIN from USB, `/data/ps5_autoloader`, or Payload Manager | One pinned, SHA-256-verified ELF embedded per profile (`kstuff-ng`, `PSWloader`, `PS5 Linux`, `ELF Loader`, `FTP Server`, `Web Server`, `SMB Server`, `File Manager`, `PS5Save`, or custom profiles) |
| **First install** | Already jailbroken, or PC host (`webkit-autoloader-host.py`/`.exe` + DNS) | Already jailbroken only (PC host path removed) |
| **Releases** | Installer ELF + PC host (semver) | Installer ELFs only (`nano-loader-<profile>_v*.elf`) with independent sequential tags (`v1`, `v2`, ...) |

The installer is also hardened:

- The HTTP server binds to `127.0.0.1` only and uses an origin allow-list instead of `*` CORS.
- `/install`, `/exit`, and `/clear-webkit-data` require `POST` plus the `X-WKALI-Request: 1` header.
- Clearing WebKit data never follows symlinks, rejects over-long paths, and bounds directory traversal.
- The `/logs` stream and `/version` endpoint (which exposed the foreground user ID) were removed.

If you need Payload Manager, `autoload.txt`, or a first install without an existing jailbreak, use [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) instead.

## Additional Info

<details>
<summary><i>How to update?</i></summary>

The shortcut content is cached on the console, so updating is identical to the initial install: follow the **[Setup Instructions](#setup-instructions)** using the new release ELF. The installer refreshes the homescreen app and its cached page automatically.
</details>

<details>
<summary><i>Why does the kstuff-ng shortcut disappear after launching?</i></summary>

After confirming `kstuff.elf` started and stayed up, the launcher installs a RAM-only filter in `SceShellUI` (`launcher/shellui_hide.c`) that hides the `kstuff-ng` tile for the rest of the current boot without writing to `app.db` or overwriting the HomeUI fast-boot cache. Once you reboot the PS5, the shortcut reappears automatically in the first slot of the **Games** tab.
</details>

<details>
<summary><i>What happens if the AppCache download is corrupted during install?</i></summary>

The installer has a silent one-shot cache self-heal (`?retry=1` loop guard). If triggered, it clears the current user's WebKit AppCache across all WebKit shortcuts before retrying.
</details>

<details>
<summary><i>How are bundled payload versions managed?</i></summary>

Each profile in `profiles/*.json` pins an exact upstream release tag and SHA-256 digest, verified at build time before embedding into the one-shot launcher. Updating a bundled payload requires updating its profile and rebuilding the installer ELF (checked weekly in CI via `tools/check_updates.py`).
</details>

---

## For Developers

If you want to create or test standalone JavaScript WebKit payloads over the network (port `9027`), check out [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader), which this project builds on.

### Building

Clone with recursive submodules:

```sh
git clone --recurse-submodules https://github.com/victorgmbraga/ps5-nano-loader.git
```

Build an installer ELF using **Docker** or **rootless Podman** (builds the `ps5-nano-loader-sdk` image automatically on first run):

```sh
# Default profile (kstuff-ng)
./build_release.sh

# Specific profile
PROFILE=ps5-linux ./build_release.sh

# Optional version / behavior overrides
PROFILE=kstuff-ng BUILD_TYPE=stable CUSTOM_VERSION=custom HIDE_AFTER_LAUNCH=0 ./build_release.sh
```

Useful `Makefile` targets:

- `make test` — runs all offline Python and Node.js test suites (profiles, modular staging, HTTP policy, WebKit cleaner, browser close, `SceShellCore` guard, `SceShellUI` hide, home placement, installer & runner flows).
- `make test-native` — runs the stubbed native installer helper tests.
- `make all` / `make page` — compiles directly on the host (requires a local [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk) via `PS5_PAYLOAD_SDK` or `/opt/ps5-payload-sdk`; `./build_release.sh` runs `make clean all` inside the SDK container).
- `make dev` — serves the built homescreen page locally at `http://127.0.0.1:8123` for preview.
- `python3 tools/check_updates.py` — checks GitHub for newer upstream releases across all pinned profiles.

See [ARCHITECTURE.md](ARCHITECTURE.md) for full details on the Wobkot/Relapse staging, two-stage `SceRedisServer` bootstrapper + disposable `runner.elf`, `SceShellCore` RAM guard, and `SceShellUI` hide hooks.

### Creating Custom Profiles

Each file in `profiles/<name>.json` defines an independent PS5 homescreen shortcut with its own **Title ID**, **loopback port** (required for isolated HTML5 AppCache), **display name**, **icon** (SVG or `512×512` 8-bit non-interlaced RGB/RGBA PNG), and **embedded ELF payload** (pinned GitHub release or local ELF):

```json
{
  "id": "klogsrv",
  "app_name": "Kernel Log",
  "title_id": "WKKL00001",
  "port": 18191,
  "thread_name": "wkkl.elf",
  "elf_prefix": "nano-loader-klogsrv",
  "icon": "assets/icon.svg",
  "payload": {
    "name": "klogsrv",
    "process_name": "klogsrv.elf",
    "repo": "ps5-payload-dev/klogsrv",
    "tag": "v0.9",
    "asset": "klogsrv-ps5.elf",
    "sha256": "<64-char sha256>",
    "deduplicate": true
  }
}
```

- **Local ELF:** replace `repo`/`tag`/`asset` with `"path": "local/my-payload.elf"` (with optional `"sha256"`).
- **Optional homescreen behavior:**
  - `"hide_after_launch": true` — hides the shortcut in `SceShellUI` RAM after a confirmed launch until reboot (override at build time with `HIDE_AFTER_LAUNCH=0`).
  - `"display_location": 138` and `"sort_priority": 50` — places the shortcut in the **Games** tab first slot (override at build time with `DISPLAY_LOCATION=0 SORT_PRIORITY=0` to keep the default **Media** tab).
- **Reserved Title IDs and ports:** avoid colliding with upstream `WKAL00001`/`18181`, remote-loader `WKRL00001`/`18180`, and the included profiles (`WKKS00001`/`18182`, `WKPW00001`/`18183`, `WKLN00001`/`18184`, `WKEL00001`/`18185`, `WKFT00001`/`18186`, `WKWS00001`/`18187`, `WKSM00001`/`18188`, `WKFM00001`/`18189`, `WKSV00001`/`18190`).

Then build your custom profile with:

```sh
PROFILE=klogsrv ./build_release.sh
```

## Credits

* **[itsPLK](https://github.com/itsPLK)** — original [ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) and [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader)
* **[ufm42](https://github.com/ufm42)** — [Wobkot](https://github.com/ufm42/wobkot), the active userland, ROP, and Relapse base
* **[soniciso1](https://github.com/soniciso1)**, **[ntfargo](https://github.com/ntfargo)** & contributors — [Relapse](https://github.com/soniciso1/relapse)
* **[john-tornblom](https://github.com/john-tornblom)** — [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk), [elfldr](https://github.com/ps5-payload-dev/elfldr), [ftpsrv](https://github.com/ps5-payload-dev/ftpsrv), and [websrv](https://github.com/ps5-payload-dev/websrv)
* **[EchoStretch](https://github.com/EchoStretch)** — [kstuff-ng](https://github.com/EchoStretch/kstuff-ng)
* **[mr-Native](https://github.com/mr-Native)** — [PSWloader](https://github.com/mr-Native/PSWloader)
* **[ps5-linux](https://github.com/ps5-linux/ps5-linux-loader)** & **[VivaLaVent](https://github.com/VivaLaVent/ps5-bazzite-deck)** — PS5 Linux loader
* **[Marice](https://github.com/Marice)** — [ps5-smbd](https://github.com/Marice/ps5-smbd)
* **[owendswang](https://github.com/owendswang)** — [ps5-web-file-manager](https://github.com/owendswang/ps5-web-file-manager) and [ps5-syslang](https://github.com/owendswang/ps5-syslang) (`SceShellUI` thread bootstrap reference)
* **[heni0xyz](https://github.com/heni0xyz)** — [PS5Save](https://github.com/heni0xyz/PS5Save)
* **[skimasklover](https://github.com/skimasklover/Relapse-RDR2-Fix)** — upstream reference for the `SceShellCore` guard
* See [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for runtime, toolchain, and third-party license notices.
* Everyone else contributing to the PS5 homebrew scene.

## Disclaimer

This tool is provided as-is for research and development purposes only. Use at your own risk. The developers are not responsible for any damage, data loss, or consequences resulting from the use of this software.

## License

This project is licensed under the GPL-3.0 License — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled payload licenses and required notices (including the `PolyForm-Noncommercial-1.0.0` notice for `PSWloader`).

## Donate

- [Donate to itsPLK](DONATE.md)
