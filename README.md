<p align="center">
 <img src="./assets/icon.svg" width="128" />
</p>
<h1 align="center">PS5 WebKit Autoloader</h1>
&nbsp;
<p align="center">Automatically loads the WebKit exploit and <b>kstuff-ng</b>.<br>Supports firmwares <b>3.00&ndash;13.60</b>.</p>

<p align="center">
    <b>Other Autoloaders:</b><br>
    <a href="https://github.com/itsPLK/ps5-y2jb-autoloader">Y2JB</a> |
    <a href="https://github.com/itsPLK/ps5-bdjb-autoloader">BD-JB</a> |
    <a href="https://github.com/itsPLK/ps5-lua-autoloader">Lua</a>
</p>

## Why WebKit Autoloader?

WebKit exploits are usually loaded by pointing your PS5's DNS at some server hosted by someone on the internet. That means you're putting your trust in whoever runs that server — and if it goes down, changes, or disappears, your setup breaks.

This autoloader does it differently:

- **Self-contained cache, no third-party DNS.** After a one-time install, all files are cached straight on your PS5. There is no external server to go down or change behind your back.
- **One-time setup, then a homescreen shortcut.** Once it's installed, you don't need a PC or internet access — just launch **kstuff-ng** from the homescreen (note: Wobkot Relapse requires an active network interface/link, such as Wi-Fi or Ethernet, even without internet access; the Poops offline fallback was intentionally omitted for code simplicity).
- **kstuff-ng starts automatically.** The exploit embeds a one-shot launcher; no ELF is sent over a payload socket. After the chain runs, kstuff-ng is already running in its own process, the silent blank browser window closes automatically back to the PS5 homescreen, and the `kstuff-ng` shortcut hides itself strictly in `SceShellUI` RAM (reappearing automatically after a reboot without modifying `app.db`).
- **Coexists with the upstream autoloader.** The default `kstuff-ng` profile uses its own PS5 Title ID (`WKKS00001`) and loopback AppCache port (`18182`), so installing it does not overwrite the upstream `WebKit Autoloader` (`WKAL00001` / `18181`). You can also define additional build profiles under `profiles/` to generate independent homescreen shortcuts for other payloads.

> Wobkot supports firmwares **3.00–13.60**, while **kstuff-ng** itself only runs on firmwares supported by the bundled kstuff-ng release.

## How this fork differs

This is a fork of [itsPLK/ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader). It tracks upstream for dependency and exploit updates, but trades the general-purpose payload loader for a smaller, single-purpose build:

| | Upstream | This fork |
|---|---|---|
| **After the exploit** | Starts an `elfldr` daemon on port 9021 and sends your payloads through Payload Manager or `autoload.txt` | Launches the profile's embedded payload from a one-shot launcher (default: **kstuff-ng**); no daemon, no open port, no payload config |
| **Homescreen identity** | `WebKit Autoloader` (`WKAL00001`, AppCache port `18181`) | Own identity per profile (default: `kstuff-ng`, `WKKS00001`, port `18182`) — coexists with upstream without overwriting it |
| **Payload choice** | Any ELF/BIN from USB, `/data/ps5_autoloader`, or Payload Manager | One embedded payload per shortcut profile under `profiles/` (default: kstuff-ng `v1.05`, SHA-256 verified at build time) |
| **First install** | Already jailbroken, or PC host (`webkit-autoloader-host.py`/`.exe` + DNS) | Already jailbroken only; the PC host path was removed |
| **Release assets** | Installer ELF + PC host | Installer ELF only (`webkit-autoloader-<profile>_v*.elf`) |

The installer is also hardened:

- The HTTP server binds to `127.0.0.1` only and uses an origin allow-list instead of `*` CORS.
- `/install`, `/exit`, and `/clear-webkit-data` require `POST` plus the `X-WKALI-Request: 1` header.
- Clearing WebKit data never follows symlinks, rejects over-long paths, and bounds directory traversal.
- The `/logs` stream and the `/version` endpoint (which exposed the foreground user ID) were removed.

