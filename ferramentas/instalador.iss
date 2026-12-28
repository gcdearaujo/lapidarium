; Instalador do Lapidarium (Inno Setup). Chamado pelo build.ps1, que informa a versão.
#define Raiz ".."
[Setup]
AppId={{7B0E3C52-6A0D-4B5B-9C1E-2F64D1A9E730}
AppName=Lapidarium
AppVersion={#Versao}
AppPublisher=gcdearaujo
AppPublisherURL=https://github.com/gcdearaujo/lapidarium
DefaultDirName={localappdata}\Programs\Lapidarium
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile={#Raiz}\LICENSE
SetupIconFile={#Raiz}\assets\lapidarium.ico
UninstallDisplayIcon={app}\Lapidarium.exe
UninstallDisplayName=Lapidarium
OutputDir={#Raiz}\dist
OutputBaseFilename=Lapidarium-{#Versao}-instalador
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
VersionInfoVersion={#Versao}

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "menuiniciar"; Description: "Criar atalho no menu Iniciar"; GroupDescription: "Atalhos:"
Name: "areadetrabalho"; Description: "Criar atalho na área de trabalho"; GroupDescription: "Atalhos:"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#Raiz}\dist\Lapidarium\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Lapidarium"; Filename: "{app}\Lapidarium.exe"; Tasks: menuiniciar
Name: "{autodesktop}\Lapidarium"; Filename: "{app}\Lapidarium.exe"; Tasks: areadetrabalho

[Run]
Filename: "{app}\Lapidarium.exe"; Description: "Abrir o Lapidarium"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(Passo: TUninstallStep);
var
  Dados: String;
begin
  Dados := ExpandConstant('{localappdata}\Lapidarium');
  if (Passo = usPostUninstall) and DirExists(Dados) and not UninstallSilent then
    if MsgBox('Deseja apagar também as configurações e a lista de recentes do Lapidarium?' + #13#10#13#10 +
              'Os documentos que você gerou serão mantidos em qualquer caso.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      DeleteFile(Dados + '\config.json');
      DeleteFile(Dados + '\recentes.json');
      DelTree(Dados + '\tessdata', True, True, True);
      RemoveDir(Dados);
    end;
end;
