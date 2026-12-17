#!/usr/bin/env python3
"""Generate PS5 homescreen icon assets from the active profile's icon.

The default master SVG (assets/icon.svg) is a full-bleed sphere with no padding
and no background, so it gets a dark background and ~10% padding added. Custom
profile SVGs without the master <defs> layout are rendered directly, and
pre-rendered PNG icons are copied as-is.

Outputs:
  assets/icon0.png                        PS5 homescreen icon (512x512)

Rendering: rsvg-convert when available (installed in the ps5-webkit-autoloader-sdk
docker image), qlmanage as the built-in macOS fallback. Run via `make icons`.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

from profile_config import load_profile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICON0 = os.path.join(ROOT, "assets", "icon0.png")

VIEWBOX = 1024
ART_RADIUS = 510.04  # outermost extent of the master art (ring reaches y=1022.08)
PAD_FRACTION = 0.1
SCALE = (1.0 - 2.0 * PAD_FRACTION) * (VIEWBOX / 2.0) / ART_RADIUS
TRANSLATE = VIEWBOX * (1.0 - SCALE) / 2.0

BG_GRADIENT = """    <radialGradient id="wkalBg" cx="50%" cy="50%" r="75%">
      <stop offset="0%" stop-color="#0e182b"/>
      <stop offset="100%" stop-color="#060a13"/>
    </radialGradient>"""


def build_wrapper_svg(master_src):
    """Master SVG re-wrapped with a dark background and ~10% padding."""
    defs = re.search(r"<defs>(.*?)</defs>", master_src, re.S)
    art = re.search(r"</defs>(.*?)</svg>", master_src, re.S)
    if not defs or not art:
        return None
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {vb} {vb}">\n'
        "  <defs>\n"
        "{bg}\n"
        "{defs}\n"
        "  </defs>\n"
        '  <rect width="{vb}" height="{vb}" fill="url(#wkalBg)"/>\n'
        '  <g transform="translate({t} {t}) scale({s})">\n'
        "{art}\n"
        "  </g>\n"
        "</svg>\n"
    ).format(
        vb=VIEWBOX,
        bg=BG_GRADIENT,
        defs=defs.group(1).strip(),
        art=art.group(1).strip(),
        t=round(TRANSLATE, 3),
        s=round(SCALE, 6),
    )


def rsvg_render(svg_path, size):
    """Render the SVG to PNG bytes at the given size via rsvg-convert."""
    return subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), svg_path],
        check=True,
        capture_output=True,
    ).stdout


def ql_render(svg_path, size):
    """Render via QuickLook; use a unique temp filename to dodge its cache."""
    tmpdir = tempfile.mkdtemp(prefix="wkal-icon-")
    tmp_svg = os.path.join(tmpdir, os.urandom(4).hex() + ".svg")
    shutil.copyfile(svg_path, tmp_svg)
    subprocess.run(["qlmanage", "-t", "-s", str(size), "-o", tmpdir, tmp_svg],
                   check=True, capture_output=True)
    rendered = os.path.join(tmpdir, os.path.basename(tmp_svg) + ".png")
    with open(rendered, "rb") as f:
        return f.read()


def find_renderer():
    if shutil.which("rsvg-convert"):
        return rsvg_render
    if sys.platform == "darwin" and shutil.which("qlmanage"):
        return ql_render
    sys.exit(
        "Error: no SVG renderer found.\n"
        "  Run the build inside the ps5-webkit-autoloader-sdk docker image "
        "(has rsvg-convert),\n"
        "  or use macOS where qlmanage is available."
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate PS5 icon0.png for the active build profile.")
    parser.add_argument("--input", default=None, help="Source SVG or PNG path (defaults to active profile icon).")
    parser.add_argument("--output", default=ICON0, help="Output PNG path (default: assets/icon0.png).")
    args = parser.parse_args(argv)

    source = args.input or load_profile()["icon_path"]
    output = args.output
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)

    if source.lower().endswith(".png"):
        shutil.copyfile(source, output)
        print(f"Copied PNG icon asset from {os.path.relpath(source, ROOT)}:")
        print(f"  {os.path.relpath(output, ROOT)} ({os.path.getsize(output)} bytes)")
        return 0

    with open(source, "r", encoding="utf-8") as f:
        master_src = f.read()

    wrapper = build_wrapper_svg(master_src) if os.path.abspath(source) == os.path.join(ROOT, "assets", "icon.svg") else None
    render = find_renderer()

    with tempfile.TemporaryDirectory(prefix="wkal-icon-") as tmp:
        if wrapper is not None:
            svg_to_render = os.path.join(tmp, "icon-bg.svg")
            with open(svg_to_render, "w", encoding="utf-8") as f:
                f.write(wrapper)
        else:
            svg_to_render = source

        # PS5 homescreen icon (512x512)
        with open(output, "wb") as f:
            f.write(render(svg_to_render, 512))

    print(f"Generated icon assets from {os.path.relpath(source, ROOT)}:")
    print(f"  {os.path.relpath(output, ROOT)} ({os.path.getsize(output)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
