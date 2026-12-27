; Vitralis's Windows installer (Inno Setup 6). build-installer.ps1 compiles it and passes:
;   /DAppVersion=1.4.0  /DAppBinary=<the portable exe>  /DIconFile=<.ico>  /DLicenseFile=<LICENSE>  /DDistDir=<dist>
; The installer test also passes /DAppId, /DAppName, /DAppKey and /DAppMutex of its own, so it can run beside a
; real installation without touching it.
; It installs for all users, in Program Files, with administrator rights. The dialog, or /CURRENTUSER, installs
; for this user alone instead, in %LOCALAPPDATA%\Programs\Vitralis. An update keeps the mode and folder a copy
; has. The installed exe is the portable one, renamed. Settings, drawings and the licence live in
; %APPDATA%\Vitralis and are kept on uninstall, so a reinstall needs no new key.
; It speaks every language Vitralis does, and saves the one picked (Software\Vitralis, Language, for the user or
; for all of them) so Vitralis starts in it until another is picked in Settings (vitralis.installed). Galician and Chinese come
; from languages\: Inno Setup ships Galician only as unofficial, and some builds lack Chinese; the
; reintegrated Galician is Vitralis's own.

#ifndef AppVersion
  #error AppVersion is required: build with packaging/windows/build-installer.ps1
#endif
#ifndef AppBinary
  #error AppBinary is required
#endif
#ifndef DistDir
  #error DistDir is required
#endif
; never change it: Windows would take a new one for another app (vitralis.installed.INSTALLER_GUID)
#ifndef AppId
  #define AppId "{{AB080C02-6AA8-4842-973A-AA93F9C4E128}"
#endif
#ifndef AppName
  #define AppName "Vitralis"
#endif
#ifndef AppKey
  #define AppKey "Software\Vitralis"
#endif
; held by Vitralis while it runs (vitralis.single_instance.RUNNING_MUTEX)
#ifndef AppMutex
  #define AppMutex "VitralisRunning"
#endif
; the second is seen from every session, so it also finds a Vitralis open in another person's
; (vitralis.single_instance.mark_for_everyone)
#define RunningMarks AppMutex + ",Global\" + AppMutex
#define AppExe "vitralis.exe"
; what Windows starts when a user signs in (vitralis.installed.RUN_KEY)
#define RunKey "Software\Microsoft\Windows\CurrentVersion\Run"

