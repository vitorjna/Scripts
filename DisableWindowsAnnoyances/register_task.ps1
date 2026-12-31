<#
.SYNOPSIS
Registers (or removes with -Remove) a logon scheduled task that runs DisableWindowsAnnoyances.ps1 every few minutes, hidden.
Run from an elevated PowerShell: the task runs with highest privileges because the script writes to HKLM.
#>
param(
    [switch]$Remove,
    [int]$IntervalMinutes = 5
)

$TaskName = 'DisableWindowsAnnoyances'

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    "Removed scheduled task '$TaskName'."
    return
}

$powershell = (Get-Command powershell.exe -ErrorAction Stop).Source
$conhost = (Get-Command conhost.exe -ErrorAction Stop).Source
$script = Join-Path $PSScriptRoot 'DisableWindowsAnnoyances.ps1'
$user = "$env:USERDOMAIN\$env:USERNAME"

# conhost --headless hosts the console app without a visible window, so nothing flashes on each run.
$action = New-ScheduledTaskAction -Execute $conhost -Argument "--headless `"$powershell`" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$script`"" -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
# A logon trigger has no repeat setting of its own, so copy the repetition from a Once trigger. No duration means repeat indefinitely.
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At '00:00' -RepetitionInterval (New-TimeSpan -Minutes $IntervalMinutes)).Repetition
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
Start-ScheduledTask -TaskName $TaskName
"Registered and started scheduled task '$TaskName' every $IntervalMinutes minute(s) ($conhost --headless `"$powershell`" -File `"$script`")."
