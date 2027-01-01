"""Per-user application-data directory selection.

Windows keeps GUI preferences and the default equipment-profile store under
``%LOCALAPPDATA%\\GUISkinDose`` so MSIX/Store installs are redirected into the
package data container and removed on uninstall. Other platforms keep the
existing ``~/.guiskindose`` location.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

APP_DIR_NAME = "GUISkinDose"
HOME_CONFIG_DIR_NAME = ".guiskindose"


def _windows_local_appdata(environ: Mapping[str, str]) -> str | None:
    """Return a non-empty ``LOCALAPPDATA`` value, if configured."""
    value = environ.get("LOCALAPPDATA")
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def user_config_dir(
    *,
    platform: str | None = None,
    environ: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    """Return the per-user directory for preferences and equipment profiles.

    Windows uses ``%LOCALAPPDATA%/GUISkinDose`` when ``LOCALAPPDATA`` is set;
    otherwise, and on all other platforms, returns ``~/.guiskindose``. Pure path
    computation: no filesystem access.
    """
    env = os.environ if environ is None else environ
    home_path = Path.home() if home is None else home
    host_platform = sys.platform if platform is None else platform
    if host_platform == "win32":
        local_appdata = _windows_local_appdata(env)
        if local_appdata is not None:
            return Path(local_appdata) / APP_DIR_NAME
    return home_path / HOME_CONFIG_DIR_NAME
