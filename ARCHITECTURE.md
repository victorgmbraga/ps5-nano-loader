# PS5 Nano Loader architecture

This repository installs an offline homescreen app and bundles a modular HTML
page built by `third_party/ps5-webkit-remote-loader`. Remote-loader owns WebKit,
the Wobkot firmware implementation, native-call ROP, Relapse, and the payload runtime.
It also owns the shared native installer helpers and SDK Docker recipe. This
repository provides `include/installer_config.h` for its app name, title ID,
assets and log prefix. Remote-loader has no dependency on this repository.
The installer provides a cache progress bar and automatically caches the
autoloader page without requiring user intervention. The exploit runs directly in the
modular page, without an iframe or generated-code patches.

## Runtime

`tools/build_modular_page.py` stages only the minimal modular frontend
directory (`index.html`, `style.css`, `app.js`, `src/wobkot_bootstrap.js`,
`src/wobkot_adapter.js`, `src/utils/int64.js`, `vendor/wobkot/`, and `shared/`),
omitting remote-loader's `site.js`, `loader.js`, `standalone.js`, `net.js`, and
`payloads/` layers. The homescreen build embeds `<profile>-launcher.elf` and
`kexp*.bin` in `shared/` (default: `kstuff-ng-launcher.elf`).
The entry page (`index.html`) is lightweight (~0.9 KB), while all scripts, Wobkot
firmware data, and binaries are pre-cached individually via HTML5 AppCache
(`cache.appcache`) and requested via standard relative URLs. This keeps the
JavaScript heap virtually empty when Wobkot starts, avoiding Out-Of-Memory (OOM)
crashes on the PS5.

The homescreen page runs `frontend/autoloader/app.js` directly:

1. `app.js` silences `window.writeLog` and `window.alert`. For profiles with a
   configured `web_ui` (**File Manager** `:8888`, **Web Server** `:8080`,
   **Nano Manager** `:18199`), it first runs a fast loopback probe
   (`fetch(probeUrl, { mode: 'no-cors' })`, whitelisted via the profile's
   loopback origin in `cache.appcache` `NETWORK:`). If the daemon's HTTP server
   is already listening in the current boot, `app.js` redirects immediately via
   `location.replace(webUiUrl)` without initializing Wobkot or running Relapse.
2. Otherwise it initializes Wobkot userland via `window.wobkot.initialize()`.
3. `isJailbroken(chain)` probes if the process already has root privileges
   (`uid 0` via `syscall(24)`). If already jailbroken, it skips the kernel
   exploit and triggers `window.close()`.
4. Otherwise it calls `await window.wobkot.runRelapse()` directly.
   The exploit's kexp stage loads the ELF configured as `ELFLDR_ELF` and runs
   its entry in a fresh process.
5. `ELFLDR_ELF` is `shared/<profile>-launcher.elf`. Its `bootstrap.elf` runs
   briefly inside `SceRedisServer`, spawns a disposable `runner.elf` process
   (`wkal-runner.elf`), and restores `SceRedisServer` privileges immediately.
   `runner.elf` closes the WebKit browser first via `libSceShellUIUtil.sprx`
   (`pshomeui:navigateToHome?bootCondition=psButton`), applies the
   signature-based `SceShellCore` service-ID whitespace guard in RAM, waits
   briefly for WebKit/kernel memory pressure to settle, applies any configured
   `suppress_app_ids` blocker files (`src/app_suppress.c`) so unmodified
   upstream daemons (`FMGR88888` from `web-file-manager`, `FAKE00000` from
   `websrv`) cannot create a duplicate homescreen shortcut, and then executes
   the active profile's payload plan (`launcher/runner_plan.c`). Profiles may
   embed either a single `"payload"` or an ordered `"payloads"` combo list (such
   as `kstuff-ng` → `ShadowMountPlus` → `nanoDNS`). Each ELF is stored
   raw-DEFLATE compressed inside `runner.elf` (keeping AppCache, WebKit heap,
   and `SceRedisServer` mappings lean) and inflated one at a time via `puff()`
   (`inflate.c`) right before `elfldr_spawn()`, then freed immediately. Each
   step supports per-item deduplication, early-exit retry (default on
   `kstuff.elf` to handle transient `core_main.c:125` allocation failures),
   post-launch `delay_after_ms`, and `required` failure aborting so dependent
   payloads never run if a prerequisite fails. When `web_ui.auto_open` is
   enabled (**File Manager** and **Web Server**), `runner.elf` waits until the
   loopback TCP port starts accepting connections and opens the Web UI in a
   fresh PS5 browser session (`sceSystemServiceLaunchWebBrowser`). When
   `hide_after_launch` is enabled for the active profile (true for `kstuff-ng`
   and its combo variants), and only after every required payload is confirmed
   up, `runner.elf` installs a RAM-only `SceShellUI` SQL `BuildWhereClause`
   filter plus an in-RAM `AsyncStorageNativeImpl` guard
   (`launcher/shellui_hide.c`) that freezes `NPXS40002`'s
   `rnps-home-ui:query-cache:` fast-boot snapshot while hidden, then reloads
   `NPXS40002` (HomeUI) in place so the shortcut disappears until the next
   reboot without writing to `app.db`, `appinfo.db`, or overwriting the
   fast-boot experience cache. There is no listener and `app.js` triggers a
   `window.close()` fallback when done.

