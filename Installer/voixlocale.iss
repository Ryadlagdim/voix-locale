; Script Inno Setup : produit VoixLocale-Setup.exe (a compiler sur Windows)
#define AppName "VoixLocale"
#define AppVersion "0.1"
[Setup]
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=Output
OutputBaseFilename=VoixLocale-Setup
Compression=lzma2/max
SolidCompression=yes
PrivilegesRequired=lowest
SetupIconFile=..\voixlocale.ico

[Files]
Source: "..\dist\VoixLocale\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\VoixLocale.exe"; IconFilename: "{app}\VoixLocale.exe"
Name: "{group}\{#AppName}"; Filename: "{app}\VoixLocale.exe"

[Run]
Filename: "{app}\VoixLocale.exe"; Description: "Lancer {#AppName}"; Flags: nowait postinstall skipifsilent
