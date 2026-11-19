[Setup]
AppId={{C3196058-6B78-4D78-819A-ED94CFE35D0F}
AppName=BetaMask
AppVersion=0.1.0
AppPublisher=BetaMask
DefaultDirName={localappdata}\Programs\BetaMask
DefaultGroupName=BetaMask
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\artifacts
OutputBaseFilename=BetaMask-0.1.0-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\BetaMask.exe
LicenseFile=..\LICENSE
InfoAfterFile=..\README.md
DisableProgramGroupPage=yes
SetupLogging=yes

[Files]
Source: "..\dist\BetaMask\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\BetaMask"; Filename: "{app}\BetaMask.exe"
Name: "{autodesktop}\BetaMask"; Filename: "{app}\BetaMask.exe"

[Run]
Filename: "{app}\BetaMask.exe"; Description: "Open BetaMask"; Flags: nowait postinstall skipifsilent
