#ifndef AppVersion
#define AppVersion "2.0.0-alpha.1"
#endif
[Setup]
AppId={{83B9AB2A-128B-4E2B-A2E8-F7261063BD71}
AppName=ITACHI
AppVersion={#AppVersion}
AppPublisher=A. Bhanu Prakash
AppPublisherURL=https://github.com/530bhanuprakash-lgtm/ITACHI-AI
VersionInfoCompany=A. Bhanu Prakash
VersionInfoDescription=ITACHI Setup by A. Bhanu Prakash
DefaultDirName={localappdata}\Programs\ITACHI
DefaultGroupName=ITACHI
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
OutputDir=..\EXE\Setup
OutputBaseFilename=ITACHI-Setup
SetupIconFile=..\native\assets\itachi.ico
UninstallDisplayIcon={app}\ITACHI.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=no
CloseApplications=yes
RestartApplications=no
VersionInfoVersion={#NumericVersion}
UninstallDisplayName=ITACHI
[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: checkedonce
[Files]
Source: "..\build\CloseItachi.exe"; Flags: dontcopy
Source: "..\EXE\Portable\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{userprograms}\ITACHI Settings"; Filename: "{app}\OpenSettings.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\ITACHI Settings"; Filename: "{app}\OpenSettings.exe"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{group}\ITACHI"; Filename: "{app}\ITACHI.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\ITACHI"; Filename: "{app}\ITACHI.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\ITACHI.exe"; Description: "Launch ITACHI"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  Shell, Shortcut: Variant;
  Link: String;
begin
  if CurStep <> ssPostInstall then Exit;
  if WizardIsTaskSelected('desktopicon') then
    Link := ExpandConstant('{autodesktop}\ITACHI Settings.lnk')
  else
    Link := ExpandConstant('{userprograms}\ITACHI Settings.lnk');
  try
    Shell := CreateOleObject('WScript.Shell');
    Shortcut := Shell.CreateShortcut(Link);
    Shortcut.Hotkey := 'CTRL+ALT+Z';
    Shortcut.Save;
  except
    Log('Windows shortcut unavailable: ' + GetExceptionMessage);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
  if not DirExists(ExpandConstant('{app}\app')) then Exit;
  ExtractTemporaryFile('CloseItachi.exe');
  if not Exec(ExpandConstant('{tmp}\CloseItachi.exe'), '"' + ExpandConstant('{app}') + '"',
      '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
    Result := 'ITACHI is still running. Quit ITACHI from its tray menu and retry. If it is unresponsive, restart Windows and run Setup before opening ITACHI.'
  else
    Log('ITACHI shutdown check passed');
end;
