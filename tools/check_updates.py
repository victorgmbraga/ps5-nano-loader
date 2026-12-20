#!/usr/bin/env python3
"""Check upstream GitHub releases for all checked-in payload profiles.

Usage:
    python3 tools/check_updates.py                  # human-readable table
    python3 tools/check_updates.py --markdown       # GitHub-flavored markdown table
    python3 tools/check_updates.py --json           # JSON report
    python3 tools/check_updates.py --fail-on-updates  # exit 2 if any update is available
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

from profile_config import validate_all_profiles

GITHUB_API = "https://api.github.com"


def _fetch_releases(repo, token="", per_page=10):
    url = f"{GITHUB_API}/repos/{repo}/releases?per_page={per_page}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ps5-webkit-autoloader-update-checker",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_sha256(asset):
    digest = str(asset.get("digest") or "").strip().lower()
    if digest.startswith("sha256:") and len(digest) == 71:
        return digest.split(":", 1)[1]
    return ""


def select_release_asset(releases, expected_asset):
    """Pick the newest non-draft release containing the expected asset.

    Matches the exact asset filename first; if a repo uses version- or
    date-stamped ELF names (e.g. bazzite-bootc-loader-vX.Y.Z.elf), falls back
    to a release that contains exactly one .elf asset.
    """
    for rel in releases:
        if rel.get("draft"):
            continue
        assets = rel.get("assets") or []
        for asset in assets:
            if asset.get("name") == expected_asset:
                return rel, asset
        elf_assets = [a for a in assets if str(a.get("name") or "").lower().endswith(".elf")]
        if expected_asset.lower().endswith(".elf") and len(elf_assets) == 1:
            return rel, elf_assets[0]
    return None, None


def compare_profile_release(profile, releases):
    payload = profile["payload"]
    rel, asset = select_release_asset(releases, payload["asset"])
    if not rel or not asset:
        return {
            "profile": profile["id"],
            "app_name": profile["app_name"],
            "repo": payload["repo"],
            "current_tag": payload["tag"],
            "current_asset": payload["asset"],
            "current_sha256": payload["sha256"],
            "latest_tag": None,
            "latest_asset": None,
            "latest_sha256": "",
            "release_url": "",
            "published_at": "",
            "update_available": False,
            "status": "no-matching-release",
        }

    latest_tag = str(rel.get("tag_name") or "")
    latest_asset = str(asset.get("name") or "")
    latest_sha256 = _extract_sha256(asset)
    same_tag = latest_tag == payload["tag"]
    same_asset = latest_asset == payload["asset"]
    if latest_sha256:
        update_available = latest_sha256 != payload["sha256"].lower()
    else:
        update_available = not (same_tag and same_asset)

    return {
        "profile": profile["id"],
        "app_name": profile["app_name"],
        "repo": payload["repo"],
        "current_tag": payload["tag"],
        "current_asset": payload["asset"],
        "current_sha256": payload["sha256"],
        "latest_tag": latest_tag,
        "latest_asset": latest_asset,
        "latest_sha256": latest_sha256,
        "release_url": str(rel.get("html_url") or ""),
        "published_at": str(rel.get("published_at") or ""),
        "update_available": update_available,
        "status": "update-available" if update_available else "up-to-date",
    }


def format_markdown(results):
    lines = [
        "| Profile | Repo | Pinned | Latest | Status |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        repo_link = f"[{r['repo']}](https://github.com/{r['repo']})"
        latest = f"[{r['latest_tag']}]({r['release_url']})" if r["latest_tag"] and r["release_url"] else (r["latest_tag"] or "—")
        if r["status"] == "update-available":
            status = "Update available"
            if r["latest_sha256"]:
                status += f" (`{r['latest_sha256'][:12]}...`)"
        elif r["status"] == "up-to-date":
            status = "Up to date"
        else:
            status = r["status"]
        lines.append(f"| `{r['profile']}` | {repo_link} | `{r['current_tag']}` | {latest} | {status} |")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check upstream GitHub releases for pinned payload profiles.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    parser.add_argument("--markdown", action="store_true", help="Emit Markdown table.")
    parser.add_argument(
        "--fail-on-updates",
        action="store_true",
        help="Exit with code 2 when any payload update is available.",
    )
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    profiles = validate_all_profiles()
    results = []
    errors = 0

    for profile in profiles:
        payload = profile["payload"]
        if payload["source"] != "github":
            continue
        try:
            releases = _fetch_releases(payload["repo"], token=token)
            results.append(compare_profile_release(profile, releases))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            errors += 1
            results.append({
                "profile": profile["id"],
                "app_name": profile["app_name"],
                "repo": payload["repo"],
                "current_tag": payload["tag"],
                "current_asset": payload["asset"],
                "current_sha256": payload["sha256"],
                "latest_tag": None,
                "latest_asset": None,
                "latest_sha256": "",
                "release_url": "",
                "published_at": "",
                "update_available": False,
                "status": f"error: {exc}",
            })

    if args.json:
        print(json.dumps(results, indent=2))
    elif args.markdown:
        print(format_markdown(results))
    else:
        for r in results:
            tag_info = f"{r['current_tag']} -> {r['latest_tag']}" if r["update_available"] else f"{r['current_tag']}"
            extra = f" sha256={r['latest_sha256']}" if r["update_available"] and r["latest_sha256"] else ""
            print(f"{r['profile']:12s} {r['repo']:28s} {tag_info:34s} [{r['status']}]{extra}")

    if errors:
        return 1
    if args.fail_on_updates and any(r["update_available"] for r in results):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
