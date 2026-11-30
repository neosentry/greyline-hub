# Tell the running session that the screen saver registry values changed.
$ErrorActionPreference = "Stop"
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class GreylineSaverNotify {
  [DllImport("user32.dll", SetLastError = true)]
  public static extern bool SystemParametersInfo(uint action, uint param, IntPtr value, uint winIni);
}
"@
# SPI_SETSCREENSAVEACTIVE = 0x0011. SPIF_UPDATEINIFILE | SPIF_SENDCHANGE = 3.
[GreylineSaverNotify]::SystemParametersInfo(0x0011, 1, [IntPtr]::Zero, 3) | Out-Null
