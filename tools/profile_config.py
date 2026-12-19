#!/usr/bin/env python3
"""Load, validate, and export build profiles for independent PS5 shortcuts.

Each profile in profiles/<id>.json defines a self-contained homescreen app:
unique PS5 Title ID, unique loopback port (so its HTML5 AppCache does not
overwrite other shortcuts), display name, icon, and embedded ELF payload.

Usage:
    profile_config.py --sync-header          # write include/wkali_profile.h if changed
    profile_config.py --write-mk <path>      # write Make variable assignments if changed
    profile_config.py --get <field>          # print one resolved field
    profile_config.py --shell                # emit POSIX shell assignments
    profile_config.py --json                 # print full resolved profile JSON
    profile_config.py --validate-all         # validate all profiles/*.json
    profile_config.py --list                 # list available profile IDs
"""

import argparse
import glob
import json
import os
import re
import shlex
import struct
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROFILES_DIR = os.path.join(REPO, "profiles")
PROFILE_HEADER = os.path.join(REPO, "include", "wkali_profile.h")
DEFAULT_PROFILE = "kstuff-ng"

# Reserved upstream identities that checked-in fork profiles must never collide with:
# - itsPLK/ps5-webkit-autoloader: WKAL00001 on 127.0.0.1:18181
# - itsPLK/ps5-webkit-remote-loader: WKRL00001 on 127.0.0.1:18180
RESERVED_UPSTREAM_TITLE_IDS = {
    "WKAL00001": "upstream ps5-webkit-autoloader",
    "WKRL00001": "ps5-webkit-remote-loader",
}
RESERVED_UPSTREAM_PORTS = {
    18181: "upstream ps5-webkit-autoloader",
    18180: "ps5-webkit-remote-loader",
}

RE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
RE_TITLE_ID = re.compile(r"^[A-Z0-9]{9}$")
RE_THREAD_NAME = re.compile(r"^[A-Za-z0-9._-]{1,15}$")
RE_ELF_PREFIX = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
RE_PROCESS_NAME = re.compile(r"^[A-Za-z0-9._-]{1,31}$")
RE_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
RE_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")
RE_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


class ProfileError(ValueError):
    """Raised when a profile definition or override is invalid."""


def _parse_bool(value, field_name):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("1", "true", "yes", "on"):
            return True
        if low in ("0", "false", "no", "off"):
            return False
    raise ProfileError(f"Invalid boolean for {field_name}: {value!r}")


def _parse_optional_int(raw_val, env_val, field_name, min_val, max_val):
    if env_val is not None:
        s = env_val.strip()
        if s == "" or s == "0" or s.lower() in ("none", "default"):
            return None
        val = s
    else:
        val = raw_val
        if val is None or val == "":
            return None
    if isinstance(val, bool):
        raise ProfileError(f"Invalid integer for {field_name}: {val!r}")
    try:
        parsed = int(val)
    except (TypeError, ValueError) as exc:
        raise ProfileError(f"Invalid integer for {field_name}: {val!r}") from exc
    if not (min_val <= parsed <= max_val):
        raise ProfileError(
            f"{field_name} out of range ({parsed}; expected {min_val}..{max_val})"
        )
    return parsed


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PNG_COLOR_TYPES_ALLOWED = {2: "RGB", 6: "RGBA"}


def validate_png_icon(icon_path):
    """Verify a PNG icon meets PS5 homescreen icon0.png requirements:
    512x512, 8-bit/channel RGB or RGBA, non-interlaced.
    """
    try:
        with open(icon_path, "rb") as f:
            header = f.read(29)
    except OSError as exc:
        raise ProfileError(f"Unable to read PNG icon {icon_path}: {exc}") from exc

    if len(header) < 29 or header[:8] != PNG_MAGIC:
        raise ProfileError(f"Icon {icon_path} is not a valid PNG file")

    ihdr_len, chunk_type = struct.unpack(">I4s", header[8:16])
    if chunk_type != b"IHDR" or ihdr_len != 13:
        raise ProfileError(f"Icon {icon_path} has an invalid PNG IHDR chunk")

    width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(
        ">IIBBBBB", header[16:29]
    )
    if (width, height) != (512, 512):
        raise ProfileError(
            f"PNG icon {icon_path} must be 512x512 (got {width}x{height})"
        )
    if bit_depth != 8 or color_type not in PNG_COLOR_TYPES_ALLOWED:
        raise ProfileError(
            f"PNG icon {icon_path} must be 8-bit RGB or RGBA "
            f"(got bit_depth={bit_depth}, color_type={color_type})"
        )
    if interlace != 0:
        raise ProfileError(
            f"PNG icon {icon_path} must be non-interlaced (got interlace={interlace})"
        )


