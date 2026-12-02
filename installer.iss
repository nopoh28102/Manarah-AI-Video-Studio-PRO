[Setup]
AppName=Manarah AI Video Studio PRO
AppVersion=0.4.0
AppId=ManarahStudioPRO
DefaultDirName={localappdata}\Programs\ManarahStudio
DefaultGroupName=Manarah Studio
PrivilegesRequired=lowest
OutputDir=release
OutputBaseFilename=ManarahStudio-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\ManarahStudio.exe
[Files]
Source: "dist\ManarahStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Manarah Studio PRO"; Filename: "{app}\ManarahStudio.exe"
Name: "{autodesktop}\Manarah Studio PRO"; Filename: "{app}\ManarahStudio.exe"; Tasks: desktopicon
[Tasks]
Name: desktopicon; Description: "Create desktop shortcut"; Flags: unchecked
[Run]
Filename: "{app}\ManarahStudio.exe"; Description: "Launch Manarah Studio"; Flags: nowait postinstall skipifsilent
