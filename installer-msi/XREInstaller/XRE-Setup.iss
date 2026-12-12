
#define MyAppName "XRE"
#define MyAppVersion "1.0.0"
#define MyPublisher "Nexvions"

[Setup]
AppId={{A71F5D93-7B21-4C80-9E12-5F73D6B124A9}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyPublisher}

DefaultDirName={localappdata}\Programs\Nexvions\XRE
DefaultGroupName=Nexvions

PrivilegesRequired=lowest
WizardStyle=modern
DisableProgramGroupPage=yes

SetupIconFile=..\..\.assests\XRE.ico
UninstallDisplayIcon={app}\XRE.exe

OutputDir=Output
OutputBaseFilename=XRE-Setup

Compression=lzma2
SolidCompression=yes
SetupLogging=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
; Copy the complete PyInstaller application
Source: "..\..\.dist\XRE\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\..\.env"; DestDir: "{app}"; Flags: ignoreversion onlyifdoesntexist

; Copy the custom application icon
Source: "..\..\.assests\XRE.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start Menu shortcut
Name: "{autoprograms}\Nexvions\XRE"; Filename: "{app}\XRE.exe"; IconFilename: "{app}\XRE.ico"

; Desktop shortcut
Name: "{autodesktop}\XRE"; Filename: "{app}\XRE.exe"; IconFilename: "{app}\XRE.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\XRE.exe"; Description: "Launch XRE"; Flags: postinstall nowait skipifsilent
