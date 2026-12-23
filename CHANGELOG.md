# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Dependencies
* Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) to v0.3.2
  - Updated Wobkot to [`728f988`](https://github.com/ufm42/wobkot/tree/728f988); Relapse now works fully offline.
* Updated [ps5-elfldr](https://github.com/itsPLK/ps5-elfldr) to v0.28
* Pinned [kstuff-ng](https://github.com/EchoStretch/kstuff-ng) to `v1.05`.
* Added combo `kstuff-ng` variants sharing the `WKKS00001` / `18182` Games-tab identity: `kstuff-shadowmount` (`kstuff-ng` `v1.05` + [ShadowMountPlus](https://github.com/drakmor/ShadowMountPlus) `1.7beta13`, with verified `.zip` archive extraction support) and `kstuff-shadowmount-nanodns` (`kstuff-ng` `v1.05` + `ShadowMountPlus` `1.7beta13` + [nanoDNS](https://github.com/drakmor/nanoDNS) `0.4`).
* Added [PSWloader](https://github.com/mr-Native/PSWloader) `v1.4-PRE3.1` profile (`WKPW00001`, port `18183`) with custom SVG icon.
* Added [PS5 Linux](https://github.com/VivaLaVent/ps5-bazzite-deck) `v3.5.14` profile (`WKLN00001`, port `18184`, built from upstream `ps5-linux/ps5-linux-loader` `14276a7` + loader patches) with custom SVG icon.
* Added [ELF Loader](https://github.com/ps5-payload-dev/elfldr) `v0.28` profile (`WKEL00001`, port `18185`, listens on `0.0.0.0:9021`).
* Added [FTP Server (`ftpsrv`)](https://github.com/ps5-payload-dev/ftpsrv) `v0.23` (`WKFT00001`, port `18186`), [Web Server (`websrv`)](https://github.com/ps5-payload-dev/websrv) `v0.35` (`WKWS00001`, port `18187`), [SMB Server (`ps5-smbd`)](https://github.com/Marice/ps5-smbd) `v0.3.0` (`WKSM00001`, port `18188`), [File Manager (`ps5-web-file-manager`)](https://github.com/owendswang/ps5-web-file-manager) `v1.18` (`WKFM00001`, port `18189`), and [PS5Save](https://github.com/heni0xyz/PS5Save) `v4` (`WKSV00001`, port `18190`) profiles with custom SVG icons.

### Changed
* Replaced destructive `rm -rf /user/home/<uid>/webkit/shell/*` WebKit self-heal cleanup (`src/webkit_cleaner.c`) with surgical per-origin SQLite cleanup targeting only the active installer's loopback port (`http_127.0.0.1_<port>` / `http_localhost_<port>`) in `appcache/ApplicationCache.db` so self-healing one shortcut never wipes other shortcuts' offline AppCaches or cookies; deferred cleanup in `src/main.c` until `SceNKWebProcess` has cleanly closed (`wkal_wait_browser_closed()`), linked SQLite unconditionally into `installer.elf`, and updated Nano Manager's `batch_worker` (`manager/http_server.c`) to wait for `SceNKWebProcess` exit between sequential installs.
* Removed duplicate `kstuff-ng` / `kstuff-shadowmount` / `kstuff-shadowmount-nanodns` build profiles from `ps5-nano-loader` (reserved `WKKS00001` / `:18182` for [victorgmbraga/ps5-nano-jb](https://github.com/victorgmbraga/ps5-nano-jb), switched default profile to `elfldr`) and updated **Nano Manager** (`manager/http_server.c`, `manager/manifest_parse.c`, `manager/installed_scan.c`, `frontend/manager/index.html`) to fetch and merge release `manifest.json` from both `victorgmbraga/ps5-nano-jb` and `victorgmbraga/ps5-nano-loader` with independent per-repo version tracking and automatic migration of legacy `WKKS00001` installs.
* Fixed a 64 KB PS5 pthread stack overflow in **Nano Manager** (`manager/http_server.c`, `manager/main.c`) that crashed `wkmg.elf` on the first `GET /api/status` request (heap-allocated `ManagerManifest` and `ManagerJobState` snapshots and raised MHD / worker thread stacks to 256 KB), and updated `manager/dns_fallback_ps5.c` to prefer live kernel DNS (`sceNetGetDnsInfo`) before `SceNetCtl` cache.
* Added unified single-shortcut Web UI routing (`web_ui`) and duplicate
  upstream shortcut suppression (`suppress_app_ids`, `src/app_suppress.c`) for
  **File Manager** (`:8888`, suppresses `FMGR88888`), **Web Server** (`:8080`,
  suppresses `FAKE00000`), and **Nano Manager** (`:18199`, fast-path routing):
  reopening the shortcut while the daemon is already listening redirects
  straight to the Web UI without re-running Wobkot/Relapse, cold starts
  automatically open the Web UI in a fresh browser window once the loopback
  port comes up, and uninstalling via Nano Manager cleans up marker blocker
  files automatically.
* Added **PS5 Nano Loader Manager** (`nano-loader-manager_v*.elf`), its
  permanent homescreen shortcut profile **Nano Manager** (`profiles/nano-manager.json`,
  `WKMG00001`, port `18191`, `nano-loader-nano-manager_v*.elf` with custom SVG
  icon), and release `manifest.json` (`tools/gen_release_manifest.py`): an
  all-in-one on-console online installer, batch updater, and uninstaller served
  on `127.0.0.1:18199` using statically linked `libcurl` + `mbedTLS` + embedded
  Mozilla CA bundle (built via root `Dockerfile.sdk`) with PS5 DNS fallback,
  SHA-256 verification, `nano_meta.txt` install tracking (with legacy
  `param.json` fallback), and variant-preserving batch updates.
* Renamed the project and repository to **PS5 Nano Loader** (`ps5-nano-loader`),
  updating release installer ELF names to `nano-loader-<profile>_v*.elf` and
  the SDK container image tag to `ps5-nano-loader-sdk` (existing PS5 Title IDs
  and loopback AppCache ports remain unchanged).
* Switched release versioning to an independent sequential counter (`v1`, `v2`,
  `v3`, ...) derived from pure-integer `v<N>` tags in `tools/gen_version.py`,
  decoupled from upstream `itsPLK/ps5-webkit-autoloader` semver numbers.
* Give the default `kstuff-ng` shortcut its own PS5 identity (`kstuff-ng`,
  Title ID `WKKS00001`, AppCache port `18182`, installer thread `wkks.elf`) so
  it coexists side by side with the upstream `WebKit Autoloader` (`WKAL00001` /
  `18181`) without overwriting it, and added a custom `kstuff-ng` icon.
* Added build profiles (`profiles/*.json`, selected via `PROFILE=<name>`) to
  build independent homescreen shortcuts for single (`payload`) or sequential
  combo (`payloads`) embedded ELF payloads (GitHub release or local ELF), with
  optional `variant_of` identity sharing for mutually exclusive choices,
  raw-DEFLATE payload storage inflated on demand inside `runner.elf` via
  `puff()`, 512x512 RGB/RGBA PNG or SVG icons, and a one-shot launcher.
* Split launcher execution into a minimal `SceRedisServer` bootstrapper
  (`launcher/bootstrap.c`) and a disposable `wkal-runner.elf` process
  (`launcher/runner.c`) that closes the browser first, waits for WebKit/kernel
  memory pressure to settle (preventing `kstuff-ng` `core_main.c:125`
  allocation failures, with one automatic retry), and applies a signature-based
  `SceShellCore` RAM guard (`launcher/shellcore_guard.c`) against malformed
  whitespace `SERVICE_ID_ADDCONT_ADD_*` metadata.
* Added rootless Podman support in `build_release.sh`, PNG icon format
  validation in `tools/profile_config.py`, upstream release checking via
  `tools/check_updates.py` (plus weekly GitHub Actions check), and third-party
  license/notice documentation in `THIRD_PARTY_NOTICES.md` and release notes.
* Replaced remote-loader's `site.js`/`loader.js`/`standalone.js` queue layer
  with a direct Wobkot/Relapse runner in `frontend/autoloader/app.js`, cutting
  unused runtime modules from the AppCache and WebKit heap.
* Enabled silent one-shot WebKit cache self-heal on corrupted installer
  downloads (`?retry=1` guard prevents loops) and clean browser auto-close on
  both installer success and `/exit`.
* Removed all on-screen logs, HUD, logo, progress bars, overlays, and footer
  elements from both the homescreen and installer browser windows so the browser
  stays completely blank during execution.
* Automatically close the PS5 WebKit browser after launching the payload (and
  after the installer finishes) by navigating back to the home screen via
  `libSceShellUIUtil.sprx` (with a JavaScript `window.close()` fallback).
* The homescreen app now starts **kstuff-ng** directly from an embedded one-shot
  launcher. There is no runtime elfldr daemon, no payload socket, and no
  `autoload.txt`/Payload Manager flow.
* Removed the PC host setup path; the installer ELF must be loaded with an
  existing jailbreak.
* Removed the Poops exploit path; the homescreen app always uses Wobkot Relapse.
* Removed the native log stream and legacy version endpoint from the installer.

### Security
* Bind the installer HTTP server to `127.0.0.1` only and replace the `*` CORS
  policy with an origin allow-list.
* Require `POST` plus `X-WKALI-Request: 1` for `/install`, `/exit`, and
  `/clear-webkit-data`.
* Clear WebKit data without following symlinks or truncating long paths.

### CI
* Run the offline and native test suites on pushes, pull requests, and release
  builds.
* Automatically publish a commit-tagged latest release (`v<base>-<sha>`) on
  every push to `main`, with Docker Buildx SDK caching and `build/deps/` caching.

## [v0.8.4] - 2026-11-23

### Dependencies
* Updated Wobkot to [`452046e`](https://github.com/ufm42/wobkot/tree/452046e)
  - Added Relapse support for FW 3.00, 3.10, 3.20, 4.00, 4.02, 4.03, 4.50, and 4.51.

This expands supported firmware to **3.00–13.60**.

## [v0.8.3] - 2026-11-21

### Dependencies
* Updated Wobkot to [`8abe4a9`](https://github.com/ufm42/wobkot/tree/8abe4a9)
  - Updated offsets for FW 5.00, 5.02, 5.10, 5.50, 6.00, 6.02, and 6.50.

## [v0.8.2] - 2026-11-20

* Fixed FW 5.xx being rejected by the Wobkot adapter before exploitation.

### Dependencies
* Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader)
  to commit [`073718c`](https://github.com/itsPLK/ps5-webkit-remote-loader/tree/073718c) (v0.3.1).

## [v0.8.1] - 2026-11-20

### Dependencies
* Updated Wobkot to [`38ad28e`](https://github.com/ufm42/wobkot/tree/38ad28e)
  - Added Relapse support for FW 5.00, 5.02, 5.10, and 5.50.
  - Updated offsets for FW 6.00, 6.02, 13.40, and 13.60.

This expands supported firmware to **5.00–13.60**.

## [v0.8.0] - 2026-11-20

* **Migrated to Wobkot**: Now uses [ufm42's Wobkot](https://github.com/ufm42/wobkot)
  base and Relapse implementation as the preferred exploit,
  with Poops used automatically as the fallback where appropriate.
  This expands supported firmware to **6.00–13.60**.

### Dependencies
* Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader)
  to commit `2c87626`.

## [v0.7.1] - 2026-11-08

* **Fixed Poops stability**: A stability fix for Relapse in v0.7.0 was unintentionally affecting Poops, causing slower runs and more kernel panics.
* **Cleaned up Poops logging**: Poops now shows cleaner, less noisy output.

### Dependencies
* Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) to v0.2.2

## [v0.7.0] - 2026-11-06

Most of this release is changes in [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader), the shared base this project builds on. Main changes:

* **Switched Relapse to [notmaj0r](https://github.com/notmaj0r)'s [Lua implementation](https://github.com/notmaj0r/remote_lua_loader)**: Adapted to run through the remote loader's new Lua runtime (LuaK1t)
* **Fixed freezes/hangs during loading**: Resolved several causes of the loader hanging or freezing mid-load in the shared exploit runner.
* **Modular AppCache loading**: Replaced the monolithic single-file HTML bundle (with payloads inlined as base64) with a modular architecture staged into AppCache, cutting build artifact sizes substantially (`host.py` ~11.9MB → ~3.7MB, installer `.elf` ~3.9MB → ~2.1MB).
* **Automatic exploit selection**: Automatically selects the best exploit based on firmware version and network status:
  - **FW > 12.00 and FW <= 13.60**: Relapse (Poops does not support > 12.00)
  - **FW == 9.05**: Poops (Relapse does not support 9.05)
  - **Active network connection**: Relapse
  - **Offline (FW <= 12.00)**: Poops (works without active network connection)

### Dependencies
* Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) to v0.2.0
* Updated [ps5-unified-autoloader](https://github.com/itsPLK/ps5-unified-autoloader) to v0.1.7

## [v0.6.2] - 2026-10-28

- Updated [ps5-unified-autoloader](https://github.com/itsPLK/ps5-unified-autoloader) to v0.1.6
  - includes bundled [Payload Manager](https://github.com/itsPLK/ps5-payload-manager) v0.6.3
- Updated [ps5-elfldr](https://github.com/itsPLK/ps5-elfldr) to v0.27
- Updated [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) to v0.1.2
  - Added Relapse support for FW 11.40 (credit: [@tidewell](https://github.com/tidewell), [@notmaj0r](https://github.com/notmaj0r))
## [v0.6.1] - 2026-10-08

* **9.05, 11.40 & 11.60**: Added missing offsets to fix Poops support.
  *(Note: Relapse remains unsupported on 9.05 and 11.40)*

## [v0.6.0] - 2026-10-07

### Unified Architecture & Upstream Remote Loader Base
* **Single Shared Base**: WebKit Autoloader is now built on top of [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader), unifying the userland exploit runner, ROP primitives, and payload pipeline across both Poops and Relapse.
* **Developer Iteration & Contributions**: Developers looking to experiment with, test, or improve Poops or Relapse can now do so easily in [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) by loading payloads over the network (port 9027). Any improvements made in that repo can be contributed upstream to directly benefit both projects.

### Dropped umtx2 (FW <= 5.50)
* **Dropped Legacy umtx2 Support**: Support for firmwares 1.00–5.50 via umtx2 has been dropped in this release. That path was not receiving updates and was blocking development and architectural changes.
* **Future Lower Firmware Support**: Support for lower firmwares may be added back in the future if it is added to [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader). Contributions to bring lower firmware support to the new unified base are welcome!

### Exploit & Stability Improvements
* **Relapse Stability**: Stability and reliability improvements for the Relapse chain.

---
For changelogs of previous releases, see [GitHub Releases](https://github.com/itsPLK/ps5-webkit-autoloader/releases).

