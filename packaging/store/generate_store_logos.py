"""Render Microsoft Store listing logo PNGs from the shared GUISkinDose icon SVG.

Usage:
    uv run --no-sync python packaging/store/generate_store_logos.py

Requires the Playwright Python package and an installed Chromium browser. The
committed PNGs under packaging/store/ are the reviewed canonical assets; rerun
this script on macOS with the Avenir Next font after changing the artwork/layout.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "packaging/store"

ICON_SVG = ROOT / "src/guiskindose/gui/static/guiskindose_icon.svg"

# Store-only backdrop glow; every other gradient and shape comes from the icon SVG.
GLOW = (
    '<radialGradient id="glow"><stop offset="0" stop-color="#4f6bdc" stop-opacity=".20"/>'
    '<stop offset=".55" stop-color="#0D9488" stop-opacity=".06"/>'
    '<stop offset="1" stop-color="#0D9488" stop-opacity="0"/></radialGradient>'
)
# Short-beam override for the Super hero and poster art: raise the beam source from
# y=57 to y=47 (icon units) so the whole scene clears the bottom third, where the
# Store may apply text/gradient overlays. The 1:1 logo and app tile keep the full beam.
SHORT_BEAM = (("M33 57 L21 32", "M33 47 L21 32"), ('cy="57"', 'cy="47"'))


def load_icon() -> tuple[str, str]:
    """Return the icon's gradient/clip definitions and its artwork without the rounded background."""
    svg = ICON_SVG.read_text(encoding="utf-8")
    match = re.search(r'<defs>(.*?)</defs>\s*<rect [^>]*fill="url\(#bg\)"/>(.*)</svg>', svg, re.DOTALL)
    if match is None:
        raise ValueError("Icon SVG must contain <defs>, then the background <rect>, then the artwork.")
    return match.group(1), match.group(2)


def shorten_beam(scene: str) -> str:
    """Apply SHORT_BEAM, failing loudly if the icon's beam geometry has changed."""
    for old, new in SHORT_BEAM:
        if scene.count(old) != 1:
            raise ValueError("Icon beam geometry changed; update SHORT_BEAM.")
        scene = scene.replace(old, new)
    return scene


ICON_DEFS, SCENE = load_icon()
DEFS = f"<defs>{ICON_DEFS}{GLOW}</defs>"

FONT = "font-family=\"'Avenir Next','Segoe UI','Helvetica Neue',Arial,sans-serif\" text-anchor=\"middle\""
TITLE_COLOR = "#F8FAFC"
SUBTITLE_COLOR = "#D5DEEA"


def text(
    x: int,
    y: int,
    size: int,
    weight: int,
    fill: str,
    value: str,
    spacing: int = 0,
) -> str:
    return (
        f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" letter-spacing="{spacing}">{value}</text>'
    )


def art(width: int, height: int, scale: float, top: float, labels: str = "", scene: str = SCENE) -> str:
    """Scene bbox is x 5..59, y 17..60.4 (y 17..50.4 with shortened hero beam); `top` is its canvas y."""
    tx, ty = width / 2 - 32 * scale, top - 17 * scale
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">{DEFS}\n'
        f'<rect width="{width}" height="{height}" fill="url(#bg)"/>\n'
        f'<ellipse cx="{width / 2}" cy="{ty + 27 * scale}" rx="{44 * scale}" ry="{34 * scale}" fill="url(#glow)"/>\n'
        f'<g transform="translate({tx} {ty}) scale({scale})">{scene}</g>{labels}</svg>'
    )


POSTER_TITLE = text(720, 280, 190, 700, TITLE_COLOR, "GUISkinDose", -4)
POSTER_SUBTITLE = text(720, 388, 64, 500, SUBTITLE_COLOR, "Peak skin dose estimation") + text(
    720, 478, 64, 500, SUBTITLE_COLOR, "for research and QA"
)

POSTER_SCALE, POSTER_TOP = 24.8, 580
HERO_SCALE, HERO_TOP = 38, 150
TILE_SCALE, TILE_TOP = 4.1, 61.03

ART = {
    "guiskindose_store_poster_1440x2160": art(
        1440, 2160, POSTER_SCALE, POSTER_TOP, POSTER_TITLE + POSTER_SUBTITLE, scene=shorten_beam(SCENE)
    ),
    "guiskindose_store_logo_2160x2160": art(2160, 2160, 30, 430),
    "guiskindose_store_app_tile_300x300": art(300, 300, TILE_SCALE, TILE_TOP),
    "guiskindose_store_superhero_3840x2160": art(3840, 2160, HERO_SCALE, HERO_TOP, scene=shorten_beam(SCENE)),
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for name, svg in ART.items():
                width, height = map(int, name.rsplit("_", 1)[1].split("x"))
                page = browser.new_page(viewport={"width": width, "height": height})
                page.set_content(f"<style>body{{margin:0}}svg{{display:block}}</style>{svg}")
                page.screenshot(path=str(OUT / f"{name}.png"))
                page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
