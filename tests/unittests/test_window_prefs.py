"""Unit tests for native window geometry preferences."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from guiskindose.gui import window_prefs
from guiskindose.gui.window_prefs import (
    NativeWindowPrefs,
    ScreenBounds,
    config_path,
    default_normal_bounds,
    geometry_looks_maximized,
    load_gui_config,
    load_native_window_prefs,
    new_config_path,
    primary_screen,
    save_gui_config,
    save_native_window_prefs,
    title_bar_accessible_on_any_screen,
    validate_prefs,
)

PRIMARY = ScreenBounds(0, 0, 1920, 1080, is_primary=True)
SECONDARY = ScreenBounds(1920, 0, 1280, 720)


def test_load_missing_file_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr(
        window_prefs,
        "config_path",
        lambda: tmp_path / "missing" / "gui.json",
    )
    assert load_native_window_prefs() is None


def test_load_corrupt_json_returns_none(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(window_prefs, "config_path", lambda: path)
    assert load_native_window_prefs() is None


def test_load_gui_config_missing_file_returns_empty_dict(tmp_path, monkeypatch):
    monkeypatch.setattr(
        window_prefs,
        "config_path",
        lambda: tmp_path / "missing" / "gui.json",
    )
    assert load_gui_config() == {}


def test_load_gui_config_corrupt_json_returns_empty_dict_and_backs_up(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: path)

    assert load_gui_config() == {}
    assert not path.exists()
    assert path.with_suffix(".json.corrupt").read_text(encoding="utf-8") == "{not json"


def test_load_gui_config_non_object_json_returns_empty_dict_and_backs_up(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text("[]", encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: path)

    assert load_gui_config() == {}
    assert not path.exists()
    assert path.with_suffix(".json.corrupt").read_text(encoding="utf-8") == "[]"


def test_load_gui_config_backup_failure_still_returns_empty_dict(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text("{not json", encoding="utf-8")
    path.with_suffix(".json.corrupt").mkdir()
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: path)

    assert load_gui_config() == {}
    assert path.exists()


def test_load_gui_config_unreadable_primary_exists_falls_back(tmp_path, monkeypatch):
    primary = tmp_path / "appdata" / "gui.json"
    previous = tmp_path / "home" / ".guiskindose" / "gui.json"
    previous.parent.mkdir(parents=True)
    previous.write_text('{"previous": true}', encoding="utf-8")
    original_exists = Path.exists

    def fake_exists(path: Path) -> bool:
        if path == primary:
            raise PermissionError("access denied")
        return original_exists(path)

    monkeypatch.setattr(Path, "exists", fake_exists)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: primary)
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous)
    monkeypatch.setattr(window_prefs, "config_path", lambda: tmp_path / "legacy" / "gui.json")

    assert load_gui_config() == {"previous": True}


def test_load_gui_config_backup_exists_failure_is_best_effort(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text("{not json", encoding="utf-8")
    original_exists = Path.exists
    calls = 0

    def fake_exists(candidate: Path) -> bool:
        nonlocal calls
        if candidate == path:
            calls += 1
            if calls == 2:
                raise PermissionError("access denied")
        return original_exists(candidate)

    monkeypatch.setattr(Path, "exists", fake_exists)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: path)

    assert load_gui_config() == {}
    assert original_exists(path)


def test_save_gui_config_round_trip_preserves_arbitrary_keys(tmp_path, monkeypatch):
    target = tmp_path / "nested" / "gui.json"
    monkeypatch.setattr(window_prefs, "config_path", lambda: target)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: target)
    payload = {
        "schema_version": 1,
        "native_window": {"maximized": False, "width": 800, "height": 600, "x": 10, "y": 20},
        "onboardingDismissed": True,
    }

    save_gui_config(payload)

    assert load_gui_config() == payload


def test_save_gui_config_failure_leaves_existing_config_and_cleans_temp(tmp_path, monkeypatch):
    target = tmp_path / "gui.json"
    target.write_text('{"existing": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "config_path", lambda: target)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: target)

    with pytest.raises(TypeError):
        save_gui_config({"bad": object()})

    assert json.loads(target.read_text(encoding="utf-8")) == {"existing": True}
    assert list(tmp_path.glob("*.tmp")) == []


def test_load_wrong_schema_returns_none(tmp_path, monkeypatch):
    path = tmp_path / "gui.json"
    path.write_text(
        json.dumps({"schema_version": 2, "native_window": {"maximized": False}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(window_prefs, "config_path", lambda: path)
    assert load_native_window_prefs() is None


def test_load_save_round_trip(tmp_path, monkeypatch):
    monkeypatch.setattr(window_prefs, "config_path", lambda: tmp_path / "gui.json")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: tmp_path / "gui.json")
    prefs = NativeWindowPrefs(maximized=True, width=1200, height=800, x=100, y=50)
    save_native_window_prefs(prefs)
    loaded = load_native_window_prefs()
    assert loaded == prefs


def test_save_creates_parent_directory(tmp_path, monkeypatch):
    target = tmp_path / "nested" / "gui.json"
    monkeypatch.setattr(window_prefs, "config_path", lambda: target)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: target)
    save_native_window_prefs(NativeWindowPrefs(False, 800, 600, 0, 0))
    assert target.is_file()


def test_save_native_window_prefs_preserves_onboarding_flag(tmp_path, monkeypatch):
    target = tmp_path / "gui.json"
    target.write_text(json.dumps({"onboardingDismissed": True}), encoding="utf-8")
    monkeypatch.setattr(window_prefs, "config_path", lambda: target)
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: target)

    save_native_window_prefs(NativeWindowPrefs(False, 800, 600, 0, 0))

    loaded = json.loads(target.read_text(encoding="utf-8"))
    assert loaded["onboardingDismissed"] is True
    assert loaded["schema_version"] == 1
    assert loaded["native_window"] == {
        "maximized": False,
        "width": 800,
        "height": 600,
        "x": 0,
        "y": 0,
    }


def test_screen_bounds_coerces_floats():
    screen = ScreenBounds(10.9, 20.1, 800.5, 600.7)
    assert (screen.x, screen.y, screen.width, screen.height) == (10, 20, 800, 600)


def test_primary_screen_prefers_is_primary():
    assert primary_screen([SECONDARY, PRIMARY]) == PRIMARY


def test_primary_screen_uses_largest_without_primary_flag():
    large = ScreenBounds(0, 0, 2560, 1440)
    small = ScreenBounds(0, 0, 1280, 720)
    assert primary_screen([small, large]) == large


def test_geometry_looks_maximized_empty_screens():
    assert geometry_looks_maximized(1920, 1080, []) is False


def test_geometry_looks_maximized_threshold():
    assert geometry_looks_maximized(1700, 900, [PRIMARY]) is False
    assert geometry_looks_maximized(1920, 1000, [PRIMARY]) is True


def test_title_bar_accessible_empty_screens():
    assert title_bar_accessible_on_any_screen(0, 0, 800, 600, []) is False


def test_title_bar_accessible_rejects_above_screen():
    assert title_bar_accessible_on_any_screen(0, -50, 800, 600, [PRIMARY]) is False


def test_title_bar_accessible_accepts_secondary_monitor():
    assert title_bar_accessible_on_any_screen(2000, 50, 800, 600, [PRIMARY, SECONDARY]) is True


def test_validate_prefs_empty_screens_preserves_position():
    prefs = NativeWindowPrefs(False, 800, 600, 2500, 100)
    validated = validate_prefs(prefs, [])
    assert validated.x == 2500
    assert validated.y == 100


def test_validate_prefs_reclamps_off_screen_title_bar():
    prefs = NativeWindowPrefs(False, 800, 600, 100, -50)
    validated = validate_prefs(prefs, [PRIMARY])
    assert title_bar_accessible_on_any_screen(validated.x, validated.y, validated.width, validated.height, [PRIMARY])


def test_default_normal_bounds_empty_screens():
    prefs = default_normal_bounds([])
    assert (prefs.width, prefs.height, prefs.x, prefs.y) == (1024, 768, 0, 0)
    assert prefs.maximized is False


def test_default_normal_bounds_centered_seventy_five_percent():
    prefs = default_normal_bounds([PRIMARY])
    assert prefs.width == int(1920 * 0.75)
    assert prefs.height == int(1080 * 0.75)
    assert prefs.x == (1920 - prefs.width) // 2
    assert prefs.y == (1080 - prefs.height) // 2


def test_config_path_under_home():
    assert config_path().name == "gui.json"
    assert config_path().parent.name == ".mypyskindose"


def test_autouse_fixture_isolates_all_gui_config_paths(tmp_path):
    paths = (
        window_prefs.new_config_path(),
        window_prefs.previous_config_path(),
        window_prefs.config_path(),
    )
    assert all(path.is_relative_to(tmp_path) for path in paths)


def test_new_config_path_uses_user_config_dir(tmp_path, monkeypatch):
    target_dir = tmp_path / "local" / "GUISkinDose"
    monkeypatch.setattr(window_prefs, "user_config_dir", lambda: target_dir)
    assert new_config_path() == target_dir / "gui.json"


def test_load_gui_config_skips_corrupt_primary_for_valid_previous(tmp_path, monkeypatch):
    primary = tmp_path / "appdata" / "gui.json"
    previous = tmp_path / "home" / ".guiskindose" / "gui.json"
    primary.parent.mkdir(parents=True)
    previous.parent.mkdir(parents=True)
    primary.write_text("{not json", encoding="utf-8")
    previous.write_text('{"previous": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: primary)
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous)
    monkeypatch.setattr(window_prefs, "config_path", lambda: tmp_path / "old" / "gui.json")

    assert load_gui_config() == {"previous": True}
    assert not primary.exists()
    assert primary.with_suffix(".json.corrupt").read_text(encoding="utf-8") == "{not json"
    assert previous.exists()


def test_load_gui_config_skips_corrupt_previous_for_valid_legacy(tmp_path, monkeypatch):
    previous = tmp_path / "home" / ".guiskindose" / "gui.json"
    legacy = tmp_path / "old" / "gui.json"
    previous.parent.mkdir(parents=True)
    legacy.parent.mkdir(parents=True)
    previous.write_text("[]", encoding="utf-8")
    legacy.write_text('{"legacy": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: tmp_path / "appdata" / "gui.json")
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous)
    monkeypatch.setattr(window_prefs, "config_path", lambda: legacy)

    assert load_gui_config() == {"legacy": True}
    assert previous.read_text(encoding="utf-8") == "[]"
    assert not previous.with_suffix(".json.corrupt").exists()
    assert legacy.read_text(encoding="utf-8") == '{"legacy": true}'


@pytest.mark.parametrize("bad_value", ["{not json", "[]"])
def test_load_gui_config_invalid_fallbacks_are_read_only(tmp_path, monkeypatch, bad_value):
    primary = tmp_path / "appdata" / "gui.json"
    previous = tmp_path / "home" / ".guiskindose" / "gui.json"
    legacy = tmp_path / "home" / ".mypyskindose" / "gui.json"
    for fallback in (previous, legacy):
        fallback.parent.mkdir(parents=True)
        fallback.write_text(bad_value, encoding="utf-8")
        fallback.with_suffix(".json.corrupt").write_text("existing backup", encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: primary)
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous)
    monkeypatch.setattr(window_prefs, "config_path", lambda: legacy)

    assert load_gui_config() == {}
    assert not primary.exists()
    for fallback in (previous, legacy):
        assert fallback.read_text(encoding="utf-8") == bad_value
        assert fallback.with_suffix(".json.corrupt").read_text(encoding="utf-8") == "existing backup"


def test_load_gui_config_falls_back_to_previous_home_path(tmp_path, monkeypatch):
    new_cfg = tmp_path / "appdata" / "gui.json"
    previous_cfg = tmp_path / "home" / ".guiskindose" / "gui.json"
    previous_cfg.parent.mkdir(parents=True)
    previous_cfg.write_text('{"previous": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: tmp_path / "old" / "gui.json")

    assert load_gui_config() == {"previous": True}


def test_save_gui_config_writes_new_path_after_previous_home_read(tmp_path, monkeypatch):
    new_cfg = tmp_path / "appdata" / "gui.json"
    previous_cfg = tmp_path / "home" / ".guiskindose" / "gui.json"
    previous_cfg.parent.mkdir(parents=True)
    previous_cfg.write_text('{"previous": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "previous_config_path", lambda: previous_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: tmp_path / "old" / "gui.json")

    data = load_gui_config()
    data["saved"] = True
    save_gui_config(data)

    assert json.loads(new_cfg.read_text(encoding="utf-8")) == {"previous": True, "saved": True}
    assert json.loads(previous_cfg.read_text(encoding="utf-8")) == {"previous": True}


def test_load_gui_config_prefers_new_home_path_when_both_exist(tmp_path, monkeypatch):
    new_cfg = tmp_path / "new" / "gui.json"
    old_cfg = tmp_path / "old" / "gui.json"
    new_cfg.parent.mkdir()
    old_cfg.parent.mkdir()
    new_cfg.write_text('{"new": true}', encoding="utf-8")
    old_cfg.write_text('{"old": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)
    assert load_gui_config() == {"new": True}


def test_load_gui_config_falls_back_to_old_home_path_when_new_missing(tmp_path, monkeypatch):
    old_cfg = tmp_path / "old" / "gui.json"
    old_cfg.parent.mkdir()
    old_cfg.write_text('{"old": true}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)
    assert load_gui_config() == {"old": True}


def test_save_gui_config_writes_new_path(tmp_path, monkeypatch):
    target = tmp_path / ".guiskindose" / "gui.json"
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: target)
    save_gui_config({"k": "v"})
    assert json.loads(target.read_text(encoding="utf-8")) == {"k": "v"}


def test_load_prefers_new_path_and_save_updates_new_path(tmp_path, monkeypatch):
    """PR 1 contract: both files exist → read new content, save updates NEW, old unchanged."""
    new_cfg = tmp_path / "new" / "gui.json"
    old_cfg = tmp_path / "old" / "gui.json"
    new_cfg.parent.mkdir()
    old_cfg.parent.mkdir()
    new_cfg.write_text('{"from": "new"}', encoding="utf-8")
    old_cfg.write_text('{"from": "old"}', encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)

    assert load_gui_config() == {"from": "new"}
    save_gui_config({"saved": True})
    assert json.loads(new_cfg.read_text(encoding="utf-8")) == {"saved": True}
    assert json.loads(old_cfg.read_text(encoding="utf-8")) == {"from": "old"}


def test_load_modify_save_dismiss_onboarding_with_both_files_existing(tmp_path, monkeypatch):
    """dismiss_onboarding() must persist to the new file when both exist."""
    from guiskindose.gui.onboarding import dismiss_onboarding

    new_cfg = tmp_path / "new" / "gui.json"
    old_cfg = tmp_path / "old" / "gui.json"
    new_cfg.parent.mkdir()
    old_cfg.parent.mkdir()
    new_cfg.write_text(json.dumps({"onboardingDismissed": False, "from": "new"}), encoding="utf-8")
    old_cfg.write_text(json.dumps({"onboardingDismissed": False, "from": "old"}), encoding="utf-8")
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)

    dismiss_onboarding()

    assert json.loads(new_cfg.read_text(encoding="utf-8"))["onboardingDismissed"] is True
    assert json.loads(new_cfg.read_text(encoding="utf-8"))["from"] == "new"
    assert json.loads(old_cfg.read_text(encoding="utf-8"))["onboardingDismissed"] is False
    assert json.loads(old_cfg.read_text(encoding="utf-8"))["from"] == "old"
    # Next load sees the new file.
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)
    from guiskindose.gui.onboarding import is_onboarding_dismissed

    assert is_onboarding_dismissed() is True


def test_load_modify_save_native_window_prefs_with_both_files_existing(tmp_path, monkeypatch):
    """save_native_window_prefs() must persist to the new file when both exist."""
    new_cfg = tmp_path / "new" / "gui.json"
    old_cfg = tmp_path / "old" / "gui.json"
    new_cfg.parent.mkdir()
    old_cfg.parent.mkdir()
    new_cfg.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "from": "new",
                "native_window": {"maximized": False, "width": 900, "height": 600, "x": 0, "y": 0},
            }
        ),
        encoding="utf-8",
    )
    old_cfg.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "from": "old",
                "native_window": {"maximized": False, "width": 800, "height": 600, "x": 0, "y": 0},
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)

    save_native_window_prefs(NativeWindowPrefs(maximized=True, width=1024, height=768, x=10, y=20))

    new_data = json.loads(new_cfg.read_text(encoding="utf-8"))
    assert new_data["native_window"]["width"] == 1024
    assert new_data["from"] == "new"
    old_data = json.loads(old_cfg.read_text(encoding="utf-8"))
    assert old_data["native_window"]["width"] == 800
    assert old_data["from"] == "old"
    # Next load sees the new file.
    monkeypatch.setattr(window_prefs, "new_config_path", lambda: new_cfg)
    monkeypatch.setattr(window_prefs, "config_path", lambda: old_cfg)
    loaded = load_native_window_prefs()
    assert loaded == NativeWindowPrefs(maximized=True, width=1024, height=768, x=10, y=20)


def test_window_prefs_source_has_no_webview_import():
    from pathlib import Path

    import guiskindose.gui.window_prefs as wp

    source = Path(wp.__file__).read_text(encoding="utf-8")
    assert "import webview" not in source
    assert "from webview" not in source