When `payload.deduplicate` is enabled (the default), the launcher skips spawning
when a process matching `payload.process_name` (e.g. `kstuff.elf`) already
exists, so opening the homescreen app again does not start a duplicate instance.

The installation and dispatch flow is fully automated:

1. The installer page loads. On all supported firmwares (3.00–13.60), caching
   starts immediately without user intervention or manual exploit pickers.
2. The server withholds `manifest="/cache.appcache"` only when the requesting
   firmware is unsupported, stopping AppCache before it begins. Supported
   firmwares are served with the attribute immediately.
3. The modular files are downloaded individually into AppCache.
4. Once the cache completes, the page checks the `__complete__` marker and calls
   `/install` to create the homescreen shortcut. Profiles with
   `display_location` or `sort_priority` (such as `kstuff-ng` with
   `displayLocation = 138` for the Games tab and `sortPriority = 50` for the
   first game slot) also synchronize only that shortcut's Title ID rows in
   `app.db` and `appinfo.db` (`src/home_placement.c`) using a pinned Public
   Domain SQLite amalgamation downloaded on demand (`tools/download_sqlite.sh`).
5. On subsequent launches from the homescreen, the pointer page (`/app/index.html`)
   checks cache completeness and navigates directly to `/app/<version>/index.html`.

The server's only selection logic is deciding per request whether to include the
`manifest="/cache.appcache"` attribute on `/index.html`. It stores no selection state
in memory or C variables.

The Wobkot adapter rejects unsupported firmware before running WebKit. The active
WebKit/Relapse range is 3.00–13.60. The former Poops and Lua layers are not
packaged (intentionally omitted for code simplicity; Relapse requires an active
network interface even when all assets are served from AppCache).

## Build

The build stages the upstream remote-loader sources without modifying the
submodule:

- `make page`: verify/download the active profile's payload, build its embedded
  one-shot launcher (`tools/build_launcher.sh`), then stage only remote-loader's
  Wobkot glue/runtime, `kexp`, the silent `app.js` runner, and the launcher into
  `build/autoloader/`.
- `make all`: stage the installer page, stable pointer and generated HTML; generate
  a compressed C registry and AppCache manifest; compile `installer.elf` with the
  PS5 SDK. Both installers compile remote-loader's `installer/common` sources;
  product-specific main loops and HTTP routing stay in their own repositories.
  The native build replaces the shared WebKit cleaner with
  `src/webkit_cleaner.c`, which closes `SceNKWebProcess` first (via `src/main.c`)
  and surgically deletes only the active installer's loopback origin
  (`http_127.0.0.1_<port>` / `http_localhost_<port>`) from
  `appcache/ApplicationCache.db` using SQLite (with `lstat()` symlink refusal,
  bounded paths, and corrupt-DB-only fallback) so other WebKit shortcuts and
  cookies are never wiped. `Dockerfile.sdk` builds the SDK image with
  `libmicrohttpd`, `mbedTLS`, `libcurl`, and the Mozilla CA bundle.
- `make manager`: embed `frontend/manager/index.html` (with inlined `assets/*.svg`
  icons) and the Mozilla CA bundle via `tools/gen_manager_assets.py`, then compile
  `manager.elf` (`nano-loader-manager_v*.elf`) linking static `libcurl`, `mbedTLS`,
  `libmicrohttpd`, and `ps5-elfldr`.
- `make dev`: serve the generated page on localhost:8123.
- `make clean`: remove generated pages, registry and unversioned artifacts; retain
  verified downloads in `build/deps/` for offline rebuilds.

`frontend/autoloader/style.css` and `app.js` keep the homescreen browser
window silent and blank (no on-screen console, HUD, progress bar, or footer),
invoke Wobkot directly without remote-loader's socket/queue modules, and trigger
a `window.close()` fallback when done. No external web resources are required
after the AppCache installation completes.

