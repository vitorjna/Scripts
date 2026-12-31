# Teams Notify

This script (`teams_notify.py`) forwards app notifications to [Pushbullet](https://www.pushbullet.com/). By default it watches New Microsoft Teams, for example messages and incoming calls. It's useful when the Teams mobile app isn't available but you still want alerts on your phone.

New Teams draws its own popup window and does not write to the Windows notification store. For Teams, the script watches for popup windows from `ms-teams.exe` and reads the popup's text through UI Automation. For other apps, it reads the Windows notification database, as the original script did.

## Features

- **Teams by default**: Each Teams popup is pushed with its text, such as the message content.
- **Any app**: `--app` also takes a notification app ID substring for apps other than Teams, read from the Windows notification database.
- **Event-driven for Teams**: A window hook (`SetWinEventHook`) wakes the script when a popup appears, so there is no polling.
- **One dependency**: Uses `uiautomation` to read popup text.

## Prerequisites

- Windows 10/11 and Python 3.
- New Teams set to show **Windows notifications** (Teams → Settings → Notifications).
- Toasts must be raised, so Do Not Disturb / Focus can block them, and the PC must be unlocked with you logged in.
- A Pushbullet access token from <https://www.pushbullet.com/#settings/account>.

## Usage

Install the one dependency, then copy `.env.example` to `.env` and set your token:

```powershell
pip install uiautomation
Copy-Item .env.example .env   # then edit PUSHBULLET_TOKEN in .env
python teams_notify.py
```

Forward another app's notifications instead of Teams. Use a substring of the app ID shown in the `--dry-run` output:

```powershell
python teams_notify.py --app slack
```

Check what would be forwarded without pushing anything:

```powershell
python teams_notify.py --dry-run
```

The script also serves a small web UI at <http://127.0.0.1:8326>. It pauses and resumes sending without stopping the script, and shows a scrollable history of detected notifications, newest first, with whether each was sent. Sending is on when the script starts. The UI listens on localhost only.

To run it automatically at logon (hidden, via `pythonw.exe`), register a scheduled task for your user. No admin rights are needed:

```powershell
powershell -ExecutionPolicy Bypass -File register_task.ps1          # register and start
powershell -ExecutionPolicy Bypass -File register_task.ps1 -Remove  # unregister
```

The task (`TeamsNotify`) has no time limit and restarts up to 3 times if it fails. Re-run the script after moving the folder or changing your Python install.

## Options

| Option | Default | Description |
| --- | --- | --- |
| `--app` | `ms-teams` | For Teams (`ms-teams`), a substring of the executable name. For other apps, a substring of the notification app ID. Case-insensitive. |
| `--dry-run` | off | Print notifications instead of pushing them. |
| `--ui-port` | `8326` | Port for the local web UI on `127.0.0.1`. `0` disables it. |
| `PUSHBULLET_TOKEN` | — | Pushbullet access token, read from `.env` next to the script (falls back to the environment variable). Required unless `--dry-run` is used. |

## Limitations

- The popup check is a size and topmost heuristic, so each Teams popup is forwarded.
- Teams popup text is read from the UI Automation tree. Sender names did not appear in tests, so the push may show only the message text.
- The database path (non-Teams apps) checks about once per second. A toast shown and dismissed within that window is missed.
- The database path matches the notification app ID, not `ShellExperienceHost`.

## Project Structure

- `teams_notify.py`: The watcher/forwarder.
- `test_teams_notify.py`: Self-check for the toast parser, pause/history logic, and web UI endpoints. Run with `python test_teams_notify.py`.
- `.env.example`: Template for the `.env` file holding `PUSHBULLET_TOKEN`.
- `register_task.ps1`: Registers or removes the logon scheduled task.
