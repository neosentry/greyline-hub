# Per-user logon task. No administrator rights. The task's process is pythonw,
# so Windows does not tear the server down when a helper script exits.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonw = Join-Path $root "python\pythonw.exe"
$app = Join-Path $root "app"
if (-not (Test-Path -LiteralPath $pythonw)) {
    throw "Embedded Python is missing: $pythonw"
}
$action = New-ScheduledTaskAction -Execute $pythonw -Argument "-m greyline_hub" -WorkingDirectory $app
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1)
$settings.ExecutionTimeLimit = "PT0S"
Register-ScheduledTask -TaskName "GreylineHub" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
