#define AppVersion "1.1.1"
[Setup]
AppId=AgentOpsLab.Desktop
AppName=AgentOps Lab
AppVersion={#AppVersion}
AppPublisher=CarlosCarballido
AppPublisherURL=https://github.com/CarlosCarballido/agentops-lab
DefaultDirName={localappdata}\Programs\AgentOps Lab
DefaultGroupName=AgentOps Lab
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=AgentOps-Lab-Setup-v{#AppVersion}
SetupIconFile=assets\agentops.ico
UninstallDisplayIcon={app}\AgentOps-Lab.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
AppMutex=Local\AgentOpsLabDesktop
VersionInfoVersion={#AppVersion}
DisableDirPage=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[CustomMessages]
en.CustomType=Custom installation
es.CustomType=Instalación personalizada
en.Demo=Offline Demo
es.Demo=Demostración sin conexión
en.Full=Full mode (uses Docker and Ollama)
es.Full=Modo completo (usa Docker y Ollama)
en.WebView=Microsoft Edge WebView2 Runtime is required. Open the official download page?
es.WebView=Se requiere Microsoft Edge WebView2 Runtime. ¿Abrir la página oficial de descarga?
en.WebViewMissing=Install WebView2 Runtime, then run Setup again.
es.WebViewMissing=Instala WebView2 Runtime y vuelve a ejecutar el instalador.
en.KeepData=Keep local AgentOps Lab data and settings?
es.KeepData=¿Conservar los datos y la configuración locales de AgentOps Lab?

[Types]
Name: "standard"; Description: "{cm:Full}"
Name: "demo"; Description: "{cm:Demo}"
Name: "custom"; Description: "{cm:CustomType}"; Flags: iscustom

[Components]
Name: "demo"; Description: "{cm:Demo}"; Types: standard demo custom; Flags: fixed
Name: "full"; Description: "{cm:Full}"; Types: standard

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[Files]
Source: "..\dist\AgentOps-Lab\*"; DestDir: "{app}"; Excludes: "_internal\stack\*,AgentOps-Lab-MCP.exe"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\AgentOps-Lab\_internal\stack\*"; DestDir: "{app}\_internal\stack"; Components: full; Flags: ignoreversion recursesubdirs createallsubdirs; Check: WizardIsComponentSelected('full')
Source: "..\dist\AgentOps-Lab\AgentOps-Lab-MCP.exe"; DestDir: "{app}"; Components: full; Flags: ignoreversion
Source: "INSTALL.md"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal\stack"; Check: not WizardIsComponentSelected('full')
Type: files; Name: "{app}\AgentOps-Lab-MCP.exe"; Check: not WizardIsComponentSelected('full')

[Icons]
Name: "{group}\AgentOps Lab"; Filename: "{app}\AgentOps-Lab.exe"
Name: "{userdesktop}\AgentOps Lab"; Filename: "{app}\AgentOps-Lab.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\AgentOps-Lab.exe"; Parameters: "--{language}"; Description: "{cm:LaunchProgram,AgentOps Lab}"; Flags: nowait postinstall skipifsilent

[Code]
const
  RuntimeKey = 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function HasRuntime(Root: Integer): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(Root, RuntimeKey, 'pv', Version) and
    (Version <> '') and (Version <> '0.0.0.0');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ErrorCode: Integer;
begin
  Result := '';
  if HasRuntime(HKLM32) or HasRuntime(HKCU) then
    Exit;
  if not WizardSilent and (MsgBox(CustomMessage('WebView'), mbConfirmation, MB_YESNO) = IDYES) then
    ShellExec('', 'https://developer.microsoft.com/microsoft-edge/webview2/',
      '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  Result := CustomMessage('WebViewMissing');
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and (not UninstallSilent) then
    if MsgBox(CustomMessage('KeepData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON1) = IDNO then
      DelTree(ExpandConstant('{localappdata}\AgentOpsLab'), True, True, True);
end;
