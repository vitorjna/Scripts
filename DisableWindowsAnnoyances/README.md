# Disable Windows Annoyances

This script (`DisableWindowsAnnoyances.ps1`) is a PowerShell tool that applies Windows settings which cause prompts or interruptions, and sets the desktop to a plain black background. It is meant to be run repeatedly by a scheduled task, so the settings stay applied even if Windows or an installer resets them. It currently disables UAC prompts for administrators and the secure desktop switch, and removes the wallpaper in favour of a black desktop colour.

## Features

- Sets `ConsentPromptBehaviorAdmin` to `0` (no consent prompt for administrators).
- Sets `PromptOnSecureDesktop` to `0` (no switch to the secure desktop when prompting).
- Removes the desktop wallpaper and sets the desktop background colour to black (`0 0 0`), applied immediately without logging off.
- Each setting is one call, so more tweaks can be appended to the same file.

## Prerequisites & Dependencies

- Windows PowerShell 5.1 or PowerShell 7 on Windows.
- Must run elevated, because the UAC values are written under `HKLM`.
- The wallpaper and colour settings are written under `HKCU`, so they apply to the user the task runs as.
- No external modules.

## Usage & Examples

Run once from an elevated PowerShell to test:

```powershell
.\DisableWindowsAnnoyances.ps1
```

To register the scheduled task, run this from an elevated PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File register_task.ps1                    # register and start (every 5 minutes)
powershell -ExecutionPolicy Bypass -File register_task.ps1 -IntervalMinutes 10 # custom interval
powershell -ExecutionPolicy Bypass -File register_task.ps1 -Remove            # unregister
```

The task (`DisableWindowsAnnoyances`) runs at logon with **highest privileges**, repeats every 5 minutes indefinitely, and has a 1-minute time limit. Each run goes through `conhost.exe --headless`, so no PowerShell window appears.

If the script is not elevated, it exits with the registry error `Requested registry access is not allowed.`, and Task Scheduler shows the run as failed.

## Configuration / Options

The script takes no parameters. To change a value, edit the `Set-RegistryDword` call:

| Setting | Registry value | Current value |
|---|---|---|
| `ConsentPromptBehaviorAdmin` | DWORD under `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System` | `0` |
| `PromptOnSecureDesktop` | DWORD under `HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System` | `0` |
| Wallpaper | `Wallpaper` string under `HKCU:\Control Panel\Desktop` | empty (none) |
| Desktop colour | `Background` string under `HKCU:\Control Panel\Colors` | `0 0 0` (black) |

## Project Structure

- `DisableWindowsAnnoyances.ps1`: the script; add new tweaks at the bottom.
- `register_task.ps1`: Registers or removes the scheduled task.
- `README.md`: this file.
