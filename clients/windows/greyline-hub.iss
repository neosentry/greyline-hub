; Per-user Greyline Hub setup. No administrator account.
; Build with clients\windows\build.ps1 -Installer

#ifndef MyAppVersion
  #define MyAppVersion "0.2.0"
#endif

#define MyAppName "Greyline Hub"

[Setup]
AppId={{7C4E9A21-6B0D-4F3E-A1C8-9D2E5B7A4F10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Greyline Hub
AppPublisherURL=https://github.com/neosentry/greyline-hub
AppSupportURL=https://github.com/neosentry/greyline-hub
DefaultDirName={localappdata}\GreylineHub
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=GreylineHub-{#MyAppVersion}-win64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UninstallDisplayIcon={app}\GreylineHub.exe
CloseApplications=yes
RestartApplications=no
AppMutex=Local\GreylineHubTray

[Tasks]
Name: screensaver; Description: "Use Greyline Hub as the screen saver for this account"; Flags: unchecked

[Files]
Source: "build\publish\GreylineHub.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\publish\GreylineHub.scr"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\python\*"; DestDir: "{app}\python"; Flags: recursesubdirs ignoreversion
Source: "build\app\*"; DestDir: "{app}\app"; Flags: recursesubdirs ignoreversion
Source: "register-logon.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "unregister-logon.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "activate-saver.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Greyline Hub"; Filename: "{app}\GreylineHub.exe"
Name: "{userstartup}\Greyline Hub"; Filename: "{app}\GreylineHub.exe"

[Registry]
; The full path is enough. The .scr does not have to sit in System32, which would need an administrator.
Root: HKCU; Subkey: "Control Panel\Desktop"; ValueType: string; ValueName: "SCRNSAVE.EXE"; ValueData: "{app}\GreylineHub.scr"; Tasks: screensaver
Root: HKCU; Subkey: "Control Panel\Desktop"; ValueType: string; ValueName: "ScreenSaveActive"; ValueData: "1"; Tasks: screensaver

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\register-logon.ps1"""; StatusMsg: "Scheduling Greyline Hub at logon..."; Flags: runhidden waituntilterminated
Filename: "schtasks.exe"; Parameters: "/Run /TN ""GreylineHub"""; StatusMsg: "Starting the server..."; Flags: runhidden
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\activate-saver.ps1"""; Tasks: screensaver; Flags: runhidden waituntilterminated
Filename: "{app}\GreylineHub.exe"; Description: "Start the Greyline Hub tray icon"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\unregister-logon.ps1"""; Flags: runhidden waituntilterminated; RunOnceId: "StopGreylineHub"

[UninstallDelete]
; Cache and logs live under the install folder. The account config in %APPDATA%\GreylineHub is not listed here.
Type: filesandordirs; Name: "{app}\state"
Type: filesandordirs; Name: "{app}\Logs"
Type: filesandordirs; Name: "{app}\WebView2"
Type: files; Name: "{app}\server.pid"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Current: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    if RegQueryStringValue(HKCU, 'Control Panel\Desktop', 'SCRNSAVE.EXE', Current) then
    begin
      if CompareText(Current, ExpandConstant('{app}\GreylineHub.scr')) = 0 then
      begin
        RegDeleteValue(HKCU, 'Control Panel\Desktop', 'SCRNSAVE.EXE');
        RegWriteStringValue(HKCU, 'Control Panel\Desktop', 'ScreenSaveActive', '0');
      end;
    end;
  end;
end;
