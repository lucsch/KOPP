; Inno Setup script for the Windows installer.
; Packages the Nuitka output (bin\nuitka\KOPP.dist), see .github/workflows/windows_deploy.yml
; Usage: ISCC.exe /DAppVersion=1.3.72 /DCommitNumber=72 install\kopp.iss

#ifndef AppVersion
  #error AppVersion is not defined, use /DAppVersion=x.y.z
#endif
#ifndef CommitNumber
  #error CommitNumber is not defined, use /DCommitNumber=z
#endif

[Setup]
; AppId identifies the application for upgrades and uninstall: never change it.
AppId={{1A2859FC-45B2-49AD-9435-CAE48C0006DD}
AppName=KOPP
AppVersion={#AppVersion}
AppPublisher=Lucien SCHREIBER
AppPublisherURL=https://github.com/lucsch/KOPP
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\KOPP
DisableProgramGroupPage=yes
; Per-user install by default (no administrator rights), all users on request.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=..\art\kopp_icon.ico
UninstallDisplayIcon={app}\KOPP.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=..\artifacts
OutputBaseFilename=kopp-windows-setup_{#CommitNumber}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\bin\nuitka\KOPP.dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\KOPP"; Filename: "{app}\KOPP.exe"
Name: "{autodesktop}\KOPP"; Filename: "{app}\KOPP.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\KOPP.exe"; Description: "{cm:LaunchProgram,KOPP}"; Flags: nowait postinstall skipifsilent