def _check_display_text(value, field_name, max_len=48):
    if not isinstance(value, str):
        raise ProfileError(f"{field_name} must be a string")
    value = value.strip()
    if not value or len(value) > max_len:
        raise ProfileError(f"{field_name} must be 1..{max_len} characters")
    if RE_CONTROL.search(value):
        raise ProfileError(f"{field_name} must not contain control characters")
    return value


def resolve_profile_path(profile_spec=None, env=None):
    """Resolve a profile name or JSON path to an existing file path."""
    env = os.environ if env is None else env
    spec = (profile_spec if profile_spec is not None else env.get("PROFILE", "")).strip()
    if not spec:
        spec = DEFAULT_PROFILE

    candidates = []
    if spec.endswith(".json") or os.sep in spec or "/" in spec:
        if os.path.isabs(spec):
            candidates.append(spec)
        else:
            candidates.append(os.path.join(REPO, spec))
            candidates.append(os.path.abspath(spec))
    else:
        candidates.append(os.path.join(PROFILES_DIR, f"{spec}.json"))

    for path in candidates:
        if os.path.isfile(path):
            return os.path.abspath(path)

    available = sorted(
        os.path.splitext(os.path.basename(p))[0]
        for p in glob.glob(os.path.join(PROFILES_DIR, "*.json"))
    )
    hint = f" Available profiles: {', '.join(available)}." if available else ""
    raise ProfileError(f"Profile not found: {spec!r}.{hint}")


def _resolve_repo_path(path, base_dir):
    if os.path.isabs(path):
        return path
    repo_candidate = os.path.join(REPO, path)
    if os.path.exists(repo_candidate):
        return os.path.abspath(repo_candidate)
    return os.path.abspath(os.path.join(base_dir, path))


