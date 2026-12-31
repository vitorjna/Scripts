<#
.SYNOPSIS
Applies Windows annoyance tweaks. Intended to be run repeatedly by a scheduled task.
Writes to HKLM, so the process must be elevated.
#>

$ErrorActionPreference = 'Stop'

function Set-RegistryDword {
    param([string]$Path, [string]$Name, [int]$Value)
    New-ItemProperty -Path $Path -Name $Name -PropertyType DWord -Value $Value -Force | Out-Null
}

$policiesSystem = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System'

# UAC: never prompt for administrator consent and do not switch to the secure desktop.
Set-RegistryDword -Path $policiesSystem -Name 'ConsentPromptBehaviorAdmin' -Value 0
Set-RegistryDword -Path $policiesSystem -Name 'PromptOnSecureDesktop' -Value 0

Add-Type -Namespace Win32 -Name Native -MemberDefinition @'
[DllImport("user32.dll", SetLastError = true)]
public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, string pvParam, uint fWinIni);
[DllImport("user32.dll", SetLastError = true)]
public static extern bool SetSysColors(int cElements, int[] lpaElements, int[] lpaRgbValues);
'@

# Plain black desktop: no wallpaper, desktop background colour 0 0 0. Applied to the current user (HKCU).
New-ItemProperty -Path 'HKCU:\Control Panel\Desktop' -Name 'Wallpaper' -PropertyType String -Value '' -Force | Out-Null
New-ItemProperty -Path 'HKCU:\Control Panel\Colors' -Name 'Background' -PropertyType String -Value '0 0 0' -Force | Out-Null
# BackgroundType 1 = Solid color (Settings > Personalization > Background). Slideshow (2) otherwise overrides the wallpaper value.
New-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Wallpapers' -Name 'BackgroundType' -PropertyType DWord -Value 1 -Force | Out-Null
# SPI_SETDESKWALLPAPER with NULL removes the wallpaper; SPIF_UPDATEINIFILE | SPIF_SENDCHANGE = 3.
if (-not [Win32.Native]::SystemParametersInfo(20, 0, $null, 3)) { throw 'Removing the wallpaper failed.' }
# COLOR_DESKTOP = 1.
if (-not [Win32.Native]::SetSysColors(1, [int[]]@(1), [int[]]@(0))) { throw 'Setting the desktop colour failed.' }

# Add further tweaks below, one call per setting.
