> [!IMPORTANT]
> **This repository is archived and superseded by [victorgmbraga/ps5-nano-store](https://github.com/victorgmbraga/ps5-nano-store).**
>
> **Nano Manager** has been rebranded and moved to the independent **PS5 Nano Store** repository (`victorgmbraga/ps5-nano-store`), alongside all Media-tab utility shortcuts. **Nano JB** (`WKKS00001`) remains in [victorgmbraga/ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb).
>
> **Migrating from `v16`:** download `nano-store-shortcut_v*.elf` (or `nano-store_v*.elf`) from [PS5 Nano Store Releases](https://github.com/victorgmbraga/ps5-nano-store/releases) and send it once via `elfldr`. It keeps the same `WKMG00001` Title ID (`:18191`) so it replaces **Nano Manager** cleanly without duplicating tiles, and **Update Installed** migrates all other shortcuts automatically.

<p align="center">
  <img src="./assets/icon.svg" width="128" />
</p>

<h1 align="center">PS5 Nano Loader</h1>

<p align="center">
  Minimal, self-contained PS5 homescreen WebKit payload loaders.<br>
  Supports firmwares <b>3.00&ndash;13.60</b> via Wobkot Relapse.<br>
  Fork of <a href="https://github.com/itsPLK/ps5-webkit-autoloader">itsPLK/ps5-webkit-autoloader</a>
</p>

## Why PS5 Nano Loader?

WebKit exploits are usually loaded by pointing your PS5's DNS at a third-party server on the internet. If that server goes down, changes, or disappears, your setup breaks.

PS5 Nano Loader installs lightweight, single-purpose homescreen shortcuts directly on your PS5:

- **Self-contained cache, no third-party DNS.** After a one-time install, all files are stored in the console's local HTML5 AppCache. No external host is needed.
- **Fully offline after setup.** Once installed, just launch the shortcut from your PS5 homescreen — no PC, DNS server, or internet connection required (Wobkot Relapse runs fully offline).
- **Silent, one-shot execution.** Each shortcut embeds a single pinned, SHA-256-verified ELF payload. Opening it runs the WebKit exploit on a blank screen, spawns the payload in its own process, applies a RAM-only `SceShellCore` crash guard, and automatically returns to the PS5 homescreen. For Web UI apps (**File Manager**, **Web Server**, and **Nano Manager**), the same single shortcut acts as both launcher and web-interface opener: if the daemon is not running yet it runs the exploit, suppresses duplicate upstream shortcuts (`FMGR88888` / `FAKE00000`), and opens the Web UI in a fresh browser window; on subsequent launches in the same boot it detects the running server on loopback and jumps straight to the Web UI without re-running the exploit.
- **Clean homescreen integration.** The **Nano JB** (`kstuff-ng` + combos) shortcut is maintained in our companion repository [victorgmbraga/ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb) (placed first in the **Games** tab with RAM-only auto-hide and automatic `127.0.0.1` DNS for `nanoDNS`, also installable directly from the PS5 User's Guide via DNS `147.224.218.57`), and **Nano Manager** fetches and updates both `ps5-nano-jb` and `ps5-nano-loader` releases seamlessly in one UI.
- **Isolated and coexists with upstream.** Each profile uses its own PS5 Title ID and loopback AppCache port, so multiple shortcuts coexist cleanly with each other and with upstream `WebKit Autoloader` (`WKAL00001` / `18181`).

> Wobkot supports firmwares **3.00–13.60**, while each bundled payload only runs on the firmwares supported by that upstream release.

## Included Shortcuts (Profiles)

> **Looking for the `kstuff-ng` / `ShadowMountPlus` / `nanoDNS` jailbreak shortcut (`WKKS00001`, Games tab)?**
> It now lives in its dedicated repository: **[victorgmbraga/ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb)** (with direct PS5 User's Guide DNS installation at `147.224.218.57`, **Nano JB** homescreen label, and automatic `127.0.0.1` DNS setup for `nanoDNS`). **PS5 Nano Loader Manager** pulls the latest **Nano JB** variants directly from `victorgmbraga/ps5-nano-jb` releases so you never have to manage two separate tools.

Pre-built Media-tab utility installer ELFs (`nano-loader-<profile>_vN.elf`) and **Nano Manager** (`nano-loader-manager_vN.elf`) are published on the [Releases](https://github.com/victorgmbraga/ps5-nano-loader/releases) page:

<table>
  <tr>
    <td align="center" width="33%">
      <img src="./assets/kstuff-ng-icon.svg" width="64" alt="Nano JB" /><br>
      <b><a href="https://github.com/victorgmbraga/ps5-nano-jb">Nano JB</a></b> <sup><i>companion repo</i></sup><br>
      <sub><code>kstuff-ng</code> + <code>ShadowMountPlus</code> + <code>nanoDNS</code></sub><br>
      <sub>Games tab (1st slot, auto-hides, auto DNS)</sub><br>
      <sub><code>WKKS00001</code> &middot; <code>:18182</code> (via <code>ps5-nano-jb</code>)</sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/pswloader-icon.svg" width="64" alt="PSWloader" /><br>
      <b>PSWloader</b><br>
      <sub><a href="https://github.com/mr-Native/PSWloader">PSWloader</a> <code>v1.4-PRE3.1</code></sub><br>
      <sub>Windows UEFI bootloader</sub><br>
      <sub><code>WKPW00001</code> &middot; <code>:18183</code></sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/ps5-linux-icon.svg" width="64" alt="PS5 Linux" /><br>
      <b>PS5 Linux</b><br>
      <sub><a href="https://github.com/VivaLaVent/ps5-bazzite-deck">ps5-bazzite-deck</a> <code>v3.5.14</code></sub><br>
      <sub>Linux kernel bootloader</sub><br>
      <sub><code>WKLN00001</code> &middot; <code>:18184</code></sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <img src="./assets/icon.svg" width="64" alt="ELF Loader" /><br>
      <b>ELF Loader</b><br>
      <sub><a href="https://github.com/ps5-payload-dev/elfldr">elfldr</a> <code>v0.28</code></sub><br>
      <sub>Payload socket <code>:9021</code></sub><br>
      <sub><code>WKEL00001</code> &middot; <code>:18185</code></sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/ftpsrv-icon.svg" width="64" alt="FTP Server" /><br>
      <b>FTP Server</b><br>
      <sub><a href="https://github.com/ps5-payload-dev/ftpsrv">ftpsrv</a> <code>v0.23</code></sub><br>
      <sub>FTP server <code>:2121</code></sub><br>
      <sub><code>WKFT00001</code> &middot; <code>:18186</code></sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/ps5-smbd-icon.svg" width="64" alt="SMB Server" /><br>
      <b>SMB Server</b><br>
      <sub><a href="https://github.com/Marice/ps5-smbd">ps5-smbd</a> <code>v0.3.0</code></sub><br>
      <sub>SMB2/3 shares <code>:445</code> (<code>ps5</code>/<code>ps5</code>)</sub><br>
      <sub><code>WKSM00001</code> &middot; <code>:18188</code></sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="33%">
      <img src="./assets/websrv-icon.svg" width="64" alt="Web Server" /><br>
      <b>Web Server</b><br>
      <sub><a href="https://github.com/ps5-payload-dev/websrv">websrv</a> <code>v0.35</code></sub><br>
      <sub>Homebrew web hub <code>:8080</code></sub><br>
      <sub><code>WKWS00001</code> &middot; <code>:18187</code></sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/web-file-manager-icon.svg" width="64" alt="File Manager" /><br>
      <b>File Manager</b><br>
      <sub><a href="https://github.com/owendswang/ps5-web-file-manager">ps5-web-file-manager</a> <code>v1.18</code></sub><br>
      <sub>Web file manager <code>:8888</code></sub><br>
      <sub><code>WKFM00001</code> &middot; <code>:18189</code></sub>
    </td>
    <td align="center" width="33%">
      <img src="./assets/ps5save-icon.svg" width="64" alt="PS5Save" /><br>
      <b>PS5Save</b><br>
      <sub><a href="https://github.com/heni0xyz/PS5Save">PS5Save</a> <code>v4</code></sub><br>
      <sub>USB save backup (<code>backup.conf</code>)</sub><br>
      <sub><code>WKSV00001</code> &middot; <code>:18190</code></sub>
    </td>
  </tr>
  <tr>
    <td align="center" colspan="3">
      <img src="./assets/nano-manager-icon.svg" width="64" alt="Nano Manager" /><br>
      <b>Nano Manager</b> <sup><i>online installer &amp; updater shortcut</i></sup><br>
      <sub>Built-in PS5 Nano Loader Manager (<code>127.0.0.1:18199</code>)</sub><br>
      <sub>Install, batch-update &amp; uninstall shortcuts directly from the PS5 homescreen</sub><br>
      <sub><code>WKMG00001</code> &middot; <code>:18191</code></sub>
    </td>
  </tr>
</table>

### Nano JB Variants (`WKKS00001`) — Maintained in [`ps5-nano-jb`](https://github.com/victorgmbraga/ps5-nano-jb)

The three `WKKS00001` jailbreak variants (`kstuff-ng`, `kstuff-shadowmount`, and `kstuff-shadowmount-nanodns`) are built and released exclusively in **[victorgmbraga/ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb)** (all install as **Nano JB** in the Games tab 1st slot with RAM-only auto-hide, plus automatic `127.0.0.1` DNS configuration on the `nanoDNS` combo). You can install or update them either:
- directly inside **Nano Manager** (which fetches `ps5-nano-jb`'s `manifest.json` automatically alongside `ps5-nano-loader`),
- via the public closed DNS (`147.224.218.57`) from your PS5's **User's Guide**, or
- by downloading `nano-jb-<variant>_vN.elf` from [ps5-nano-jb Releases](https://github.com/victorgmbraga/ps5-nano-jb/releases).

<details>
<summary><i>Full profile &amp; release ELF reference (`ps5-nano-loader`)</i></summary>

| Profile (`PROFILE=`) | Release ELF | Homescreen App | Placement | Title ID / AppCache Port |
|---|---|---|---|---|
| `pswloader` | `nano-loader-pswloader_vN.elf` | **PSWloader** | Media tab | `WKPW00001` / `18183` |
| `ps5-linux` | `nano-loader-ps5-linux_vN.elf` | **PS5 Linux** | Media tab | `WKLN00001` / `18184` |
| `elfldr` | `nano-loader-elfldr_vN.elf` | **ELF Loader** | Media tab | `WKEL00001` / `18185` |
| `ftpsrv` | `nano-loader-ftpsrv_vN.elf` | **FTP Server** | Media tab | `WKFT00001` / `18186` |
| `websrv` | `nano-loader-websrv_vN.elf` | **Web Server** | Media tab | `WKWS00001` / `18187` |
| `ps5-smbd` | `nano-loader-ps5-smbd_vN.elf` | **SMB Server** | Media tab | `WKSM00001` / `18188` |
| `web-file-manager` | `nano-loader-web-file-manager_vN.elf` | **File Manager** | Media tab | `WKFM00001` / `18189` |
| `ps5save` | `nano-loader-ps5save_vN.elf` | **PS5Save** | Media tab | `WKSV00001` / `18190` |
| `nano-manager` | `nano-loader-nano-manager_vN.elf` | **Nano Manager** | Media tab | `WKMG00001` / `18191` |

</details>

> **Compatibility note:**
> - Do **not** launch **PS5 Linux** or **PSWloader** after **kstuff-ng** in the same boot — always launch OS loaders from a clean reboot.
> - **ELF Loader**, **FTP Server**, **Web Server**, **SMB Server**, **File Manager**, and **PS5Save** all run standalone from a cold boot without `kstuff`. If you also want `kstuff-ng` in the same boot, launch utility daemons first (or send them through `ELF Loader`).

## Setup Instructions

You need an existing jailbreak to send an installer ELF to your PS5.

### Option A: PS5 Nano Loader Manager *(Recommended — Online Installer, Updater & Uninstaller)*

Send a single ELF to your PS5 to install, update, or uninstall any Nano Loader shortcut directly from the PS5 browser:

1. Download `nano-loader-manager_vN.elf` (run immediately) or `nano-loader-nano-manager_vN.elf` (installs the permanent **Nano Manager** homescreen shortcut `WKMG00001` in the **Media** tab so you can launch it anytime without a PC) from the [Releases](https://github.com/victorgmbraga/ps5-nano-loader/releases) page.
2. Send it to your PS5 using your existing payload loader (for example `elfldr`).
3. The PS5 browser opens **PS5 Nano Loader Manager** (`http://127.0.0.1:18199/`), fetches the latest release catalogs (`manifest.json`) from both **[ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb)** and **`ps5-nano-loader`** over verified HTTPS, and scans already-installed shortcuts under `/user/app/`:
   - **Install:** pick your **Nano JB** variant (`WKKS00001`, sourced from `ps5-nano-jb`) and/or any Media-tab utility shortcuts, then select **Install Selected**.
   - **Update All:** select **Update Installed** to batch-update every already-installed shortcut to the latest release from its respective repository (preserving your chosen **Nano JB** variant).
   - **Uninstall:** remove any managed Nano Loader / Nano JB shortcut (also works offline).
4. **Reboot once**, then launch your shortcuts from the PS5 homescreen.

### Option B: Individual Profile Installer *(Offline)*

1. Download the desired `nano-loader-<profile>_vN.elf` (for example `nano-loader-elfldr_vN.elf`) from the [Releases](https://github.com/victorgmbraga/ps5-nano-loader/releases) page — or `nano-jb-<variant>_vN.elf` from [ps5-nano-jb Releases](https://github.com/victorgmbraga/ps5-nano-jb/releases).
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
| **Releases** | Installer ELF + PC host (semver) | Manager ELF (`nano-loader-manager_v*.elf`) + `manifest.json` + individual installer ELFs (`nano-loader-<profile>_v*.elf`) with independent sequential tags (`v1`, `v2`, ...) |

The installer is also hardened:

- The HTTP server binds to `127.0.0.1` only and uses an origin allow-list instead of `*` CORS.
- `/install`, `/exit`, and `/clear-webkit-data` require `POST` plus the `X-WKALI-Request: 1` header.
- Clearing WebKit data during self-heal closes `SceNKWebProcess` first and surgically removes only the active shortcut's loopback origin (`http_127.0.0.1_<port>`) from `ApplicationCache.db` (never following symlinks, rejecting over-long paths, and leaving all other shortcuts' AppCaches and cookies untouched).
- The `/logs` stream and `/version` endpoint (which exposed the foreground user ID) were removed.

If you need Payload Manager, `autoload.txt`, or a first install without an existing jailbreak, use [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) instead.

## Additional Info

<details>
<summary><i>How to update?</i></summary>

The easiest way is to launch `nano-loader-manager_vN.elf` and click **Update Installed** — it downloads, SHA-256-verifies, and runs the latest installer ELF for every Nano Loader shortcut currently installed on your PS5 (preserving your chosen `kstuff-ng` variant).

You can also update any individual shortcut manually by sending its new `nano-loader-<profile>_vN.elf` directly, just like the initial install.
</details>

<details>
<summary><i>Why does the kstuff-ng shortcut disappear after launching?</i></summary>

After confirming `kstuff.elf` started and stayed up, the launcher installs a RAM-only filter in `SceShellUI` (`launcher/shellui_hide.c`) that hides the `kstuff-ng` tile for the rest of the current boot without writing to `app.db` or overwriting the HomeUI fast-boot cache. Once you reboot the PS5, the shortcut reappears automatically in the first slot of the **Games** tab.
</details>

<details>
<summary><i>What happens if the AppCache download is corrupted during install?</i></summary>

The installer has a silent one-shot cache self-heal (`?retry=1` loop guard). If triggered, it closes the browser and surgically clears only the active shortcut's origin (`http_127.0.0.1_<port>`) from `ApplicationCache.db` before retrying — other installed shortcuts and cookies are left untouched (only falling back to resetting `ApplicationCache.db*` if SQLite itself reports database corruption).
</details>

<details>
<summary><i>How are bundled payload versions managed?</i></summary>

Each profile in `profiles/*.json` pins an exact upstream release tag and SHA-256 digest, verified at build time before embedding into the one-shot launcher. Updating a bundled payload requires updating its profile and rebuilding the installer ELF (checked weekly in CI via `tools/check_updates.py`).
</details>

## For Developers

If you want to create or test standalone JavaScript WebKit payloads over the network (port `9027`), check out [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader), which this project builds on.

### Building

Clone with recursive submodules:

```sh
git clone --recurse-submodules https://github.com/victorgmbraga/ps5-nano-loader.git
```

Build an installer ELF using **Docker** or **rootless Podman** (builds the `ps5-nano-loader-sdk` image automatically on first run):

```sh
# Default profile (elfldr)
./build_release.sh

# Specific profile
PROFILE=ps5-linux ./build_release.sh

# Online Manager ELF (nano-loader-manager_v*.elf)
PROFILE=manager ./build_release.sh

# Optional version / behavior overrides
PROFILE=elfldr BUILD_TYPE=stable CUSTOM_VERSION=custom ./build_release.sh
```

Useful `Makefile` targets:

- `make test` — runs all offline Python and Node.js test suites (profiles, modular staging, HTTP policy, WebKit cleaner, browser close, `SceShellCore` guard, `SceShellUI` hide, home placement, release manifest, Manager C modules, installer & runner flows).
- `make test-native` — runs the stubbed native installer helper tests.
- `make all` / `make manager` / `make page` — compiles directly on the host (requires a local [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk) via `PS5_PAYLOAD_SDK` or `/opt/ps5-payload-sdk`; `./build_release.sh` runs inside the `ps5-nano-loader-sdk` container built from `Dockerfile.sdk`).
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
- **Multi-payload combo profiles:** replace `"payload": { ... }` with `"payloads": [ { ... }, { ... } ]` (up to 8 sequential ELFs). Each entry is stored raw-DEFLATE compressed inside `runner.elf`, inflated one at a time via `puff()`, and supports per-item `"deduplicate"`, `"retry_on_early_exit"`, `"verify_ms"`, `"delay_after_ms"`, and `"required"` (a failed required step aborts dependent steps and skips `hide_after_launch`).
- **Mutually exclusive variants (`"variant_of"`):** set `"variant_of": "kstuff-ng"` when a profile intentionally shares a base profile's exact `title_id`, `port`, and `thread_name` so users can choose one variant without colliding with independent shortcuts.
- **Optional homescreen behavior:**
  - `"hide_after_launch": true` — hides the shortcut in `SceShellUI` RAM after a confirmed launch until reboot (override at build time with `HIDE_AFTER_LAUNCH=0`).
  - `"display_location": 138` and `"sort_priority": 50` — places the shortcut in the **Games** tab first slot (override at build time with `DISPLAY_LOCATION=0 SORT_PRIORITY=0` to keep the default **Media** tab).
  - `"web_ui": { "port": 8888, "path": "/", "probe_path": "/icon0.png", "auto_open": true }` — enables single-shortcut Web UI routing: `app.js` probes the loopback port first (skipping Wobkot if the daemon is already running and navigating straight to the Web UI), whitelists that loopback origin in `cache.appcache`, and (when `"auto_open": true`) `runner.elf` opens the Web UI in a clean browser window once the port starts listening.
  - `"suppress_app_ids": ["FMGR88888"]` — prevents unmodified upstream daemons from installing a duplicate homescreen shortcut alongside the unified Nano Loader tile by placing a marker blocker file at `/user/app/<TITLE_ID>` (and uninstalling any previously registered duplicate). Uninstalling the shortcut via Nano Manager cleans up the marker file automatically.
- **Reserved Title IDs and ports:** avoid colliding with upstream `WKAL00001`/`18181`, remote-loader `WKRL00001`/`18180`, Manager HTTP port `18199`, and the included profiles (`WKKS00001`/`18182`, `WKPW00001`/`18183`, `WKLN00001`/`18184`, `WKEL00001`/`18185`, `WKFT00001`/`18186`, `WKWS00001`/`18187`, `WKSM00001`/`18188`, `WKFM00001`/`18189`, `WKSV00001`/`18190`, `WKMG00001`/`18191`).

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
* **[drakmor](https://github.com/drakmor)** — [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus) and [nanoDNS](https://github.com/drakmor/nanoDNS)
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
