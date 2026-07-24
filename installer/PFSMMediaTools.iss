#define MyAppName "PFS-M-MEDIA TOOLS"
#define MyAppVersion "1.4.0"
#define MyAppPublisher "PFS-M-MEDIA TOOLS contributors"
#define MyAppExeName "PFS-M-MEDIA-TOOLS.exe"

[Setup]
AppId={{E2DD265B-5D32-49CA-B487-D95024A01D99}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\PFS-M-MEDIA TOOLS
DefaultGroupName=PFS-M-MEDIA TOOLS
DisableProgramGroupPage=yes
OutputDir=..\dist-installer
OutputBaseFilename=PFS-M-MEDIA-TOOLS-Setup-1.4.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "..\dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\NOTICE.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\PFS-M-MEDIA TOOLS"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\PFS-M-MEDIA TOOLS"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch PFS-M-MEDIA TOOLS"; Flags: nowait postinstall skipifsilent
