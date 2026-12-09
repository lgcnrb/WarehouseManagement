; Depo Yonetimi — Windows installer (Inno Setup 6)
; Build:  build.ps1 (automatic)  or  ISCC.exe /DAppVersion=2.0.0 installer\WarehouseManagement.iss
; Input:  dist\WarehouseManagement\ (PyInstaller output)   Output: dist\WarehouseManagement-Setup-<version>.exe
;
; - No admin rights needed: installs for the current user by default; if an admin chooses "all users" it goes
;   into Program Files.
; - Data (database, backups, logs) does not live with the program: %USERPROFILE%\.wms — updating and
;   uninstalling never touch the data. The device activation (license.bin) lives in {app}: kept by an update,
;   removed with the program. The installer itself contains no data (clean install).
; - Update: a new version with the same AppId installs over the old one; a running app is asked to close.
;   Versions up to 1.5.4 were installed as ...\DepoYonetimi\DepoYonetimi.exe: that installation is moved to the
;   English folder / exe name (activation kept, old folder removed, start-up entry and shortcuts corrected).
; - A self-test (--selftest) runs at the end of setup; the user is told if there is a problem.
; - Optional: start in the background with Windows (--tray). The start-up entry is always removed on uninstall.
; - If the app runs in the background (notification area) during an update it is asked to close (AppMutex).

#ifndef AppVersion
  #define AppVersion "2.0.12"
#endif
#define AppName "Depo Yönetimi"
#define AppExe "WarehouseManagement.exe"
#define AppPublisher "Selim Birincioğlu"
#define AppURL "https://github.com/lgcnrb"

