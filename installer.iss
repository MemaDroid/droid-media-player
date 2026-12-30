; Droid Media Player — скрипт установщика Inno Setup 7
; Сборка: build_installer.bat или ISCC.exe installer.iss

#define MyAppName "Droid Media Player"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "MemaDroid"
#define MyAppURL "https://github.com/MemaDroid/droid-media-player"
#define MyAppExeName "Droid Media Player.exe"

[Setup]
AppId={{7E4B9C2A-1F6D-4A8E-B3C5-9D2E7F4A6B10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=installer
OutputBaseFilename=DroidMediaPlayer-Setup-{#MyAppVersion}
SetupIconFile=app.ico
WizardImageFile=installer_assets\wizard_large.bmp
WizardSmallImageFile=installer_assets\wizard_small.bmp
Compression=lzma2/ultra64
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes
VersionInfoVersion={#MyAppVersion}.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Setup

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
russian.VlcNotFound=Движок VLC не найден на этом компьютере.%n%n{#MyAppName} использует libvlc из VLC media player для воспроизведения. Без него плеер не запустится.%n%nОткрыть страницу загрузки VLC сейчас?
english.VlcNotFound=VLC engine was not found on this computer.%n%n{#MyAppName} uses libvlc from VLC media player for playback. The player will not start without it.%n%nOpen the VLC download page now?
russian.VlcTitle=Требуется VLC
english.VlcTitle=VLC required

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
function VlcInstalled: Boolean;
begin
  Result :=
    FileExists(ExpandConstant('{autopf}\VideoLAN\VLC\libvlc.dll')) or
    FileExists(ExpandConstant('{commonpf}\VideoLAN\VLC\libvlc.dll')) or
    FileExists(ExpandConstant('{commonpf32}\VideoLAN\VLC\libvlc.dll'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ErrorCode: Integer;
begin
  if (CurStep = ssPostInstall) and not VlcInstalled and not WizardSilent then
  begin
    if MsgBox(ExpandConstant('{cm:VlcNotFound}'), mbInformation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://www.videolan.org/vlc/', '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
  end;
end;
