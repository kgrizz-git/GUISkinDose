"""Tests for the Store listing logo generator and its committed PNG dimensions."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GENERATOR_PATH = ROOT / "packaging" / "store" / "generate_store_logos.py"
STORE_DIR = ROOT / "packaging" / "store"
ICON_SVG = ROOT / "src" / "guiskindose" / "gui" / "static" / "guiskindose_icon.svg"
EXPECTED_ASSETS = {
    "guiskindose_store_poster_1440x2160": (1440, 2160),
    "guiskindose_store_logo_2160x2160": (2160, 2160),
    "guiskindose_store_app_tile_300x300": (300, 300),
    "guiskindose_store_superhero_3840x2160": (3840, 2160),
}


def _load_generator() -> Any:
    spec = importlib.util.spec_from_file_location("guiskindose_store_logo_generator", GENERATOR_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def generator() -> Any:
    return _load_generator()


def test_icon_scene_is_extracted_from_shared_svg(generator: Any) -> None:
    svg = ICON_SVG.read_text(encoding="utf-8")
    assert generator.SCENE in svg
    assert 'fill="url(#bg)"' not in generator.SCENE
    assert "#14B8A6" in generator.ICON_DEFS
    assert 'id="glow"' in generator.DEFS


def test_shorten_beam_is_hero_only_and_guards_geometry(generator: Any) -> None:
    shortened = generator.shorten_beam(generator.SCENE)
    assert "M33 47 L21 32" in shortened
    assert 'cy="47"' in shortened
    assert "M33 57 L21 32" not in shortened
    assert 'cy="57"' not in shortened

    broken_scene = generator.SCENE.replace("M33 57 L21 32", "M33 57 L20 32")
    with pytest.raises(ValueError, match="beam geometry"):
        generator.shorten_beam(broken_scene)


def test_art_specs_cover_expected_sizes_and_short_beam_override(generator: Any) -> None:
    assert set(generator.ART) == set(EXPECTED_ASSETS)
    for name, (width, height) in EXPECTED_ASSETS.items():
        svg = generator.ART[name]
        assert f'width="{width}" height="{height}"' in svg
        assert f'viewBox="0 0 {width} {height}"' in svg
        assert 'fill="url(#bg)"' in svg
        if name in {"guiskindose_store_poster_1440x2160", "guiskindose_store_superhero_3840x2160"}:
            assert "M33 47 L21 32" in svg
        else:
            assert "M33 57 L21 32" in svg
    assert "Peak skin dose estimation" in generator.ART["guiskindose_store_poster_1440x2160"]
    assert "Peak skin dose estimation" not in generator.ART["guiskindose_store_logo_2160x2160"]


def test_short_beam_layouts_clear_bottom_third_and_tile_margin(generator: Any) -> None:
    for scale, top in (
        (generator.POSTER_SCALE, generator.POSTER_TOP),
        (generator.HERO_SCALE, generator.HERO_TOP),
    ):
        assert top + (50.4 - 17) * scale <= 2160 * 2 / 3
    assert abs((300 - 54 * generator.TILE_SCALE) / 2 - 39.3) <= 0.5
    assert abs(generator.TILE_TOP + (43.4 * generator.TILE_SCALE) / 2 - 150) <= 0.5


@pytest.mark.parametrize(("name", "size"), EXPECTED_ASSETS.items())
def test_committed_store_pngs_are_opaque_and_sized(name: str, size: tuple[int, int]) -> None:
    path = STORE_DIR / f"{name}.png"
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert image.size == size
        assert image.mode == "RGB"
