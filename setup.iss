; Inno Setup script. Built by .github/workflows/build.yml
#ifndef AppVer
  #define AppVer "0.0.0"
#endif

[Setup]
AppId={{6E0C5B0B-3F0B-4B1C-9C53-2A7F0D5E2026}
AppName=New Year's Tree
AppVersion={#AppVer}
AppPublisher=Sema Sert
AppCopyright=Copyright (c) 2026 Sema Sert
VersionInfoVersion={#AppVer}
VersionInfoDescription=New Year's Tree for Desktops Setup
AppPublisherURL=https://github.com/semasertt/new-years-tree-for-desktops
DefaultDirName={autopf}\NewYearsTree
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
Compression=lzma2/max
SolidCompression=yes
OutputDir=.
OutputBaseFilename=NewYearsTree-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\NewYearsTree.exe
WizardStyle=modern

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\NewYearsTree\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\New Year's Tree"; Filename: "{app}\NewYearsTree.exe"
Name: "{autodesktop}\New Year's Tree"; Filename: "{app}\NewYearsTree.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NewYearsTree.exe"; Description: "{cm:LaunchProgram,New Year's Tree}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{app}\NewYearsTree.exe"; Parameters: "--quit"; RunOnceId: "StopTree"

[UninstallDelete]
Type: filesandordirs; Name: "{userappdata}\NewYearsTree"
