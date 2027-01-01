; Inno Setup, started by build.py with /DVersion, /DProgram (packaged program), /DRoot (repository) and /DOut (output folder).
[Setup]
; the AppId never changes: with it a newer version replaces the older one
AppId={{7E0B6C52-5B0E-4C0B-9C0D-3B8F5B1C7A21}
AppName=RafiStruct
AppVersion={#Version}
AppPublisher=RafiStruct Software
AppPublisherURL=https://github.com/Kysuchoicode/rafistruct
DefaultDirName={autopf}\RafiStruct
DefaultGroupName=RafiStruct
DisableProgramGroupPage=yes
; for one user, without administrator rights
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
; Windows 10 version 1809, as Qt 6
MinVersion=10.0.17763
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile={#Root}\LICENSE
SetupIconFile={#Root}\src\rafistruct\gui\logo\rafistruct.ico
UninstallDisplayIcon={app}\RafiStruct.exe
Compression=lzma2
SolidCompression=yes
ChangesAssociations=yes
OutputDir={#Out}
OutputBaseFilename=rafistruct-{#Version}-setup

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
Name: associate; Description: "Open model files (.scm) with RafiStruct"; Flags: unchecked

; files of an older version that the new one does not have must not stay
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Program}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\RafiStruct"; Filename: "{app}\RafiStruct.exe"
Name: "{group}\RafiStruct example models"; Filename: "{app}\examples"
Name: "{autodesktop}\RafiStruct"; Filename: "{app}\RafiStruct.exe"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.scm\OpenWithProgids"; ValueType: string; ValueName: "RafiStruct.Model"; Flags: uninsdeletevalue; Tasks: associate
Root: HKA; Subkey: "Software\Classes\.scm"; ValueType: string; ValueData: "RafiStruct.Model"; Flags: uninsdeletevalue; Tasks: associate
Root: HKA; Subkey: "Software\Classes\RafiStruct.Model"; ValueType: string; ValueData: "RafiStruct model"; Flags: uninsdeletekey; Tasks: associate
Root: HKA; Subkey: "Software\Classes\RafiStruct.Model\shell\open\command"; ValueType: string; ValueData: """{app}\RafiStruct.exe"" ""%1"""; Tasks: associate

[Run]
Filename: "{app}\RafiStruct.exe"; Description: "Start RafiStruct"; Flags: postinstall nowait skipifsilent
