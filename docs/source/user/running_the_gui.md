# Running the GUI

This page covers launch options, local access, logging, and platform notes for the
GUISkinDose graphical interface. Install steps are on the [Installation](install.md) page.

## Launching

After installing `guiskindose[gui]`, start the GUI:

```bash
guiskindose --mode gui            # opens in your browser
guiskindose --mode gui --native   # own window; needs guiskindose[gui-native]
```

`python -m guiskindose --mode gui [--native]` is equivalent.

### Browser and native window requirements

The GUI uses NiceGUI 4, which needs a current browser engine:

| Mode | Minimum |
|------|---------|
| Browser | Chrome or Edge 121+, or Safari 17.2+ |
| Windows, `--native` | WebView2 (Edge) 121+ and .NET Framework 4.6.2+ |
| macOS, `--native` | macOS 14.2+ (Safari 17.2 WebKit) |

On Windows, `--native` refuses to open a window when it cannot find a usable WebView2
runtime, and prints how to install the Evergreen runtime. On macOS, `--native` needs
macOS 14.2 or newer; older systems can still use browser mode with a current browser.
Linux native mode uses the system WebKitGTK, which must be current enough for NiceGUI 4.

### From a source checkout

The launcher scripts also set up the interpreter and dependencies.

**macOS / Linux:**

```bash
chmod +x run_gui.sh   # one-time setup, enables executing the sh script
./run_gui.sh
```

**Windows:**

```bat
run_gui.bat
```

Both scripts prompt you to run in browser mode (option 1) or native window mode
(option 2, default).

### Double-click launchers

After the first run, each OS usually has a file you can double-click, with the GUISkinDose icon.
Setup is best effort; if it cannot finish, the launcher script still works.

| OS | Double-click | Created by |
|----|--------------|------------|
| macOS | `GUISkinDose.command` (opens Terminal) | Tracked; its icon is set on first run |
| Windows | `GUISkinDose.lnk` | The first `run_gui.bat` run |
| Linux | `GUISkinDose.desktop` (GNOME: allow launching if asked) | The first `./run_gui.sh` run, if setup succeeds |

The generated shortcuts (`GUISkinDose.lnk` and `GUISkinDose.desktop`) stay inside the
checkout and are git-ignored; `GUISkinDose.command` is tracked. On Linux, setup is skipped under
WSL, when the checkout path contains characters a desktop file cannot hold, and when
`GUISkinDose.desktop` is a symlink. On Linux, GNOME records the
"allow launching" trust flag in its own metadata store under your home folder. Set
`GUISKINDOSE_NO_LAUNCHER_SETUP=1` to skip creating them. On macOS, a checkout downloaded
as a ZIP is quarantined: allow it under System Settings → Privacy & Security → Open
Anyway. A `git clone` is not quarantined.

## Local-only access

The GUI has no user accounts and keeps the loaded study in one shared, in-process state.
It always binds to `127.0.0.1` (localhost) and refuses any other host. There is no LAN or
remote mode. Do not expose it with a proxy. Run the GUI on the machine where the data may
reside instead.

Browser mode adds three protections on top of loopback binding (see
`src/guiskindose/gui/loopback_security.py`):

- **Per-launch token.** The console prints a launch URL with a random secret, and the
  browser opens it automatically. An HTTP request that carries the token in its query
  string starts a session, on any path. All other HTTP and websocket requests need the
  session cookie. The token stays valid until the server
  restarts, so a second browser profile or a cleared cookie does not lock you out. After
  a restart, old tabs stop working; use the new console URL.
- **Strict Host validation.** Only the loopback address is accepted, which blocks DNS
  rebinding.
- **Origin validation.** Websocket and HTTP requests that carry a foreign `Origin` are
  rejected as cross-site.

Loopback binding is per machine, not per user. Anyone logged into the same machine who
has the launch URL or an active session sees the same state. On shared workstations, use
one operator at a time or per-operator machines. Native mode enforces the same Host and
Origin checks but has no launch token, because the embedded window is the trusted client.
Another local user can therefore still reach its port.
The in-app help page *Loopback scope and local access* covers this in more detail.

## Logging and privacy