Build profiles live in `profiles/<id>.json` and are resolved by
`tools/profile_config.py` (selected via `PROFILE`, default `kstuff-ng`). Each
profile sets its own `title_id`, loopback `port` (isolating its HTML5 AppCache
from other shortcuts and from the upstream `WKAL00001`/`18181` app), `app_name`,
`thread_name`, icon, and payload source. `tools/profile_config.py --sync-header`
generates `include/wkali_profile.h` for the native installer and launcher, and
`tools/gen_version.py` populates `assets/param.json`.

`tools/download_deps.sh` fetches the active profile's GitHub release asset
(default: pinned EchoStretch/kstuff-ng v1.05) and verifies it against the
pinned SHA-256 digest (caching a sidecar under `build/deps/<id>/` for offline
rebuilds), or verifies a local ELF when `payload.path` is configured. kexp is
the binary bundled by remote-loader. Initialize submodules recursively because
remote-loader pins Wobkot as its own submodule:

```sh
git submodule update --init --recursive
```

The stable and pre-release workflows share one build and publish workflow.
Pushes to `main` automatically build and publish a commit-tagged latest release
(`v<base>-<sha>`) containing an installer ELF for every checked-in profile
under `profiles/`; manual dispatches can target `all` or a single profile.
`BUILD_VERSION` is passed through Docker to the staging directory, HTML and
cache marker, and is used in each installer ELF filename
(`<elf_prefix>_v<BUILD_VERSION>.elf`).

The AppCache tree contains `<profile>-launcher.elf` with the profile's payload embedded.

## Offline installation

The installer serves on `127.0.0.1:<port>` only (default `18182` for the
`kstuff-ng` profile; distinct from upstream's `18181`). Action routes (`/install`,
`/exit`, and `/clear-webkit-data`) require a `POST` with
`X-WKALI-Request: 1`; CORS is limited to the loopback installer origin. On all supported firmwares (3.00–13.60), caching
begins immediately in a blank browser window without manual selection prompts or
on-screen UI. Once caching completes (`cached`, `noupdate`, or `updateready`),
the page validates the version marker, calls `/install` to create the
homescreen shortcut, and closes the browser automatically (`window.close()` plus
the native `wkal_close_browser()` call in `src/main.c`). On a mid-download
cache error or incomplete marker during the first attempt, the installer
silently triggers a single `/clear-webkit-data` self-heal and re-launches with
`?retry=1`; persistent failures call `/exit`, close the browser, and post a
native PS5 failure notification.

The cache layout is:

```text
/index.html                  installer/cache entry (silent)
/cache.appcache              generated manifest
/app/index.html              stable homescreen pointer (silent)
/app/<version>/index.html    homescreen page (orchestrator + launcher, silent)
/app/<version>/__complete__  version marker, last in CACHE
```

The pointer checks the marker before navigating, then navigates to `/app/<version>/index.html`.
Partial cache downloads cannot start the app. The HTTP server serves the modular
files verbatim. It withholds the installer's manifest attribute only when the requesting
firmware is unsupported, stopping AppCache before it begins.

`SIMULATE=1|2` and `tools/build_cache_corruption_test_elfs.sh` are available for
hardware testing of failed-cache repair.

## PS5 Nano Loader Manager

`manager/` implements an on-console online installer, batch updater, and
uninstaller (`nano-loader-manager_v*.elf`):

1. **Loopback UI (`127.0.0.1:18199`):** `manager/http_server.c` serves the
   self-contained `frontend/manager/index.html` UI (with local SVG icons
   embedded as data URIs) and exposes `GET /api/status` plus hardened
   `POST` + `X-WKALI-Request: 1` + origin-checked action endpoints
   (`/api/refresh`, `/api/install`, `/api/update-all`, `/api/uninstall`,
   `/api/exit`).
2. **Release Manifest & Verified HTTPS:** Each full release publishes
   `manifest.json` (generated by `tools/gen_release_manifest.py`) alongside the
   individual profile ELFs. `manager/net_client.c` fetches
   `https://github.com/victorgmbraga/ps5-nano-loader/releases/latest/download/manifest.json`
   using statically linked `libcurl` + `mbedTLS` with the embedded Mozilla CA
   bundle (`CURLOPT_CAINFO_BLOB`, strict TLS verification, HTTPS-only protocols
   and redirects) and a PS5 UDP DNS `getaddrinfo` fallback (`manager/dns_fallback*.c`).
