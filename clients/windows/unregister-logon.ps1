# Stop the per-user server task. Leaves %APPDATA%\GreylineHub alone.
$ErrorActionPreference = "Continue"
Stop-ScheduledTask -TaskName "GreylineHub" -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "GreylineHub" -Confirm:$false -ErrorAction SilentlyContinue