[Setup]
AppId={#AppId}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Breren
AppPublisherURL=https://github.com/Ran-n/vitralis
AppSupportURL=https://github.com/Ran-n/vitralis/issues
AppUpdatesURL=https://github.com/Ran-n/vitralis/releases
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}
VersionInfoDescription={#AppName} installer
; For all users, and the dialog says so first. "dialog" has to stay: without it Setup ignores
; UsePreviousPrivileges, which keeps an existing installation in its own mode and folder, and a newer setup run
; over a copy for one user would add a second copy, for all users.
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
UsePreviousPrivileges=yes
; the one per-user folder used below, {userstartup}, is only used when installing for one user
UsedUserAreasWarning=no
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
MinVersion=10.0.17763
LicenseFile={#LicenseFile}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
OutputDir={#DistDir}
OutputBaseFilename=vitralis-{#AppVersion}-windows-x86_64-setup
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
; always: Windows has no locale for Galego reintegrado, so it can only be picked here
ShowLanguageDialog=yes

[Languages]
; Galego before Galego reintegrado: both are Windows's Galician ($0456), and detection takes the first
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "gl"; MessagesFile: "languages\Galician.isl"
Name: "glr"; MessagesFile: "languages\GalicianReintegrated.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "pt"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "zh"; MessagesFile: "languages\ChineseSimplified.isl"
Name: "ja"; MessagesFile: "compiler:Languages\Japanese.isl"

[CustomMessages]
en.StartWithWindows=Start Vitralis when I sign in to Windows
gl.StartWithWindows=Iniciar Vitralis ao iniciar sesión en Windows
glr.StartWithWindows=Iniciar Vitralis ao iniciar sessom em Windows
es.StartWithWindows=Iniciar Vitralis al iniciar sesión en Windows
pt.StartWithWindows=Iniciar o Vitralis ao entrar no Windows
fr.StartWithWindows=Lancer Vitralis à l'ouverture de la session Windows
de.StartWithWindows=Vitralis bei der Windows-Anmeldung starten
zh.StartWithWindows=登录 Windows 时启动 Vitralis
ja.StartWithWindows=Windows へのサインイン時に Vitralis を起動する
; the language as Vitralis's Settings names it (vitralis.languages.LANGUAGES)
en.AppLanguage=English
gl.AppLanguage=Galego
glr.AppLanguage=Galego reintegrado
es.AppLanguage=Español
pt.AppLanguage=Português
fr.AppLanguage=Français
de.AppLanguage=Deutsch
zh.AppLanguage=中文
ja.AppLanguage=日本語

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startup"; Description: "{cm:StartWithWindows}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#AppBinary}"; DestDir: "{app}"; DestName: "{#AppExe}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "ran.vitralis"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "ran.vitralis"; Tasks: desktopicon
; starting with Windows is one user's choice, so an installation for all users leaves it to the [Run] section
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: startup; Check: not IsAdminInstallMode

[Registry]
Root: HKA; Subkey: "{#AppKey}"; ValueType: string; ValueName: "Language"; ValueData: "{cm:AppLanguage}"; Flags: uninsdeletekey

[Run]
; Vitralis itself is never run from here directly: its exe unpacks into a folder the user's other programs can write
; to, so it must not run with Setup's rights.
; as the user who started Setup, never the administrator who approved it: this is that user's own entry
Filename: "{sys}\reg.exe"; Parameters: "add ""HKCU\{#RunKey}"" /v ""{#AppName}"" /t REG_SZ /d ""\""{app}\{#AppExe}\"""" /f"; Flags: runasoriginaluser runhidden; Tasks: startup; Check: IsAdminInstallMode and not IsUpdate
; through Explorer, which opens it as the user even when Setup was itself started as an administrator
Filename: "{win}\explorer.exe"; Parameters: """{app}\{#AppExe}"""; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent runasoriginaluser

[UninstallDelete]
; left by the in-app updater: the previous exe until the next start, its write probe, and in Program Files the log and
; the sign of this setup's run (see [Code])
Type: files; Name: "{app}\{#AppExe}.old"
Type: files; Name: "{app}\.vitralis-update-test"
Type: files; Name: "{app}\vitralis-update.log"
Type: files; Name: "{app}\vitralis-update-*.ready"

[Code]
// A copy for all users updates by running this setup (vitralis.updates.setup), with the switches
//   /DIR=<the folder it is in>  /UPDATE=<a number>  /REOPENFOR=<the account Vitralis runs as>
// Vitralis keeps the setup file locked until {app}\vitralis-update-<number>.ready appears, then quits.
const
  QuitSeconds = 60;

function UpdateNumber(): Integer;
begin
  Result := StrToIntDef(ExpandConstant('{param:UPDATE|0}'), 0);
end;

function IsUpdate(): Boolean;
begin
  Result := UpdateNumber() > 0;
end;

function ReadyFile(): String;
begin
  Result := AddBackslash(ExpandConstant('{param:DIR|}')) + 'vitralis-update-' + IntToStr(UpdateNumber()) + '.ready';
end;

// Setup has read its own file by now, and holds the hash of everything it will unpack from it.
function InitializeSetup(): Boolean;
begin
  Result := True;
  if IsUpdate() then
  begin
    Result := SaveStringToFile(ReadyFile(), '', False);
    if not Result then
      Log('Could not write ' + ReadyFile());
  end;
end;

function CanReplace(const Path: String): Boolean;
var
  Stream: TFileStream;
begin
  Result := True;
  if not FileExists(Path) then
    Exit;
  try
    Stream := TFileStream.Create(Path, fmOpenReadWrite or fmShareExclusive);
    Stream.Free;
  except
    Result := False;
  end;
end;

// In an update, Vitralis is quitting by itself: wait for it, and for its exe, which is in use a moment longer.
// Past the wait Setup stops, with nothing changed.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Waited: Integer;
begin
  Result := '';
  if not IsUpdate() then
    Exit;
  Waited := 0;
  while CheckForMutexes('{#RunningMarks}') or not CanReplace(ExpandConstant('{app}\{#AppExe}')) do
  begin
    if Waited >= QuitSeconds * 4 then
    begin
      Result := '{#AppName} did not close within ' + IntToStr(QuitSeconds) + ' seconds.';
      Exit;
    end;
    Sleep(250);
    Waited := Waited + 1;
  end;
end;

// After an update, finished or not, Vitralis opens again: through Explorer, which has the desktop's own Explorer open
// it, so as the user who is signed in, without Setup's rights. It stays closed when another person's account approved
// the update: Setup must never be what opens it as somebody else.
procedure DeinitializeSetup();
var
  Path: String;
  Code: Integer;
begin
  if not IsUpdate() then
    Exit;
  if FileExists(ReadyFile()) and not DeleteFile(ReadyFile()) then
    Log('Could not delete ' + ReadyFile());
  Path := AddBackslash(ExpandConstant('{param:DIR|}')) + '{#AppExe}';
  if CheckForMutexes('{#AppMutex}') then
    Log('Vitralis is still running, so it is not opened again.')
  else if CompareText(GetUserNameString(), ExpandConstant('{param:REOPENFOR|}')) <> 0 then
    Log('Another account approved the update, so Vitralis is not opened again.')
  else if not Exec(ExpandConstant('{win}\explorer.exe'), '"' + Path + '"', '', SW_SHOWNORMAL, ewNoWait, Code) then
    Log('Vitralis could not be opened again: ' + SysErrorMessage(Code));
end;

// Uninstalling under a running Vitralis can't delete its exe, and would leave it running from a folder that
// is half gone: ask to quit it first, in the installer's own words and language. A silent uninstall stops.
function InitializeUninstall(): Boolean;
begin
  Result := True;
  while CheckForMutexes('{#RunningMarks}') do
    if SuppressibleMsgBox(FmtMessage(SetupMessage(msgUninstallAppRunningError), ['{#AppName}']),
                          mbError, MB_OKCANCEL, IDCANCEL) <> IDOK then
    begin
      Result := False;
      Exit;
    end;
end;

// The entry [Run] had Vitralis write for whoever installed it for all users, when that is who uninstalls it and it
// starts this copy. Another user's stays, and does nothing: Windows skips an entry whose program is gone.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command: String;
begin
  if (CurUninstallStep = usPostUninstall) and IsAdminInstallMode
     and RegQueryStringValue(HKCU, '{#RunKey}', '{#AppName}', Command)
     and (CompareText(Command, '"' + ExpandConstant('{app}\{#AppExe}') + '"') = 0) then
    RegDeleteValue(HKCU, '{#RunKey}', '{#AppName}');
end;