If you need Payload Manager, `autoload.txt`, or a first install without an existing jailbreak, use the upstream project instead.


## Setup Instructions

You need an existing jailbreak to send the installer ELF.

1. Download `webkit-autoloader-kstuff-ng_vX.Y.Z-<sha>.elf` from the [Releases](https://github.com/victorgmbraga/ps5-webkit-autoloader/releases) page.
2. Send it to your PS5 with your existing payload loader (for example `elfldr`).
3. The installer opens the browser to cache the homescreen page, creates the **kstuff-ng** app (`WKKS00001`), and exits.
4. **Reboot once**, then launch **kstuff-ng** from the homescreen.

## How to Use

After the one-time install, just launch **kstuff-ng** from the homescreen. It runs the WebKit exploit and starts **kstuff-ng** automatically; there is no payload configuration and no runtime payload socket.

## Additional Info

<Details>
<Summary><i>How to update the autoloader?</i></Summary>

The autoloader content is cached on the console, so updating is exactly the same as the initial install. Simply follow the **[Setup Instructions](#setup-instructions)** using the new release files.

The latest installer payload will re-create the homescreen app and refresh the cached page for you.
</Details>

<Details>
<Summary><i>Which kstuff-ng version is bundled?</i></Summary>

The build pins the kstuff-ng v1.05 release asset and verifies its SHA-256 before embedding it into the one-shot launcher. Updating kstuff-ng requires rebuilding the launcher and installer from the source tree.
</Details>

---

## For developers

If you want to create or test your own WebKit payloads, check out [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader), which this project is based on. It lets you send and run JavaScript payloads directly over the network on port 9027.

Build the default `kstuff-ng` installer with `./build_release.sh` (Docker required). The modular
page uses remote-loader's vendored Wobkot userland with Relapse directly from
`frontend/autoloader/app.js` (omitting remote-loader's socket/queue layer). It hands off to the embedded
`<profile>-launcher.elf`; `kexp` loads that launcher, which spawns the bundled payload in a
fresh process without opening port 9021 and returns the PS5 to the homescreen to close the browser cleanly.
`make page` compiles the launcher and therefore needs the PS5 SDK; `make all`
runs it inside Docker. Run `make test` for the offline checks and `make dev` for
a local preview. See [ARCHITECTURE.md](ARCHITECTURE.md).

### Included profiles

| Profile (`PROFILE=`) | App name | Title ID | AppCache port | Payload |
|---|---|---|---|---|
| `kstuff-ng` *(default)* | `kstuff-ng` | `WKKS00001` | `18182` | [EchoStretch/kstuff-ng](https://github.com/EchoStretch/kstuff-ng) `v1.05` |
| `pswloader` | `PSWloader` | `WKPW00001` | `18183` | [mr-Native/PSWloader](https://github.com/mr-Native/PSWloader) `v1.4-PRE2.2` |
| `ps5-linux` | `PS5 Linux` | `WKLN00001` | `18184` | [VivaLaVent/ps5-bazzite-deck](https://github.com/VivaLaVent/ps5-bazzite-deck) `v3.5.14` (`ps5-linux-loader` `14276a7` + patches) |
| `elfldr` | `ELF Loader` | `WKEL00001` | `18185` | [ps5-payload-dev/elfldr](https://github.com/ps5-payload-dev/elfldr) `v0.28` (`0.0.0.0:9021`) |

### Creating additional payload shortcuts (profiles)

Each file in `profiles/<name>.json` defines an independent PS5 homescreen shortcut with its own **Title ID**, **loopback port** (required so each shortcut has an isolated HTML5 AppCache), **display name**, **icon** (SVG or 512×512 PNG), and **embedded ELF payload** (either a pinned GitHub release or a local file inside the repo):

```json
{
  "id": "ftpsrv",
  "app_name": "FTP Server",
  "title_id": "WKFT00001",
  "port": 18186,
  "thread_name": "wkft.elf",
  "icon": "assets/icon.svg",
  "payload": {
    "name": "ftpsrv",
    "process_name": "ftpsrv.elf",
    "repo": "ps5-payload-dev/ftpsrv",
    "tag": "v0.14.3",
    "asset": "ftpsrv-ps5.elf",
    "sha256": "<64-char sha256>",
    "deduplicate": true
  }
}
```

For a local ELF inside the repository, replace `repo`/`tag`/`asset` with `"path": "local/my-payload.elf"` (with optional `"sha256"`). Avoid colliding with upstream `WKAL00001`/`18181`, remote-loader `WKRL00001`/`18180`, `kstuff-ng` `WKKS00001`/`18182`, `pswloader` `WKPW00001`/`18183`, `ps5-linux` `WKLN00001`/`18184`, or `elfldr` `WKEL00001`/`18185`.

Then build the installer for that profile (supports both Docker and rootless Podman):

```sh
PROFILE=ftpsrv ./build_release.sh
```

Check whether newer upstream releases exist for pinned profiles with:

```sh
python3 tools/check_updates.py
```

> Notes:
> - Do **not** run `PS5 Linux` or `PSWloader` in the same boot after `kstuff-ng` — always launch OS loaders from a clean reboot. (`ELF Loader` and `kstuff-ng` can coexist in the same boot; launching `ELF Loader` first is recommended.)
> - Each shortcut's launcher closes the WebKit browser before spawning its payload and applies a signature-based `SceShellCore` RAM guard (`launcher/shellcore_guard.c`) against malformed `SERVICE_ID_ADDCONT_ADD_*` metadata. Profiles with `"hide_after_launch": true` (enabled for `kstuff-ng`) also apply a RAM-only `SceShellUI` shortcut filter (`launcher/shellui_hide.c`) after confirming the payload stayed up, so the shortcut disappears until the next reboot without touching `app.db` (set `HIDE_AFTER_LAUNCH=0` when building if you prefer to keep the icon visible).
> - Profiles may also opt into Games-tab placement and fixed first-slot ordering via `"display_location": 138` and `"sort_priority": 50` (enabled for `kstuff-ng`, so the shortcut starts selected on boot in the Games tab and reappears there after reboot; override with `DISPLAY_LOCATION=0 SORT_PRIORITY=0` to keep the default Media tab placement).
> - If an installer triggers its automatic one-shot cache self-heal on a corrupted download, it clears the current user's browser AppCache across all WebKit shortcuts.

## Credits

* **[itsPLK](https://github.com/itsPLK)** — original [ps5-webkit-autoloader](https://github.com/itsPLK/ps5-webkit-autoloader) and [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader)
* **[ufm42](https://github.com/ufm42)** — [Wobkot](https://github.com/ufm42/wobkot), the active userland, ROP, and Relapse base
* **[EchoStretch](https://github.com/EchoStretch)** — [kstuff-ng](https://github.com/EchoStretch/kstuff-ng), the embedded runtime payload
* **[soniciso1](https://github.com/soniciso1)**, **[ntfargo](https://github.com/ntfargo)** & contributors — [Relapse](https://github.com/soniciso1/relapse)
* **[john-tornblom](https://github.com/john-tornblom)** — [ps5-payload-sdk](https://github.com/ps5-payload-dev/sdk/) and [elfldr](https://github.com/ps5-payload-dev/elfldr)
* See [ps5-webkit-remote-loader](https://github.com/itsPLK/ps5-webkit-remote-loader) for runtime and toolchain credits.
* Everyone else contributing to the PS5 homebrew scene.


## Disclaimer

This tool is provided as-is for research and development purposes only. Use at your own risk. The developers are not responsible for any damage, data loss, or consequences resulting from the use of this software.

## License

This project is licensed under the GPL-3.0 License — see [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled payload licenses and required notices (including the `PolyForm-Noncommercial-1.0.0` notice for `PSWloader`).

## Donate
- [donate to PLK](DONATE.md)
