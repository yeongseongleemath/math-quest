# Registers Windows Task Scheduler jobs for this machine.
#   GaussTelegramBot : runs scripts\telegram_bot.py with py at logon (and at boot when run as admin)
#   ObunMathDaily    : runs scripts\run_daily.bat every day at 05:00
# Usage: powershell -ExecutionPolicy Bypass -File scripts\register_tasks.ps1
$ErrorActionPreference = 'Stop'

$root    = Split-Path -Parent $PSScriptRoot
$scripts = Join-Path $root 'scripts'
$bot     = Join-Path $scripts 'telegram_bot.py'
$daily   = Join-Path $scripts 'run_daily.bat'
$user    = "$env:USERDOMAIN\$env:USERNAME"

foreach ($f in @($bot, $daily)) {
    if (-not (Test-Path $f)) { throw "Missing file: $f" }
}

$py = (Get-Command py -ErrorAction Stop).Source
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)

# IgnoreNew = never start a second instance while one is running.
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)

# 1. GaussTelegramBot
$botTriggers = @(New-ScheduledTaskTrigger -AtLogOn -User $user)
if ($isAdmin) { $botTriggers += New-ScheduledTaskTrigger -AtStartup }
$botAction = New-ScheduledTaskAction -Execute $py -Argument "`"$bot`"" -WorkingDirectory $scripts
Register-ScheduledTask -TaskName 'GaussTelegramBot' -Action $botAction -Trigger $botTriggers `
    -Settings $settings -Force | Out-Null

# 2. ObunMathDaily
$dailyAction  = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument "/c `"$daily`"" -WorkingDirectory $scripts
$dailyTrigger = New-ScheduledTaskTrigger -Daily -At '05:00'
Register-ScheduledTask -TaskName 'ObunMathDaily' -Action $dailyAction -Trigger $dailyTrigger `
    -Settings $settings -Force | Out-Null

if (-not $isAdmin) { Write-Warning 'Not elevated: GaussTelegramBot registered with logon trigger only (boot trigger needs admin).' }

Get-ScheduledTask -TaskName 'GaussTelegramBot','ObunMathDaily','BackupToExternalDrive' -ErrorAction SilentlyContinue |
    Select-Object TaskName, State
