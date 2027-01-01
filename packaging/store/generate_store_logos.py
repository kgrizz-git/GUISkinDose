"""Render Microsoft Store listing logo PNGs from the GUISkinDose icon artwork.

Usage:
    uv run --no-sync python packaging/store/generate_store_logos.py

Requires the Playwright Python package and an installed Chromium browser. The
committed PNGs under packaging/store/ are the reviewed canonical assets; rerun
this script on macOS with the Avenir Next font after changing the artwork/layout.
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "packaging/store"

DEFS = """<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b121c"/><stop offset="1" stop-color="#020305"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#4f6bdc" stop-opacity=".20"/><stop offset=".55" stop-color="#0D9488" stop-opacity=".06"/><stop offset="1" stop-color="#0D9488" stop-opacity="0"/></radialGradient>
<linearGradient id="body" gradientUnits="userSpaceOnUse" x1="7" y1="0" x2="58" y2="0"><stop offset="0" stop-color="#14B8A6"/><stop offset="1" stop-color="#5B50E6"/></linearGradient>
<linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#F8FAFC" stop-opacity=".75"/><stop offset="1" stop-color="#F8FAFC" stop-opacity=".2"/></linearGradient>
<radialGradient id="hot"><stop offset="0" stop-color="#FACC15"/><stop offset=".5" stop-color="#EF4444"/><stop offset="1" stop-color="#EF4444" stop-opacity="0"/></radialGradient>
<clipPath id="pt"><circle cx="13" cy="25" r="6"/><path d="M19 31 C19 20 24 17 33 17 C44 17 47 22 52 22 C57 22 58 26 58 31 Z"/></clipPath>
</defs>"""

# Same geometry as the app icon, except the torso rests on the table (y=31, was 30).
SCENE = """<path d="M33 57 L21 32 L45 32 Z" fill="url(#beam)"/><circle cx="33" cy="57" r="3.4" fill="#F8FAFC"/>
<g clip-path="url(#pt)"><rect width="64" height="64" fill="url(#body)"/><ellipse cx="33" cy="31" rx="12" ry="7.5" fill="url(#hot)"/></g>
<rect x="5" y="31" width="54" height="3" rx="1.5" fill="#A9B7CB"/>"""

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


def art(width: int, height: int, scale: float, top: float, labels: str = "") -> str:
    """Scene bbox is x 5..59, y 17..60.4 in icon units; `top` is its canvas y."""
    tx, ty = width / 2 - 32 * scale, top - 17 * scale
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">{DEFS}\n'
        f'<rect width="{width}" height="{height}" fill="url(#bg)"/>\n'
        f'<ellipse cx="{width / 2}" cy="{ty + 27 * scale}" rx="{44 * scale}" ry="{34 * scale}" fill="url(#glow)"/>\n'
        f'<g transform="translate({tx} {ty}) scale({scale})">{SCENE}</g>{labels}</svg>'
    )


POSTER_TITLE = text(720, 280, 190, 700, TITLE_COLOR, "GUISkinDose", -4)
POSTER_SUBTITLE = text(720, 388, 64, 500, SUBTITLE_COLOR, "Peak skin dose estimation") + text(
    720, 478, 64, 500, SUBTITLE_COLOR, "for research and QA"
)

ART = {
    "guiskindose_store_poster_1440x2160": art(1440, 2160, 24.8, 760, POSTER_TITLE + POSTER_SUBTITLE),
    "guiskindose_store_logo_2160x2160": art(2160, 2160, 30, 430),
    "guiskindose_store_app_tile_300x300": art(300, 300, 4.7, 48),
    "guiskindose_store_superhero_3840x2160": art(3840, 2160, 44, 180),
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