[Setup]
AppId={{6F2C4B8E-3A1D-4E5F-9B7C-2D8A1E6F4C30}
; displayed name follows the installer language: Depo Yönetimi (Turkish) / Warehouse Management (English)
AppName={cm:AppDisplayName}
AppVersion={#AppVersion}
AppVerName={cm:AppDisplayName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}
VersionInfoCompany={#AppPublisher}
VersionInfoCopyright=Copyright (c) 2026 {#AppPublisher}. MIT License.
DefaultDirName={autopf}\WarehouseManagement
; not the folder of a previous version: installations up to 1.5.4 live in ...\DepoYonetimi (see MigrateOldInstall)
UsePreviousAppDir=no
DefaultGroupName={cm:AppDisplayName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=WarehouseManagement-Setup-{#AppVersion}
SetupIconFile=..\assets\wms.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={cm:AppDisplayName}
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes
; the second name: a running version up to 1.5.4
AppMutex=WarehouseManagement_Running,DepoYonetimi_Calisiyor
CloseApplications=yes
RestartApplications=no
; Turkish / English: preselected from the Windows display language, the user can change it
ShowLanguageDialog=yes

[Languages]
; MIT licence + usage information (per language) → personal data information and explicit consent (per language; it
; must be ticked to continue, see [Code]) → setup details
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"; LicenseFile: "..\docs\legal\LISANS.tr.txt"; InfoBeforeFile: "..\docs\legal\ACIK_RIZA.tr.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\docs\legal\LICENCE.en.txt"; InfoBeforeFile: "..\docs\legal\CONSENT.en.txt"

[Messages]
turkish.WizardLicense=Lisans ve Kullanım Bilgileri
turkish.LicenseLabel=Lütfen devam etmeden önce MIT lisansını ve kullanım bilgilerini okuyun.
english.WizardLicense=Licence and Usage Information
english.LicenseLabel=Please read the MIT License and the usage information before continuing.
turkish.WizardInfoBefore=Kişisel Verilerin İşlenmesi
turkish.InfoBeforeLabel=Aydınlatma ve açık rıza metni (KVKK). Okuyup aşağıdaki kutuyu işaretleyin.
turkish.InfoBeforeClickLabel=Devam etmek için "Okudum, onaylıyorum" kutusunu işaretleyip İleri'ye basın.
english.WizardInfoBefore=Processing of Personal Data
english.InfoBeforeLabel=Information and explicit consent (KVKK). Read it and tick the box below.
english.InfoBeforeClickLabel=To continue, tick "I have read and I consent" and click Next.

[CustomMessages]
; texts of this script in both languages (the standard wizard texts come from the .isl files)
turkish.AppDisplayName=Depo Yönetimi
english.AppDisplayName=Warehouse Management
turkish.DesktopIcon=Masaüstüne kısayol oluştur
english.DesktopIcon=Create a desktop shortcut
turkish.ShortcutsGroup=Kısayollar:
english.ShortcutsGroup=Shortcuts:
turkish.Autostart=Windows açılınca arka planda başlat (günlük yedek, yedek kopyası, e-posta özeti, stok uyarıları)
english.Autostart=Start in the background with Windows (daily backup, backup copy, email summary, stock alerts)
turkish.AutostartGroup=Arka planda çalışma:
english.AutostartGroup=Running in the background:
turkish.AppComment=Bakım deposu stok yönetimi
english.AppComment=Maintenance warehouse stock management
turkish.UninstallShortcut=kaldır
english.UninstallShortcut=uninstall
turkish.RunNow=Depo Yönetimi uygulamasını şimdi aç
english.RunNow=Open Warehouse Management now
turkish.PageTitle=Kurulum bilgileri
english.PageTitle=Setup details
turkish.PageSub=Firma adı ve veritabanı
english.PageSub=Company name and database
turkish.PageDesc=Bu bilgiler uygulamanın ilk açılışında kullanılır. Firma adını sonradan Ayarlar bölümünden değiştirebilirsiniz.
english.PageDesc=These details are used when the app starts for the first time. The company name can be changed later in Settings.
turkish.CompanyPrompt=Firma / kuruluş adı (uygulamanın başlığında ve kenar çubuğunda görünür):
english.CompanyPrompt=Company / organisation name (shown in the app's title and sidebar):
turkish.DbPrompt=Veritabanı adı (harf, rakam, - ve _ ; veriler: %USERPROFILE%\.wms\<ad>.db):
english.DbPrompt=Database name (letters, digits, - and _ ; data: %USERPROFILE%\.wms\<name>.db):
turkish.DbPromptEnv=Veritabanı adı — bu bilgisayarda WMS_DB ortam değişkeni tanımlı; veritabanı oradan alınır:
english.DbPromptEnv=Database name — the WMS_DB environment variable is set on this computer; the database is taken from it:
turkish.CompanyTooLong=Firma adı en çok 60 karakter olabilir.
english.CompanyTooLong=The company name can be at most 60 characters.
turkish.DbInvalid=Veritabanı adında yalnız harf (a-z), rakam, - ve _ kullanılabilir (en çok 40 karakter). Örnek: warehouse
english.DbInvalid=The database name may only contain letters (a-z), digits, - and _ (at most 40 characters). Example: warehouse
turkish.DbChanged=Bu bilgisayarda "%1" adlı veritabanı kullanılıyordu.%n%n"%2" adını seçerseniz uygulama yeni, boş bir veritabanıyla açılır; eski veriler silinmez, "%1.db" dosyasında kalır.%n%nDevam edilsin mi?
english.DbChanged=This computer was using the database "%1".%n%nIf you choose "%2" the app opens with a new, empty database; the old data is not deleted, it stays in "%1.db".%n%nContinue?
turkish.ConsentBox=Okudum, onaylıyorum: kişisel verilerin bu metinde açıklandığı biçimde işlenmesine açık rıza veriyorum.
english.ConsentBox=I have read and I consent to the processing of personal data as described in this text.
turkish.ConsentRequired=Kuruluma devam etmek için aydınlatma ve açık rıza metnini okuyup "Okudum, onaylıyorum" kutusunu işaretleyin.
english.ConsentRequired=To continue the installation, read the information and consent text and tick "I have read and I consent".
turkish.MemoConsent=Kişisel veriler: aydınlatma ve açık rıza metni onaylandı
english.MemoConsent=Personal data: information and consent text accepted
turkish.MemoActivation=Etkinleştirme: bu bilgisayara ve Windows kurulumuna bağlıdır (Windows korumalı). Eski bir sürümden güncellemede, Windows yeniden kurulduğunda veya donanım değiştiğinde etkinleştirme kodunu bir kez yeniden girmeniz gerekebilir; verileriniz etkilenmez.
english.MemoActivation=Activation: bound to this computer and its Windows installation (Windows-protected). When updating from an older version, after reinstalling Windows or changing hardware you may need to enter the activation code once again; your data is not affected.
turkish.MemoHeader=Kurulum bilgileri:
english.MemoHeader=Setup details:
turkish.MemoCompany=Firma:
english.MemoCompany=Company:
turkish.MemoDb=Veritabanı:
english.MemoDb=Database:
turkish.Verifying=Kurulum doğrulanıyor…
english.Verifying=Verifying the installation…
turkish.SelftestFailed=Kurulum tamamlandı ancak öz denetimde sorun bulundu (kod %1).%nUygulamayı açıp Ayarlar → Destek → Destek paketi oluştur ile destek isteyin.
english.SelftestFailed=Setup finished but the self-test found a problem (code %1).%nOpen the app and ask for support with Settings → Support → Create support pack.
turkish.Uninstalled=Program kaldırıldı. Verileriniz (veritabanı ve yedekler) silinmedi:%n%1%nYeniden kurduğunuzda kaldığınız yerden devam edilir.
english.Uninstalled=The program has been removed. Your data (database and backups) was not deleted:%n%1%nWhen you reinstall, you continue where you left off.

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:ShortcutsGroup}"
Name: "autostart"; Description: "{cm:Autostart}"; GroupDescription: "{cm:AutostartGroup}"

[Registry]
; same entry (same name) as the app's Settings → Run in background option: each sees the other
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "WarehouseManagement"; ValueData: """{app}\{#AppExe}"" --tray"; Tasks: autostart; Flags: uninsdeletevalue

[Files]
Source: "..\dist\WarehouseManagement\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\BUILD.md"; DestDir: "{app}"; DestName: "Setup and support.md"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\docs\legal\LISANS.tr.txt"; DestDir: "{app}"; DestName: "Lisans ve Kullanım Bilgileri.txt"; Flags: ignoreversion
Source: "..\docs\legal\LICENCE.en.txt"; DestDir: "{app}"; DestName: "Licence and Usage Information.txt"; Flags: ignoreversion
Source: "..\docs\legal\ACIK_RIZA.tr.txt"; DestDir: "{app}"; DestName: "KVKK Açık Rıza Metni.txt"; Flags: ignoreversion
Source: "..\docs\legal\CONSENT.en.txt"; DestDir: "{app}"; DestName: "Personal Data Consent.txt"; Flags: ignoreversion

[InstallDelete]
; libraries left over from an old version must not mix in (data is not inside {app})
Type: filesandordirs; Name: "{app}\_internal"
; renamed to 'Setup and support.md' in 1.5.2
Type: files; Name: "{app}\Kurulum ve destek.md"
; exe name of versions up to 1.5.4 (when the new version is installed into the old folder by hand)
Type: files; Name: "{app}\DepoYonetimi.exe"
; shortcuts of a previous installation in the other language (or of the removed old folder): the current ones are
; created again below
Type: files; Name: "{autoprograms}\Depo Yönetimi.lnk"
Type: files; Name: "{autoprograms}\Depo Yönetimi — kaldır.lnk"
Type: files; Name: "{autoprograms}\Depo Yönetimi — uninstall.lnk"
Type: files; Name: "{autoprograms}\Warehouse Management.lnk"
Type: files; Name: "{autoprograms}\Warehouse Management — uninstall.lnk"
Type: files; Name: "{autodesktop}\Depo Yönetimi.lnk"
Type: files; Name: "{autodesktop}\Warehouse Management.lnk"

[UninstallDelete]
; the device activation belongs to this installation (wms/license_store.py)
Type: files; Name: "{app}\license.bin"
Type: files; Name: "{app}\license.bin.tmp"
; written by the wizard page below (company name, database name), read by wms/setup_config.py
Type: files; Name: "{app}\setup.ini"

[Icons]
Name: "{autoprograms}\{cm:AppDisplayName}"; Filename: "{app}\{#AppExe}"; Comment: "{cm:AppComment}"
; uninstall goes through the app exe: it starts unins000.exe and, if Smart App Control blocks that unsigned
; uninstaller, removes the program itself (wms/uninstall.py)
Name: "{autoprograms}\{cm:AppDisplayName} — {cm:UninstallShortcut}"; Filename: "{app}\{#AppExe}"; Parameters: "--uninstall"; IconFilename: "{uninstallexe}"
Name: "{autodesktop}\{cm:AppDisplayName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:RunNow}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; uninstall never touches the data; the user is only informed (see [Code] below)

[Code]
// ---- "Kurulum bilgileri" page: company name + database name -------------------------------------------------
// Written to {app}\setup.ini (UTF-8) and read by the app (wms/setup_config.py). Remembered for the next install
// (previous data). Unattended install: /COMPANY="ABC Makina" /DBNAME=warehouse (or the remembered / default values).
var
  SetupPage: TInputQueryWizardPage;
  PrevDb: String;
  ConsentBox: TNewCheckBox;           // personal data information + explicit consent: must be ticked

function ValidDbName(S: String): Boolean;
var
  I: Integer;
begin
  Result := (Length(S) >= 1) and (Length(S) <= 40);
  for I := 1 to Length(S) do
    if Pos(S[I], 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-') = 0 then
      Result := False;
  if Result and (Pos(S[1], '_-') > 0) then
    Result := False;
end;

function CleanDbName(S: String): String;
begin
  S := Trim(S);
  if (Length(S) > 3) and (CompareText(Copy(S, Length(S) - 2, 3), '.db') = 0) then
    S := Copy(S, 1, Length(S) - 3);
  if S = '' then
    S := 'warehouse';
  Result := S;
end;

procedure ConsentClicked(Sender: TObject);
begin
  WizardForm.NextButton.Enabled := ConsentBox.Checked;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpInfoBefore then
    WizardForm.NextButton.Enabled := ConsentBox.Checked;
end;

procedure InitializeWizard;
var
  Company, Db: String;
begin
  // consent box under the information text (the memo is shortened to make room)
  WizardForm.InfoBeforeMemo.Height := WizardForm.InfoBeforeMemo.Height - ScaleY(34);
  ConsentBox := TNewCheckBox.Create(WizardForm);
  ConsentBox.Parent := WizardForm.InfoBeforePage;
  ConsentBox.Left := WizardForm.InfoBeforeMemo.Left;
  ConsentBox.Top := WizardForm.InfoBeforeMemo.Top + WizardForm.InfoBeforeMemo.Height + ScaleY(10);
  ConsentBox.Width := WizardForm.InfoBeforeMemo.Width;
  ConsentBox.Height := ScaleY(22);
  ConsentBox.Caption := CustomMessage('ConsentBox');
  ConsentBox.Checked := ExpandConstant('{param:CONSENT|}') = '1';   // unattended install: /CONSENT=1
  ConsentBox.OnClick := @ConsentClicked;
  SetupPage := CreateInputQueryPage(wpSelectDir, CustomMessage('PageTitle'), CustomMessage('PageSub'),
    CustomMessage('PageDesc'));
  SetupPage.Add(CustomMessage('CompanyPrompt'), False);
  SetupPage.Add(CustomMessage('DbPrompt'), False);
  PrevDb := GetPreviousData('Database', '');
  Company := ExpandConstant('{param:COMPANY|}');
  if Company = '' then
    Company := GetPreviousData('Company', '');
  Db := ExpandConstant('{param:DBNAME|}');
  if Db = '' then
    Db := PrevDb;
  SetupPage.Values[0] := Company;
  SetupPage.Values[1] := CleanDbName(Db);
  if GetEnv('WMS_DB') <> '' then
  begin
    // a database path given by the WMS_DB environment variable (network / shared database) takes precedence
    SetupPage.PromptLabels[1].Caption := CustomMessage('DbPromptEnv');
    SetupPage.Edits[1].Enabled := False;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Db: String;
begin
  Result := True;
  if (CurPageID = wpInfoBefore) and not ConsentBox.Checked then
  begin
    MsgBox(CustomMessage('ConsentRequired'), mbError, MB_OK);
    Result := False;
    Exit;
  end;
  if CurPageID <> SetupPage.ID then
    Exit;
  SetupPage.Values[0] := Trim(SetupPage.Values[0]);
  if Length(SetupPage.Values[0]) > 60 then
  begin
    MsgBox(CustomMessage('CompanyTooLong'), mbError, MB_OK);
    Result := False;
    Exit;
  end;
  Db := CleanDbName(SetupPage.Values[1]);
  if not ValidDbName(Db) then
  begin
    MsgBox(CustomMessage('DbInvalid'), mbError, MB_OK);
    Result := False;
    Exit;
  end;
  SetupPage.Values[1] := Db;
  // an existing installation with another database name: the app would open a new, empty database
  if (PrevDb <> '') and (CompareText(PrevDb, Db) <> 0) and SetupPage.Edits[1].Enabled then
    if MsgBox(FmtMessage(CustomMessage('DbChanged'), [PrevDb, Db]),
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) <> IDYES then
      Result := False;
end;

procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  SetPreviousData(PreviousDataKey, 'Company', SetupPage.Values[0]);
  SetPreviousData(PreviousDataKey, 'Database', CleanDbName(SetupPage.Values[1]));
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo,
  MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo + NewLine + NewLine + CustomMessage('MemoHeader') + NewLine;
  if SetupPage.Values[0] <> '' then
    Result := Result + Space + CustomMessage('MemoCompany') + ' ' + SetupPage.Values[0] + NewLine;
  Result := Result + Space + CustomMessage('MemoDb') + ' ' + CleanDbName(SetupPage.Values[1]) + '.db' + NewLine;
  Result := Result + NewLine + Space + CustomMessage('MemoConsent') + NewLine;
  Result := Result + NewLine + CustomMessage('MemoActivation') + NewLine;
  if MemoTasksInfo <> '' then
    Result := Result + NewLine + MemoTasksInfo;
end;

procedure WriteSetupIni;
var
  Lines: TArrayOfString;
begin
  SetArrayLength(Lines, 5);
  Lines[0] := '[Setup]';
  Lines[1] := 'Company=' + Trim(SetupPage.Values[0]);
  Lines[2] := 'Database=' + CleanDbName(SetupPage.Values[1]);
  if ActiveLanguage = 'english' then        // the app starts in the installer's language (until changed in Settings)
    Lines[3] := 'Language=en'
  else
    Lines[3] := 'Language=tr';
  // record of the personal data consent given in this installation (who installed = this Windows user)
  Lines[4] := 'ConsentAccepted=' + GetDateTimeString('yyyy-mm-dd hh:nn', '-', ':') + ' ' + GetUserNameString;
  SaveStringsToUTF8File(ExpandConstant('{app}\setup.ini'), Lines, False);
end;

// ---- Installations up to 1.5.4: ...\DepoYonetimi\DepoYonetimi.exe → the English folder / exe name ---------------
var
  MigratedOldInstall: Boolean;

function PreviousAppDir: String;
var
  Key: String;
begin
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F2C4B8E-3A1D-4E5F-9B7C-2D8A1E6F4C30}_is1';
  Result := '';
  if not RegQueryStringValue(HKCU, Key, 'Inno Setup: App Path', Result) then
    RegQueryStringValue(HKLM, Key, 'Inno Setup: App Path', Result);
  Result := RemoveBackslashUnlessRoot(Result);
end;

// Runs before the files are copied. Only a folder that really holds the old program (old exe + uninstall log) is
// removed; the device activation (license.bin) is carried over first. Data is not in that folder.
procedure MigrateOldInstall;
var
  OldDir, NewDir: String;
begin
  MigratedOldInstall := False;
  OldDir := PreviousAppDir;
  NewDir := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  if (OldDir = '') or (CompareText(OldDir, NewDir) = 0) then
    Exit;
  if not (FileExists(OldDir + '\DepoYonetimi.exe') and FileExists(OldDir + '\unins000.dat')) then
    Exit;
  ForceDirectories(NewDir);
  if FileExists(OldDir + '\license.bin') and not FileExists(NewDir + '\license.bin') then
    if not FileCopy(OldDir + '\license.bin', NewDir + '\license.bin', True) then
      Exit;                                    // keep the old folder rather than lose the activation
  DelTree(OldDir, True, True, True);
  MigratedOldInstall := True;
end;

procedure FixOldStartupAndShortcuts;
var
  RunKey: String;
begin
  RunKey := 'Software\Microsoft\Windows\CurrentVersion\Run';
  if RegValueExists(HKCU, RunKey, 'DepoYonetimi') then
  begin
    RegDeleteValue(HKCU, RunKey, 'DepoYonetimi');
    RegWriteStringValue(HKCU, RunKey, 'WarehouseManagement', '"' + ExpandConstant('{app}\{#AppExe}') + '" --tray');
  end;
  // (old shortcuts are removed by [InstallDelete] and created again in the installer's language)
end;

// Self-test at the end of setup: database, labels, reports and UI are tried on a temporary database.
procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Report: String;
begin
  if CurStep = ssInstall then
    MigrateOldInstall;
  if CurStep = ssPostInstall then
  begin
    WriteSetupIni;
    FixOldStartupAndShortcuts;
    // "Uninstall" in Windows Settings: through the app (see the [Icons] note); the silent uninstall string stays
    // the regular one. HKA = HKCU for a per-user install, HKLM for an all-users install.
    RegWriteStringValue(HKA, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F2C4B8E-3A1D-4E5F-9B7C-2D8A1E6F4C30}_is1',
      'UninstallString', '"' + ExpandConstant('{app}\{#AppExe}') + '" --uninstall');
    Report := ExpandConstant('{tmp}\selftest.txt');
    WizardForm.StatusLabel.Caption := CustomMessage('Verifying');
    if Exec(ExpandConstant('{app}\{#AppExe}'), '--selftest --report "' + Report + '"', '', SW_HIDE,
            ewWaitUntilTerminated, Code) then
    begin
      if Code <> 0 then
        SuppressibleMsgBox(FmtMessage(CustomMessage('SelftestFailed'), [IntToStr(Code)]), mbError, MB_OK, IDOK);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  // the start-up entry may also have been created by the app: it must not point to the removed program
  if CurUninstallStep = usUninstall then
  begin
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'WarehouseManagement');
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'DepoYonetimi');
  end;
  // no window during a silent uninstall (mass deployment / script)
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent then
    // (the app's own uninstall window — wms/uninstall.py — runs this uninstaller silently after asking about the data)
    MsgBox(FmtMessage(CustomMessage('Uninstalled'), [ExpandConstant('{%USERPROFILE}') + '\.wms']),
           mbInformation, MB_OK);
end;
