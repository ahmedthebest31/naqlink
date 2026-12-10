#define MyAppName "Naqlink"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Ahmed Samy Elkhouly"
#define MyAppPublisherEmail "ahmedthebest31@gmail.com"
#define MyAppURL "https://ahmedthebest31.github.io/naqlink/"
#define MyAppSourceURL "https://github.com/ahmedthebest31/naqlink"
#define MyAppExeName "naqlink.exe"
; Passed by the release workflow: x64 or arm64.
#ifndef MyArch
#define MyArch "x64"
#endif

[Setup]
UsePreviousAppDir=yes
AppId={{0DD2ED7A-E2A8-4E52-A10F-01E89B60D970}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppContact={#MyAppPublisherEmail}
AppUpdatesURL={#MyAppURL}
AppComments={#MyAppSourceURL}

DefaultDirName={localappdata}\{#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}

ArchitecturesAllowed={#MyArch}
ArchitecturesInstallIn64BitMode={#MyArch}

DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline

VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Share files over your local network.
VersionInfoVersion={#MyAppVersion}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoProductName={#MyAppName}
VersionInfoCopyright=Copyright (c) 2026 Ahmed Samy Elkhouly

OutputDir=output
OutputBaseFilename=naqlink-windows-{#MyArch}-setup
SetupIconFile=assets\icon_64.ico
SolidCompression=yes
WizardStyle=modern dynamic
LicenseFile=LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"
Name: "finnish"; MessagesFile: "compiler:Languages\Finnish.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; The build is a folder now, so the whole folder is installed, not one file.
Source: "dist\naqlink\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
