# Greyline Hub on Windows

Per-user install. No administrator account, and no Python install of your own.
The setup program carries the python.org embeddable runtime and a WebView2
screen saver. Config stays in `%APPDATA%\GreylineHub`. The installer never
writes that folder. The server creates `config.json` there the first time it
starts. Grid and timezone only; the package does not store a street address.

## What you get

| Piece | Where |
| --- | --- |
| Server, embedded Python, saver, tray | `%LOCALAPPDATA%\GreylineHub` |
| Config | `%APPDATA%\GreylineHub\config.json` |
| Rotating log | `%LOCALAPPDATA%\GreylineHub\Logs\GreylineHub.log` (about 1 MB, 3 backups) |
| Cache | `%LOCALAPPDATA%\GreylineHub\state` |
| Logon start | Task Scheduler task `GreylineHub` (current user, not SYSTEM) |
| Tray | Startup folder shortcut, plus a Start menu shortcut |

`logging.file`, `logging.max_bytes`, and `logging.backups` are the same keys as on macOS. An empty `logging.file` uses the path above. `"none"` turns the file off.

The screen saver is `GreylineHub.scr` in the install folder. It is not copied to `System32` (that would need an administrator). Windows uses the full path in `HKCU\Control Panel\Desktop\SCRNSAVE.EXE` when you tick the box in setup.

## Install

From a GitHub Actions run, download the artifact `greyline-hub-windows`. The file inside is `GreylineHub-0.2.0-win64.exe`. Run it. Leave the screen-saver box unticked if you only want the server and the tray. Tick it to make Greyline Hub the saver for this account. Setup does not change the existing idle timeout.

The server listens on `http://127.0.0.1:8754/` unless `config.json` says otherwise. The tray menu has Open dashboard, Open config, Restart server, and Quit.

Windows 11 already includes the WebView2 Runtime. Windows 10 needs the [Evergreen WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) if the saver says it cannot open the page.

## Screen saver

Windows launches the `.scr` with the usual switches:

| Switch | What it does |
| --- | --- |
| `/s` | Full screen. The dashboard is on the primary monitor. Other monitors go black. Mouse movement, a click, or a key closes it. |
| `/p <hwnd>` | Preview in the Screen Saver Settings dialog. A static card, not a live WebView, because that tiny window is destroyed by the shell. |
| `/c` | A dialog that names `http://127.0.0.1:8754/config/` and has **Open config in browser**. The server must be running. |
| no switch | Same dialog as `/c`, which is what a double-click of the `.scr` does. |

The page itself keeps polling. The saver does not draw the map natively.

If "On resume, display logon screen" is on, Windows runs the saver on a secure desktop. WebView2 sometimes stays blank there. The saver asks WebView2 to use software rendering. If the secure desktop is still blank, turn that lock option off, or open the dashboard from the tray instead.

## Uninstall

Settings → Apps → Greyline Hub, or run `unins000.exe` in the install folder.

That removes the program, the logon task, the Startup shortcut, and the cache and logs under `%LOCALAPPDATA%\GreylineHub`. It clears the screen saver only when `SCRNSAVE.EXE` still points at this copy. It leaves `%APPDATA%\GreylineHub` in place, including `config.json`.

## Build

On a Windows machine with the .NET 8 SDK and [Inno Setup 6](https://jrsoftware.org/isinfo.php):

```powershell
cd C:\src\greyline-hub
powershell -ExecutionPolicy Bypass -File .\clients\windows\build.ps1 -Installer
```

The setup program is `clients\windows\dist\GreylineHub-<version>-win64.exe`. The script downloads the official embeddable CPython 3.12.10 zip, points `python312._pth` at `..\app`, unpacks the PyPI `tzdata` package next to the app (Windows has no IANA time zone files), publishes a self-contained `win-x64` `GreylineHub.exe`, and copies it to `GreylineHub.scr`.

GitHub Actions does the same on `windows-latest` and uploads the artifact `greyline-hub-windows`.

## Sign it later

The build is unsigned. SmartScreen will warn until you sign with an Authenticode certificate. After you have a `.pfx` (or the cert is in the store):

```bat
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /f your-cert.pfx /p YOUR-PASSWORD GreylineHub.exe GreylineHub.scr
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /f your-cert.pfx /p YOUR-PASSWORD GreylineHub-0.2.0-win64.exe
```

Sign the `.exe` and the `.scr` before Inno Setup packs them, then sign the setup program. Do not put the password or the `.pfx` in the repo. `/a` selects a cert from the current user's store instead of `/f` and `/p`.

## Not checked on a Windows desktop

This tree was written and unit-tested on Linux. The installer is compiled by GitHub Actions on `windows-latest`. Nobody here launched the `.scr` on a real desktop, so these are still unchecked: WebView2 on the secure desktop, multi-monitor blanking, the Task Scheduler task across a logoff, and SmartScreen.
