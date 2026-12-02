; Inno Setup 6 script for the PDF Tools Windows installer.
;
; Build from the repository root after PyInstaller has produced "dist\PDF Tools".
; The version comes from pdftools.__version__; build-installer.ps1 passes it:
;
;   ISCC.exe /DAppVersion=1.0.0 packaging\windows\PDFTools.iss
;
#ifndef AppVersion
  #error Compile with /DAppVersion=<version>; packaging\windows\build-installer.ps1 does this for you.
#endif

#define AppName "PDF Tools"
#define AppPublisher "PDF Tools contributors"
#define AppExeName "PDF Tools.exe"

[Setup]
; A stable AppId keeps upgrades and uninstall entries working across versions.
AppId={{6E1C7A54-9D42-4F3B-8B5E-2A7C0D9E4F11}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/Pablo1901/pdftools
AppSupportURL=https://github.com/Pablo1901/pdftools/issues
AppUpdatesURL=https://github.com/Pablo1901/pdftools/releases
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Per-user install by default: no administrator rights and no UAC prompt.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\dist
OutputBaseFilename=PDFTools-Setup-{#AppVersion}
SetupIconFile=..\..\pdftools\assets\app_icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
LicenseFile=..\..\LICENSE
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#AppVersion}.0
VersionInfoCompany={#AppPublisher}
VersionInfoDescription={#AppName} Setup
VersionInfoProductName={#AppName}
VersionInfoProductVersion={#AppVersion}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "openwith"; Description: "Add PDF Tools to the ""Open with"" menu for PDF files"; GroupDescription: "Integration:"; Flags: unchecked

[Files]
Source: "..\..\dist\PDF Tools\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Registry]
; Optional, non-default "Open with" entry for PDFs (the openwith task). This
; never changes the user's default PDF application. HKA is HKCU for the
; per-user install and HKLM only when the user chooses an all-users install.
Root: HKA; Subkey: "Software\Classes\PDFTools.Document"; ValueType: string; ValueName: ""; ValueData: "PDF Tools document"; Flags: uninsdeletekey; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\PDFTools.Document\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExeName},0"; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\PDFTools.Document\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" ""%1"""; Tasks: openwith
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "PDFTools.Document"; ValueData: ""; Flags: uninsdeletevalue; Tasks: openwith