The CLI and GUI log to the console (stderr). Native mode has no visible terminal, so
launch it from a shell if you need to read diagnostic output. No log file is written
unless `configure_logging(log_file=...)` is wired at startup; the optional file sink in
`guiskindose.debug` supports rotation and size caps.

The portable desktop app is the exception, because it has no console. It writes
`guiskindose-native.log` in a per-user folder under the system temporary directory
(Python's `tempfile.gettempdir()`, which honors `TMPDIR`, `TEMP`, or `TMP` before a
platform default). The folder is `guiskindose` on Windows and `guiskindose-<uid>` on
macOS and Linux. On macOS and Linux the folder is owner-only (`0o700`) and the file is
`0o600`. On Windows the folder inherits the permissions of that temporary directory,
which is normally your per-user `%TEMP%`. The app clears the log at each launch and caps it at about 4 MiB across rotated
files. Set `GUISKINDOSE_NO_FILE_LOG=1` to turn it off, for example on a shared computer.
At the default INFO level, the file carries no file names, paths, or patient
identifiers. If a `debug.json` category is turned on, the file also records DEBUG
output, and the caveats below about debug output apply to it. On Linux the portable app
opens in your browser, and the launch URL it prints carries a per-launch secret. The app
opens that URL for you, and the log file records it as `token=<redacted>`, so the secret
never reaches the file. The portable app is still
a development spike and is not yet published.

The app's default logging does not record file names or paths, because RDSR filenames
often contain patient identifiers. It logs progress and warning messages. File type, size,
and event counts appear only in the opt-in category-tagged output described below. This
guarantee does not cover module-level `DEBUG` output, described below. Extra
category-tagged `DEBUG` output is opt-in through a `debug.json` in the working directory:

```json
{ "GUI": true, "PROCESSING": true, "CALCULATION": true, "RENDERING": true }
```

Some module-level debug lines print without that file. The app's own error logging
redacts identifiers, but debug output may not. Review console output and any log file
for PHI before sharing them, for example in an issue. If in doubt, delete the log file
instead of sharing it.

## PNG export

PNG dose maps, and the dose-map images embedded in XLSX, PDF, HTML, and DOCX reports, are
rendered by Kaleido.
Kaleido 1.x needs a Chromium-family browser such as Chrome or Edge installed on the machine
and no longer bundles one. Without a browser, PNG export opens a dialog with the
`plotly_get_chrome -y` command to copy (or set `BROWSER_PATH` to an existing Chrome or
Chromium), and reports show "Image unavailable" in place of the images. HTML dose maps, JSON,
CSV, and the report text and tables still work. The portable Full app renders with its bundled
Chromium; the Light app has no PNG export by design.

## Platform notes (Tkinter)

Tkinter is optional. Native mode asks pywebview for your screen size, and uses Tkinter only if
pywebview cannot report it. If neither works, the window opens at a default size. The failure
is logged at `DEBUG` level only.

The native **Save As** dialog comes from pywebview, not Tkinter. In native mode, cancelling
that dialog skips the export. Browser-mode exports always go through a normal browser download.

Tkinter ships with Python but is built only when the Tcl/Tk libraries are present, so it
can be missing (commonly with `pyenv` builds). It is not a pip package. To install it:

| Platform | Command |
|---|---|
| macOS, Homebrew Python | `brew install python-tk` (or `python-tk@3.12` for a specific version) |
| macOS, pyenv Python | `brew install tcl-tk`, then reinstall the interpreter: `pyenv install 3.12.9` |
| Debian / Ubuntu | `sudo apt install python3-tk` |
| Fedora | `sudo dnf install python3-tkinter` |
| Windows | Included with the python.org installer; keep "tcl/tk and IDLE" checked |

Verify with `python -c "import tkinter; print(tkinter.TkVersion)"`.

Native window mode remembers the last window size, position, and maximized state in
`%LOCALAPPDATA%\GUISkinDose\gui.json` on Windows or `~/.guiskindose/gui.json` on macOS and
Linux (and Windows when `LOCALAPPDATA` is unset). The first launch opens maximized.
On Windows, an existing `~/.guiskindose/gui.json` is still read when the current file is
missing or invalid; on any platform, an existing `~/.mypyskindose/gui.json` remains a
read-only fallback. Changes and corrupt-file backups are written only at the current path.
