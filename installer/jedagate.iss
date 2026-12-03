#define MyAppName "JedaGate"
#define MyAppVersion "0.1.5"
#define MyAppExeName "JedaGate.exe"

[Setup]
AppId={{8F6E2C41-7C9B-4B9E-9A55-2D1F7E3D9A10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
; Install per-user agar config.json di folder .exe bisa ditulis tanpa hak Admin
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=JedaGate-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\JedaGate\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ConfigPath: string;
begin
  if CurStep = ssInstall then
  begin
    ConfigPath := ExpandConstant('{app}\config.json');
    if FileExists(ConfigPath) and not WizardSilent then
    begin
      if MsgBox(
        'An existing configuration file (config.json) was found.' + #13#10 +
        'Do you want to reset and overwrite it? Click No to keep your current settings.',
        mbConfirmation,
        MB_YESNO or MB_DEFBUTTON2
      ) = IDYES then
      begin
        DeleteFile(ConfigPath);
      end;
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ConfigPath: string;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    ConfigPath := ExpandConstant('{app}\config.json');
    if FileExists(ConfigPath) and not UninstallSilent then
    begin
      if MsgBox(
        'Do you also want to delete JedaGate app data (config.json)?',
        mbConfirmation,
        MB_YESNO or MB_DEFBUTTON2
      ) = IDYES then
      begin
        DeleteFile(ConfigPath);
        RemoveDir(ExpandConstant('{app}'));
      end;
    end;
  end;
end;

