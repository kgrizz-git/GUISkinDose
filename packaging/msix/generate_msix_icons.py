"""Render MSIX manifest logo PNGs from the shared icon SVG.

Usage:
    uv run --no-sync python packaging/msix/generate_msix_icons.py

Requires the Playwright Python package and an installed Chromium browser. The
committed PNGs under packaging/msix/assets/ are the reviewed canonical assets.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
STORE_GENERATOR = ROOT / "packaging" / "store" / "generate_store_logos.py"
OUT_DIR = ROOT / "packaging" / "msix" / "assets"

SQUARE_ASSETS = {
    "StoreLogo.png": 50,
    "Square44x44Logo.png": 44,
    "Square71x71Logo.png": 71,
    "Square150x150Logo.png": 150,
    "Square310x310Logo.png": 310,
}
WIDE_SIZE = (310, 150)
# Scene bbox in icon units is 54 wide (x 5..59) by 43.4 high (y 17..60.4).
SCENE_WIDTH_UNITS = 54.0
SCENE_HEIGHT_UNITS = 43.4


def _load_store_generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("guiskindose_store_logo_generator", STORE_GENERATOR)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not load packaging/store/generate_store_logos.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _square_svg(generator: ModuleType, size: int) -> str:
    scale = size * 4.1 / 300
    top = size / 2 - (SCENE_HEIGHT_UNITS / 2) * scale
    return generator.art(size, size, scale, top)


def _wide_svg(generator: ModuleType) -> str:
    width, height = WIDE_SIZE
    scale = min(width * 0.78 / SCENE_WIDTH_UNITS, height * 0.78 / SCENE_HEIGHT_UNITS)
    top = height / 2 - (SCENE_HEIGHT_UNITS / 2) * scale
    return generator.art(width, height, scale, top)


def build_art(generator: ModuleType) -> dict[str, str]:
    art = {name: _square_svg(generator, size) for name, size in SQUARE_ASSETS.items()}
    art["Wide310x150Logo.png"] = _wide_svg(generator)
    return art


def main() -> None:
    generator = _load_store_generator()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    art = build_art(generator)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for filename, svg in art.items():
                # Derive dimensions from the SVG viewBox to keep this robust to layout edits.
                view_box = svg.split('viewBox="0 0 ', 1)[1].split('"', 1)[0]
                width, height = map(int, view_box.split()[:2])
                page = browser.new_page(viewport={"width": width, "height": height})
                page.set_content(f"<style>body{{margin:0}}svg{{display:block}}</style>{svg}")
                page.screenshot(path=str(OUT_DIR / filename))
                page.close()
        finally:
            browser.close()


if __name__ == "__main__":
    main()