3. **Installed App Detection (`nano_meta.txt`):** Both individual installers
   (`src/http_server.c`) and the Manager write
   `/user/app/<title_id>/sce_sys/nano_meta.txt` recording `profile`, `version`,
   `title_id`, and `app_name`. `manager/installed_scan.c` inspects `/user/app/`
   and falls back to legacy `param.json` (`titleName`) so pre-existing installs
   are detected, updated in place, and keep their selected `WKKS00001` variant.
4. **Sequential Batch Execution:** For `/api/install` and `/api/update-all`,
   the worker thread closes the PS5 browser once, downloads each release ELF to
   `/data/ps5_nano_loader_tmp/` (enforcing the HTTPS URL prefix allow-list and
   32 MiB cap), verifies its SHA-256 digest (`manager/sha256.c`), spawns the
   installer ELF via `elfldr_spawn()` (`manager/ps5_exec.c`) waiting for exit,
   writes `nano_meta.txt`, removes the temporary ELF, and reopens the Manager UI
   with a per-app summary.
5. **Safe Uninstallation:** `/api/uninstall` validates `title_id` strictly
   against known Nano Loader Title IDs (rejecting retail/system/upstream IDs),
   calls `sceAppInstUtilAppUnInstall()`, and removes residual files under
   `/user/app/<title_id>` without following symlinks.
6. **Homescreen Shortcut (`profiles/nano-manager.json`):** The `nano-manager`
   profile (`WKMG00001`, AppCache port `18191`, thread `wkmn.elf`) automatically
   builds `manager.elf` and embeds it raw-DEFLATE compressed into a standalone
   Media-tab shortcut (`nano-loader-nano-manager_v*.elf`), allowing users to
   open the Manager directly from a cold boot without a PC and even self-update
   `WKMG00001` cleanly since its AppCache port (`18191`) and installer thread
   (`wkmn.elf`) do not conflict with the running Manager (`18199` / `wkmg.elf`).

## Verification

`make test-native` runs remote-loader's common native helper tests on Linux (or
inside the SDK container). PS5 services are stubbed and all `/user` filesystem
operations are redirected into a temporary tree. The tests cover installation
and updates with two app configurations, embedded resources, service errors,
notifications, browser launch, foreground-user cleanup, long-log truncation and
raw DEFLATE. Native ELF compilation still uses the PS5 SDK.

`make test` runs all offline suites. `tools/test_profiles.py` validates every
profile in `profiles/*.json` (checking schema, pinned SHA-256, and zero
collisions with upstream `WKAL00001`/`18181` or between profiles) and exercises
custom profile header, `param.json`, local payload, page, and registry
generation. `tools/test_modular_build.py` verifies a clean Wobkot/Relapse
staging tree with no Poops or Lua runtime and no on-screen logs/HUD.
`tools/test_http_policy.py` checks the loopback server's origin allow-list
(including per-profile port isolation) and POST-only action gate,
`tools/test_webkit_cleaner.py` checks surgical per-origin SQLite cleanup of
`ApplicationCache.db` (preserving sibling origins, cookies, and resource-load
statistics), symlink/path-traversal refusal, and corrupt-DB-only fallback,
`tools/test_browser_close.py` verifies the
`SceNKWebProcess` detection, `wkal_wait_browser_closed()` polling, and `libSceShellUIUtil` home-navigation close flow,
`tools/test_app_suppress.py` verifies duplicate-shortcut marker creation,
existing-directory uninstallation, symlink refusal, and marker-only cleanup on
uninstall, `tools/test_shellcore_guard.py` checks the `SceShellCore` signature matcher,
`tools/test_shellui_hide.py` validates the RAM-only `SceShellUI` hider's Title ID
gate, SQL `WHERE` rewriter, XOM-safe jumps, prologue validator, `evf_wait` stub
matcher, and ECMA-335 CLI parser, `tools/test_home_placement.py` validates
homescreen placement (`displayLocation` / `sortPriority`) helpers and SQLite
`app.db`/`appinfo.db` synchronization fixtures, `tools/test_manifest.py`
verifies `manifest.json` and Manager asset generation plus UI JS syntax, and
`tools/test_manager.py` compiles and runs host unit tests (`tools/test_manager.c`)
for the Manager's SHA-256, manifest security validation, request parsing,
installed-app scanning, variant-preserving update planner, and DNS fallback.
`tools/test_installer.js` checks the silent installer page, cache events, marker
gate, automatic caching across supported firmwares, rejection outside the
supported range, error handling, browser auto-close, and pointer redirection.
`tools/test_selection_flow.js` checks the homescreen flow with mocked APIs
and checks that the server gates the manifest per request. `SIMULATE=1|2` builds and
`tools/build_cache_corruption_test_elfs.sh` cover failed-cache repair.

None of this can establish exploit reliability; that needs a PS5 hardware run.