def load_profile(profile_spec=None, env=None):
    """Load, apply env overrides, validate, and normalize a build profile."""
    env = os.environ if env is None else env
    source_path = resolve_profile_path(profile_spec, env=env)
    base_dir = os.path.dirname(source_path)

    try:
        with open(source_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ProfileError(f"Failed to read profile {source_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ProfileError(f"Profile {source_path} must be a JSON object")

    raw_payload = raw.get("payload")
    if not isinstance(raw_payload, dict):
        raise ProfileError(f"Profile {source_path} must contain a 'payload' object")

    profile_id = str(raw.get("id") or os.path.splitext(os.path.basename(source_path))[0]).strip()
    if not RE_ID.match(profile_id):
        raise ProfileError(
            f"Invalid profile id {profile_id!r}; expected lowercase slug matching {RE_ID.pattern}"
        )

    app_name = _check_display_text(env.get("APP_NAME") or raw.get("app_name", ""), "app_name")

    title_id = str(env.get("TITLE_ID") or raw.get("title_id", "")).strip()
    if not RE_TITLE_ID.match(title_id):
        raise ProfileError(f"Invalid title_id {title_id!r}; expected 9 uppercase alphanumeric chars (e.g. WKKS00001)")

    port_raw = env.get("WKALI_PORT") if env.get("WKALI_PORT") not in (None, "") else raw.get("port")
    try:
        if isinstance(port_raw, bool):
            raise ValueError("bool is not a valid port")
        port = int(port_raw)
    except (TypeError, ValueError) as exc:
        raise ProfileError(f"Invalid port {port_raw!r}") from exc
    if not (1024 <= port <= 65535):
        raise ProfileError(f"Port {port} out of range (expected 1024..65535)")

    thread_name = str(env.get("THREAD_NAME") or raw.get("thread_name", "")).strip()
    if not RE_THREAD_NAME.match(thread_name):
        raise ProfileError(
            f"Invalid thread_name {thread_name!r}; expected 1..15 chars matching {RE_THREAD_NAME.pattern}"
        )

    elf_prefix = str(
        env.get("ELF_PREFIX") or raw.get("elf_prefix") or f"webkit-autoloader-{profile_id}"
    ).strip()
    if not RE_ELF_PREFIX.match(elf_prefix):
        raise ProfileError(f"Invalid elf_prefix {elf_prefix!r}")

    icon_rel = str(env.get("ICON_PATH") or raw.get("icon") or "assets/icon.svg").strip()
    icon_path = _resolve_repo_path(icon_rel, base_dir)
    if not os.path.isfile(icon_path):
        raise ProfileError(f"Icon file not found: {icon_rel!r} (resolved to {icon_path})")
    if icon_path.lower().endswith(".png"):
        validate_png_icon(icon_path)

    display_location = _parse_optional_int(
        raw.get("display_location"),
        env.get("DISPLAY_LOCATION"),
        "display_location",
        1,
        65535,
    )
    sort_priority = _parse_optional_int(
        raw.get("sort_priority"),
        env.get("SORT_PRIORITY"),
        "sort_priority",
        1,
        999,
    )

    hide_raw = (
        env.get("HIDE_AFTER_LAUNCH")
        if env.get("HIDE_AFTER_LAUNCH") not in (None, "")
        else raw.get("hide_after_launch", False)
    )
    hide_after_launch = _parse_bool(hide_raw, "hide_after_launch")

    payload_name = _check_display_text(
        env.get("PAYLOAD_NAME") or raw_payload.get("name") or app_name, "payload.name"
    )
    process_name = str(
        env.get("PAYLOAD_PROCESS_NAME") or raw_payload.get("process_name", "")
    ).strip()
    if not RE_PROCESS_NAME.match(process_name):
        raise ProfileError(
            f"Invalid payload.process_name {process_name!r}; expected 1..31 chars matching {RE_PROCESS_NAME.pattern}"
        )

    dedup_raw = (
        env.get("PAYLOAD_DEDUP")
        if env.get("PAYLOAD_DEDUP") not in (None, "")
        else raw_payload.get("deduplicate", True)
    )
    deduplicate = _parse_bool(dedup_raw, "payload.deduplicate")

    # Payload source: local path (PAYLOAD_BIN or payload.path) OR GitHub release (repo + tag).
    local_override = (env.get("PAYLOAD_BIN") or "").strip()
    local_profile_path = str(raw_payload.get("path") or "").strip()
    payload_path = local_override or local_profile_path

    default_repo = str(raw_payload.get("repo") or "").strip()
    default_tag = str(raw_payload.get("tag") or "").strip()
    default_asset = str(raw_payload.get("asset") or process_name).strip()
    default_sha256 = str(raw_payload.get("sha256") or "").strip().lower()

    payload_repo = str(env.get("PAYLOAD_REPO") or default_repo).strip()
    if env.get("PAYLOAD_TAG"):
        payload_tag = env["PAYLOAD_TAG"].strip()
    elif profile_id == "kstuff-ng" and env.get("KSTUFF_TAG"):
        payload_tag = env["KSTUFF_TAG"].strip()
    else:
        payload_tag = default_tag

    payload_asset = str(env.get("PAYLOAD_ASSET") or default_asset).strip()

    # SHA-256 override precedence mirrors download_deps.sh: if tag/repo/local override
    # changed without an explicit SHA-256 override, drop the profile's old pin.
    explicit_sha = None
    if "PAYLOAD_SHA256" in env:
        explicit_sha = env["PAYLOAD_SHA256"].strip().lower()
    elif profile_id == "kstuff-ng" and "KSTUFF_SHA256" in env:
        explicit_sha = env["KSTUFF_SHA256"].strip().lower()

    if explicit_sha is not None:
        payload_sha256 = explicit_sha
    elif local_override:
        payload_sha256 = ""
    elif not payload_path and (payload_repo != default_repo or payload_tag != default_tag or payload_asset != default_asset):
        payload_sha256 = ""
    else:
        payload_sha256 = default_sha256

    if payload_sha256 and not RE_SHA256.match(payload_sha256):
        raise ProfileError(f"Invalid payload sha256 {payload_sha256!r}; expected 64 hex characters")

    deps_dir = os.path.join(REPO, "build", "deps", profile_id)
    launcher_name = f"{profile_id}-launcher.elf"
    launcher_bin = os.path.join(deps_dir, launcher_name)
    launcher_work = os.path.join(REPO, "build", "launcher", profile_id)

    if payload_path:
        resolved_local = _resolve_repo_path(payload_path, base_dir)
        payload_source = "local"
        payload_dest = resolved_local
        payload_repo = ""
        payload_tag = ""
        payload_asset = os.path.basename(resolved_local)
    else:
        if not payload_repo or not payload_tag:
            raise ProfileError(
                f"Profile {profile_id!r} payload must define either 'path' or both 'repo' and 'tag'"
            )
        if not RE_REPO.match(payload_repo):
            raise ProfileError(f"Invalid payload.repo {payload_repo!r}; expected 'owner/repo'")
        if RE_CONTROL.search(payload_tag) or " " in payload_tag:
            raise ProfileError(f"Invalid payload.tag {payload_tag!r}")
        if not payload_asset or "/" in payload_asset or "\\" in payload_asset or payload_asset in (".", ".."):
            raise ProfileError(f"Invalid payload.asset {payload_asset!r}")
        payload_source = "github"
        payload_dest = os.path.join(deps_dir, payload_asset)

    return {
        "id": profile_id,
        "source_path": source_path,
        "app_name": app_name,
        "title_id": title_id,
        "port": port,
        "thread_name": thread_name,
        "elf_prefix": elf_prefix,
        "icon_path": icon_path,
        "display_location": display_location,
        "sort_priority": sort_priority,
        "hide_after_launch": hide_after_launch,
        "deps_dir": deps_dir,
        "launcher_name": launcher_name,
        "launcher_bin": launcher_bin,
        "launcher_work": launcher_work,
        "payload": {
            "name": payload_name,
            "process_name": process_name,
            "deduplicate": deduplicate,
            "source": payload_source,
            "repo": payload_repo,
            "tag": payload_tag,
            "asset": payload_asset,
            "sha256": payload_sha256,
            "dest": payload_dest,
        },
    }


def c_string(value):
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def header_text(profile):
    payload = profile["payload"]
    return (
        "#pragma once\n"
        "/* Auto-generated by tools/profile_config.py - do not edit. */\n"
        "\n"
        f'#define WKAL_PROFILE_ID {c_string(profile["id"])}\n'
        f'#define WKAL_APP_NAME {c_string(profile["app_name"])}\n'
        f'#define WKAL_TITLE_ID {c_string(profile["title_id"])}\n'
        f'#define WKALI_PORT {profile["port"]}\n'
        f'#define WKALI_THREAD_NAME {c_string(profile["thread_name"])}\n'
        f'#define WKAL_PAYLOAD_NAME {c_string(payload["name"])}\n'
        f'#define WKAL_PAYLOAD_PROCESS_NAME {c_string(payload["process_name"])}\n'
        f'#define WKAL_PAYLOAD_DEDUP {1 if payload["deduplicate"] else 0}\n'
        f'#define WKAL_DISPLAY_LOCATION {profile["display_location"] or 0}\n'
        f'#define WKAL_SORT_PRIORITY {profile["sort_priority"] or 0}\n'
        f'#define WKAL_HIDE_AFTER_LAUNCH {1 if profile["hide_after_launch"] else 0}\n'
    )


def write_if_changed(path, data):
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return True


def sync_profile_header(profile=None, dest=PROFILE_HEADER):
    if profile is None:
        profile = load_profile()
    return write_if_changed(dest, header_text(profile).encode("utf-8"))


def flat_fields(profile):
    payload = profile["payload"]
    return {
        "id": profile["id"],
        "source_path": profile["source_path"],
        "app_name": profile["app_name"],
        "title_id": profile["title_id"],
        "port": str(profile["port"]),
        "thread_name": profile["thread_name"],
        "elf_prefix": profile["elf_prefix"],
        "icon_path": profile["icon_path"],
        "display_location": str(profile["display_location"] or 0),
        "sort_priority": str(profile["sort_priority"] or 0),
        "home_placement": "1" if (profile["display_location"] or profile["sort_priority"]) else "0",
        "hide_after_launch": "1" if profile["hide_after_launch"] else "0",
        "deps_dir": profile["deps_dir"],
        "launcher_name": profile["launcher_name"],
        "launcher_bin": profile["launcher_bin"],
        "launcher_work": profile["launcher_work"],
        "payload_name": payload["name"],
        "payload_process_name": payload["process_name"],
        "payload_deduplicate": "1" if payload["deduplicate"] else "0",
        "payload_source": payload["source"],
        "payload_repo": payload["repo"],
        "payload_tag": payload["tag"],
        "payload_asset": payload["asset"],
        "payload_sha256": payload["sha256"],
        "payload_dest": payload["dest"],
    }


def make_vars_text(profile):
    fields = flat_fields(profile)
    def mk_escape(val):
        return val.replace("$", "$$")
    return (
        "# Auto-generated by tools/profile_config.py - do not edit.\n"
        f"PROFILE_ID := {mk_escape(fields['id'])}\n"
        f"PROFILE_FILE := {mk_escape(fields['source_path'])}\n"
        f"PROFILE_ICON := {mk_escape(fields['icon_path'])}\n"
        f"PAYLOAD_BIN := {mk_escape(fields['payload_dest'])}\n"
        f"PAYLOAD_LAUNCHER := {mk_escape(fields['launcher_bin'])}\n"
        f"PAYLOAD_LAUNCHER_NAME := {mk_escape(fields['launcher_name'])}\n"
        f"PROFILE_DISPLAY_LOCATION := {mk_escape(fields['display_location'])}\n"
        f"PROFILE_SORT_PRIORITY := {mk_escape(fields['sort_priority'])}\n"
        f"PROFILE_HOME_PLACEMENT := {mk_escape(fields['home_placement'])}\n"
    )


def sync_make_vars(profile, dest):
    return write_if_changed(dest, make_vars_text(profile).encode("utf-8"))


def validate_all_profiles(profiles_dir=PROFILES_DIR):
    paths = sorted(glob.glob(os.path.join(profiles_dir, "*.json")))
    if not paths:
        raise ProfileError(f"No profile JSON files found in {profiles_dir}")

    seen_ids = {}
    seen_title_ids = {}
    seen_ports = {}
    seen_threads = {}
    loaded = []

    for path in paths:
        p = load_profile(path, env={})
        pid = p["id"]
        tid = p["title_id"]
        port = p["port"]
        thread = p["thread_name"]

        if tid in RESERVED_UPSTREAM_TITLE_IDS:
            raise ProfileError(
                f"Profile {pid!r} title_id {tid} collides with {RESERVED_UPSTREAM_TITLE_IDS[tid]}"
            )
        if port in RESERVED_UPSTREAM_PORTS:
            raise ProfileError(
                f"Profile {pid!r} port {port} collides with {RESERVED_UPSTREAM_PORTS[port]}"
            )
        if pid in seen_ids:
            raise ProfileError(f"Duplicate profile id {pid!r} in {path} and {seen_ids[pid]}")
        if tid in seen_title_ids:
            raise ProfileError(f"Duplicate title_id {tid} in {pid!r} and {seen_title_ids[tid]!r}")
        if port in seen_ports:
            raise ProfileError(f"Duplicate port {port} in {pid!r} and {seen_ports[port]!r}")
        if thread in seen_threads:
            raise ProfileError(f"Duplicate thread_name {thread!r} in {pid!r} and {seen_threads[thread]!r}")

        if p["payload"]["source"] == "github" and not p["payload"]["sha256"]:
            raise ProfileError(f"Checked-in GitHub profile {pid!r} must pin payload.sha256")

        seen_ids[pid] = path
        seen_title_ids[tid] = pid
        seen_ports[port] = pid
        seen_threads[thread] = pid
        loaded.append(p)

    return loaded


def main(argv=None):
    parser = argparse.ArgumentParser(description="Resolve and export PS5 WebKit shortcut build profiles.")
    parser.add_argument("--profile", default=None, help="Profile name (under profiles/) or path to JSON.")
    parser.add_argument("--sync-header", action="store_true", help="Write include/wkali_profile.h if changed.")
    parser.add_argument("--header-out", default=PROFILE_HEADER, help="Destination path for --sync-header.")
    parser.add_argument("--write-mk", default=None, help="Write Make variable definitions to this path if changed.")
    parser.add_argument("--get", default=None, help="Print one flattened field value.")
    parser.add_argument("--shell", action="store_true", help="Emit POSIX shell variable assignments.")
    parser.add_argument("--json", action="store_true", help="Emit resolved profile JSON.")
    parser.add_argument("--validate-all", action="store_true", help="Validate all profiles/*.json.")
    parser.add_argument("--list", action="store_true", help="List available profile IDs (default profile first).")
    args = parser.parse_args(argv)

    try:
        if args.list:
            profiles = validate_all_profiles()
            ids = sorted(p["id"] for p in profiles)
            if DEFAULT_PROFILE in ids:
                ids.remove(DEFAULT_PROFILE)
                ids.insert(0, DEFAULT_PROFILE)
            for pid in ids:
                print(pid)
            return 0

        if args.validate_all:
            profiles = validate_all_profiles()
            print(f"Validated {len(profiles)} profile(s): {', '.join(p['id'] for p in profiles)}")
            return 0

        profile = load_profile(args.profile)

        if args.sync_header:
            sync_profile_header(profile, dest=args.header_out)
        if args.write_mk:
            sync_make_vars(profile, dest=args.write_mk)

        if args.get is not None:
            fields = flat_fields(profile)
            if args.get not in fields:
                raise ProfileError(f"Unknown field {args.get!r}; valid: {', '.join(sorted(fields))}")
            print(fields[args.get])
        elif args.shell:
            for key, value in flat_fields(profile).items():
                print(f"PROFILE_{key.upper()}={shlex.quote(value)}")
        elif args.json:
            print(json.dumps(profile, indent=2))
        elif not args.sync_header and not args.write_mk:
            print(json.dumps(profile, indent=2))
    except ProfileError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
