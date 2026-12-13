; Instalador de MiDeck (Inno Setup 6). Lo compila GitHub Actions: ver .github/workflows/construir.yml
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6F1B2C4E-7A3D-4E5B-9C21-5D8E0F3A9B11}
AppName=MiDeck
AppVersion={#Version}
AppVerName=MiDeck {#Version}
AppPublisher=MiDeck
DefaultDirName={localappdata}\Programs\MiDeck
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputBaseFilename=MiDeck-Setup
SetupIconFile=icono.ico
UninstallDisplayIcon={app}\MiDeck.exe
UninstallDisplayName=MiDeck
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
es.Inicio=Abrir MiDeck al encender el PC (recomendado)
en.Inicio=Start MiDeck when Windows starts (recommended)
es.Abrir=Abrir MiDeck ahora
en.Abrir=Open MiDeck now
es.Pasos=MiDeck - Primeros pasos
en.Pasos=MiDeck - Getting started

[Tasks]
Name: "inicio"; Description: "{cm:Inicio}"

[Files]
Source: "dist\MiDeck\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\MiDeck"; Filename: "{app}\MiDeck.exe"
Name: "{autoprograms}\{cm:Pasos}"; Filename: "http://localhost:8765/bienvenida"
Name: "{userstartup}\MiDeck"; Filename: "{app}\MiDeck.exe"; Tasks: inicio

[Run]
Filename: "{app}\MiDeck.exe"; Description: "{cm:Abrir}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im MiDeck.exe"; Flags: runhidden; RunOnceId: "CerrarMiDeck"
Filename: "{sys}\taskkill.exe"; Parameters: "/f /im adb.exe"; Flags: runhidden; RunOnceId: "CerrarAdb"

[UninstallDelete]
Type: files; Name: "{userappdata}\Microsoft\Windows\SendTo\MiDeck (tablet).lnk"

[Code]
// Antes de instalar o actualizar: cerrar MiDeck si esta abierto
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Codigo: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/f /im MiDeck.exe', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
  Sleep(800);
  Result := '';
end;
