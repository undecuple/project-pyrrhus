; Project Pyrrhus (Killzone 2 PC port): Inno Setup 6 script. From Project Helghast installer/kz3.iss (Project Helghast),
; adapted to Killzone 2: the 1.29 update, no shader warm-up tasks, no SPU build steps.
;
; Compiled with ISCC 6.7.3 under Proton (tools/release/wizard_test.sh compile; tools/release/vm_kit.sh build), wizard
; walked headless under Wine, silent install and uninstall run by tools/release/vm_test.py. Needs the release payload
; (tools/release/assemble_payload.py: kz2-setup\, ps3recomp\, port\, toolchain\, licenses\, the launcher
; "Project Pyrrhus.exe") and the headings font (FontDir, below).
;
;   iscc /DPayload=<payload dir> installer\kz2.iss      (output: installer\Output\; AppVersion = the payload's VERSION.txt)
;
; Silent install (no pages, no boxes): setup /VERYSILENT /SUPPRESSMSGBOXES /LOG=<file> [/DIR=<folder>]
;   [/DUMP=<folder with PS3_GAME, or a decrypted .iso> /UPDATE=<update folder> /EBOOT=<EBOOT.elf> [/JOBS=N]]: with /DUMP= the build runs
;   in setup as in the wizard (firstrun.py; the log goes next to setup.exe); without it nothing is built and the
;   first start asks. Silent uninstall (unins000.exe /VERYSILENT) keeps the saves.
;
; What it does: per-user install (no admin) into a folder the player picks; three pages for the player's own dump,
; 1.29 update and decrypted EBOOT (quick presence checks here; tools/release/firstrun_check.py runs the full check
; as the build's first step); runs tools/release/firstrun.py with one progress bar; desktop shortcut (checked by
; default), Start-menu entry and "Project page" link; a "portable install" option (saves and settings in the
; install folder); one install log next to setup.exe with Inno's own log merged in; an uninstaller that asks before
; deleting saves (default keep). It downloads nothing and copies nothing of the game. The welcome page's "Check now"
; runs tools/release/version_check.py once, only on that click: one anonymous GET of the latest-release JSON; a newer
; release opens its page in the browser only on a second click; offline = one line in the log. The finish page and
; the build-error dialog offer "Open log" and "Report a problem" (the issues page).
; Look: wizard images and icons from installer\art\ (tools/release/installer_art.py, the site's palette and fonts;
; our own artwork); native controls, no skin add-on. Texts in the site's voice: short, direct.

#ifndef Payload
  ; ASSUMPTION: where the payload assembly will put the tree
  #define Payload "..\build\release-payload"
#endif
; One version: the payload's VERSION.txt, which assemble_payload.py writes from installer/VERSION. A /DAppVersion
; on the command line must say the same.
#define VerH FileOpen(Payload + "\VERSION.txt")
#if !VerH
  #error cannot read {#Payload}\VERSION.txt (assemble the payload first)
#endif
#define PayloadVersion Trim(FileRead(VerH))
#expr FileClose(VerH)
#ifndef AppVersion
  #define AppVersion PayloadVersion
#endif
#if AppVersion != PayloadVersion
  #error AppVersion {#AppVersion} is not the payload's VERSION.txt {#PayloadVersion}
#endif
#ifndef FontDir
  ; Rajdhani Bold for the headings: the payload's own copy (assemble_payload.py FONTS, from installer_art.py
  ; --fetch-fonts, hash-checked against installer/art/art.json; SIL OFL 1.1; never committed). The same source path as
  ; the payload line's file, so the compiler stores it once, where the first [Files] line puts it (issue #22:
  ; a separate copy sat after the whole payload in the solid stream, and InitializeSetup unpacked everything before it)
  #define FontDir Payload + "\fonts"
#endif
#if VER < EncodeVer(6,6,0)
  #error Inno Setup 6.6.0 or later is needed (WizardStyle dark; tested with 6.7.3)
#endif
; The licence page shows LICENSE with each paragraph on one line: the file is hard-wrapped at about 72 columns and
; the memo wraps again at its own width, which left one or two words on every other line (KZ3 wizard test).
; Done here at compile time, so setup loads the file the normal way (a runtime Text reset lost the dark style's text
; colour). Written to %TEMP% because the script folder may be read-only.
#define LicSrc Payload + "\licenses\LICENSE.txt"
#define LicOut AddBackslash(GetEnv("TEMP")) + "kz2-wizard-licence.txt"
#define LicText ""
#define LicLine ""
#define LicPara 1
#define LicH 0
#sub LicAdd
  #define LicLine = Trim(FileRead(LicH))
  #if LicLine == ""
    #if !LicPara
      #define public LicText = LicText + NewLine + NewLine
    #endif
    #define public LicPara = 1
  #else
    #define public LicText = LicText + (LicPara ? "" : " ") + LicLine
    #define public LicPara = 0
  #endif
#endsub
#for {LicH = FileOpen(LicSrc); LicH && !FileEof(LicH); ""} LicAdd
#if LicH
  #expr FileClose(LicH)
#else
  #error cannot read the licence: {#LicSrc}
#endif
#expr SaveStringToFile(LicOut, LicText, 0, 1)
; One product name on every screen; AppId below never changes (its own GUID, not KZ3's)
#define AppName "Project Pyrrhus"
#define AppDirName "Project Pyrrhus"
; ProjectURL = the GitHub repository (issues, releases, source); SiteURL = the project page shown as text and
; opened by "Project page" (ASSUMPTION: the repository until a site exists)
#define ProjectURL "https://github.com/undecuple/project-pyrrhus"
#define SiteURL "https://github.com/undecuple/project-pyrrhus"
#define SiteText "github.com/undecuple/project-pyrrhus"
#define LauncherExe "Project Pyrrhus.exe"
; Written into {app} by every install (OwnedDir, InstallDirProblem): the folder is this project's, so the deletes
; below may run there
#define OwnedMarker "kz2-owned.txt"
#define FileBase "Project-Pyrrhus"
#define SetupBase "Project-Pyrrhus-setup"
; the EBOOT version this release is built for (firstrun.py EBOOT_VERS, tools/lift.sh VER default 129) and the disc's
; own one (firstrun_check.py EBOOT_ELF_SIZES); the sizes and hashes stay in eboot_sha256.json
#define EbootTarget "1.29"
#define DiscEboot "1.01"

[Setup]
AppId={{5C5D4C2E-8AE0-4446-BEC0-560BC45B6E20}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Project Pyrrhus contributors
AppPublisherURL={#SiteURL}
AppSupportURL={#ProjectURL}/issues
AppUpdatesURL={#ProjectURL}/releases
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=
DefaultDirName={localappdata}\Programs\{#AppDirName}
; File times are stored in UTC and converted to the player's time zone on install. Inno's default keeps the compile
; machine's local time as is: a release built in UTC gave a player west of UTC every source file dated hours in the
; future, and ninja stopped with "manifest 'build.ninja' still dirty after 100 tries" (KZ3, a player's log,
; 2026-10-28, 3068397). firstrun.py also refuses future-dated port files (an install made by an older installer).
TimeStampsInUTC=yes
DisableDirPage=no
DefaultGroupName={#AppDirName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; Dark by default (as KZ3's), not following the system. Inno 6.7.3 help (WizardStyle topic): forced dark uses
; the built-in dark style for pages, message boxes and task dialogs, and a dark native title bar where the system
; allows it; a Windows high-contrast theme (or /NOSTYLE) turns the custom style off, so high contrast still wins.
WizardStyle=modern dark
; Inno 6 hides the welcome page by default; it carries the notice and "Check now"
DisableWelcomePage=no
SetupLogging=yes
OutputBaseFilename={#SetupBase}
Compression=lzma2/max
SolidCompression=yes
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\kz2-uninstall.ico
SetupIconFile=art\kz2-setup.ico
; Inno picks the closest size per DPI (100/125/150/200 %); relative to this script's folder
WizardImageFile=art\wizard-100.bmp,art\wizard-125.bmp,art\wizard-150.bmp,art\wizard-200.bmp
WizardSmallImageFile=art\header-100.bmp,art\header-125.bmp,art\header-150.bmp,art\header-200.bmp
WizardImageStretch=yes
; Beyond the installed files (KZ3's payload ~0.55 GB with the toolchain): the build folder, 1.1 GB measured for KZ3,
; plus 0.4 GB headroom. ASSUMPTION for KZ2 (a smaller EBOOT and no SPU lift: likely less); measure on a first build.
ExtraDiskSpaceRequired=1610612736
LicenseFile={#LicOut}

[Messages]
; Sentence-case headings, "licence" in our prose, "Setup" as Inno writes it
WizardLicense=Licence agreement
LicenseLabel3=Please read the following licence. You must accept it before continuing with the installation.
WizardSelectDir=Select destination location
WizardSelectTasks=Select additional tasks
WizardReady=Ready to install
WizardPreparing=Preparing to install
WizardUninstalling=Uninstall status
UninstallAppFullTitle=Uninstall %1
BrowseDialogTitle=Browse for folder
ButtonNewFolder=&Make new folder
DirExistsTitle=Folder exists
DirDoesntExistTitle=Folder does not exist
WelcomeLabel1=Project Pyrrhus {#AppVersion}
WelcomeLabel2=Built on your PC, from your own game.%n%nThis installs the port's sources, the patched ps3recomp toolkit and a compiler. Then it checks your Killzone 2 disc dump (US BCUS98116; the European, Asian and Japanese discs are untested), the 1.29 update of the same region and the decrypted EBOOT, and builds the game here: 5 to 30 minutes.%n%nNothing is downloaded. Nothing of the game is copied. What it builds holds the game's code in translated form: keep it to yourself.%n%nProject page: {#SiteText}
FinishedHeadingLabel=Setup is done
FinishedLabel=Project Pyrrhus is installed. Start it from the desktop or the Start menu.
FinishedLabelNoIcons=Project Pyrrhus is installed.
SelectTasksLabel2=Pick what Setup does after copying the files. Everything online is off unless you tick it.

[CustomMessages]
; The tasks list has no spacing property: a line break before each later group label gives the gap.
; The shortcut and the portable choice share one "Install:" group (KZ3: the whole list fits without scrolling)
GrpInstall=Install:
GrpBuild=%nBuild:
GrpOnline=%nOnline (opt-in):
GrpPrompts=%nButton prompts:
GrpDisplay=%nDisplay:

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "{cm:GrpInstall}"
Name: "portable"; Description: "&Portable: saves and settings in the install folder (else in %APPDATA%)"; GroupDescription: "{cm:GrpInstall}"; Flags: unchecked
Name: "buildnow"; Description: "&Build now (else the first start builds)"; GroupDescription: "{cm:GrpBuild}"
Name: "modernpad"; Description: "Use the &Modern pad layout (pad buttons only; unchecked = the game's original controls)"; GroupDescription: "{cm:GrpInstall}"; Flags: unchecked
; Button prompts: one radio choice (exclusive), written to [controls] prompts; the names are the ones the game reads
Name: "promptsauto"; Description: "Auto: follow the pad in use"; GroupDescription: "{cm:GrpPrompts}"; Flags: exclusive
Name: "promptsps3"; Description: "PS3"; GroupDescription: "{cm:GrpPrompts}"; Flags: exclusive unchecked
Name: "promptsps4"; Description: "PS4 / PS5"; GroupDescription: "{cm:GrpPrompts}"; Flags: exclusive unchecked
Name: "promptsxbox"; Description: "Xbox"; GroupDescription: "{cm:GrpPrompts}"; Flags: exclusive unchecked
Name: "promptskeyboard"; Description: "Keyboard"; GroupDescription: "{cm:GrpPrompts}"; Flags: exclusive unchecked
; Display: one radio choice (exclusive), written to [display] mode; the names are the ones the game reads (KZ2_DISPLAY)
Name: "displayborderless"; Description: "Borderless window"; GroupDescription: "{cm:GrpDisplay}"; Flags: exclusive
Name: "displaywindowed"; Description: "Windowed"; GroupDescription: "{cm:GrpDisplay}"; Flags: exclusive unchecked
Name: "displayfullscreen"; Description: "Fullscreen"; GroupDescription: "{cm:GrpDisplay}"; Flags: exclusive unchecked
Name: "checkupdates"; Description: "&Check for new versions: one anonymous request to GitHub, at most once a day"; GroupDescription: "{cm:GrpOnline}"; Flags: unchecked

[Files]
; Headings font: a temporary file for setup's own process only (AddFontResourceEx FR_PRIVATE in InitializeSetup),
; never installed on the system. First in the list, so InitializeSetup unpacks only this file before the wizard shows
; (with solid compression an extract unpacks every file before it in the stream; the font was last, after the whole
; payload). The payload itself carries fonts\Rajdhani-Medium.ttf and -Bold.ttf (KZ3's error notice fonts; firstrun.py
; and the launcher copy them next to build\kz2.exe) and licenses\Rajdhani-OFL.txt (assemble_payload.py FONTS), plus fonts\NotoSans-Regular.ttf and
; licenses\NotoSans-OFL.txt (patch 6061, issue #39; the same copy step; build\ goes whole on uninstall, fonts\ file by file).
Source: "{#FontDir}\Rajdhani-Bold.ttf"; Flags: dontcopy
; For "Check now" on the welcome page, before anything is installed: the bundled Python and version_check.py,
; extracted to {tmp} on the click only. Listed next so they sit at the start of the solid stream (ASSUMPTION: entry
; order = stream order, so the click does not unpack the whole payload); Inno stores the duplicate data once.
Source: "{#Payload}\toolchain\python\*"; DestDir: "{tmp}\vcheck\python"; Flags: dontcopy recursesubdirs
Source: "{#Payload}\kz2-setup\release\version_check.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
; The manual EBOOT page asks rpcs3_import.py whether the picked file is still encrypted (before anything is installed)
Source: "{#Payload}\kz2-setup\release\rpcs3_import.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\kz2-setup\release\rpcs3_locate.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
; rpcs3_import.py imports firstrun_check.py (its title ids since D53, and the EBOOT verdict of --identify), which reads
; the EBOOT id table next to itself: both go to vcheck too (without them the helper stopped at its
; import and the page's encrypted-EBOOT test never ran)
Source: "{#Payload}\kz2-setup\release\firstrun_check.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\kz2-setup\release\eboot_sha256.json"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
; The check page before the build (install stage (c)): install_check.py with firstrun_check.py's
; checks (iso9660.py reads a picked ISO), the payload's manifest.json (its deepest file, for the 260-character test)
; and the toolkit's CMakeLists.txt (whether its source filter still drops paths with a "tests" folder: rc patch 2179)
Source: "{#Payload}\kz2-setup\release\install_check.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\kz2-setup\release\iso9660.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
; "Get the update from Sony" on the update and check pages: update_get.py (our glue) with the shared
; update_fetch.py (Project Helghast, vendored unchanged; self-contained since an earlier change)
Source: "{#Payload}\kz2-setup\release\update_get.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\kz2-setup\release\update_fetch.py"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\manifest.json"; DestDir: "{tmp}\vcheck"; Flags: dontcopy
Source: "{#Payload}\ps3recomp\CMakeLists.txt"; DestDir: "{tmp}\vcheck"; DestName: "toolkit-CMakeLists.txt"; Flags: dontcopy
; The EBOOT page's version test reads firstrun_check's own table of known EBOOTs (size, SHA-256), not a copy of it
Source: "{#Payload}\kz2-setup\release\eboot_sha256.json"; Flags: dontcopy
; run.cmd is the portable zip's entry point (firstrun.py --interactive); the installed copy uses the launcher
Source: "{#Payload}\*"; DestDir: "{app}"; Excludes: "run.cmd"; Flags: ignoreversion recursesubdirs createallsubdirs
; The wildcard above leaves out dot files (ISCC under Wine sees them as hidden; VM kit pre-flight): the toolkit's
; patch-set stamp (firstrun.py reads it) is listed by name. assemble_payload.py drops .gitignore files.
Source: "{#Payload}\ps3recomp\.kz2-patchset"; DestDir: "{app}\ps3recomp"; Flags: ignoreversion
; Apps & features icon (UninstallDisplayIcon) and the Start menu's Uninstall entry
Source: "art\kz2-uninstall.ico"; DestDir: "{app}"; Flags: ignoreversion
; The payload also carries runtime\SDL3.dll (zlib; licenses\SDL3-LICENSE.txt): installed by the payload line above with
; the rest of {app}, copied next to build\kz2.exe by firstrun.py and the launcher (place_sdl3); the game loads it for native pads.

[InstallDelete]
; Install over an earlier version: the payload's own folders are replaced whole, so a file a newer version
; dropped cannot linger and be compiled or run. Inno keeps each file's own time stamp, so ninja recompiles only the
; sources that changed. Never listed here: build (the lift and objects; firstrun.py's markers decide what re-runs),
; vfs (the link to the dump), logs, gamedata, cache, kz2-install.ini.
Type: filesandordirs; Name: "{app}\kz2-setup"; Check: OwnedSub('kz2-setup')
Type: filesandordirs; Name: "{app}\port"; Check: OwnedSub('port')
Type: filesandordirs; Name: "{app}\ps3recomp"; Check: OwnedSub('ps3recomp')
Type: filesandordirs; Name: "{app}\toolchain"; Check: OwnedSub('toolchain')

[Dirs]
Name: "{app}\logs"

[INI]
; Read by the launcher (launch.py read_ini). Paths go to build\paths.json, written by firstrun.py.
Filename: "{app}\kz2-install.ini"; Section: "install"; Key: "portable"; String: "1"; Tasks: portable
Filename: "{app}\kz2-install.ini"; Section: "install"; Key: "portable"; String: "0"; Tasks: not portable
Filename: "{app}\kz2-install.ini"; Section: "online"; Key: "check_updates"; String: "1"; Tasks: checkupdates
Filename: "{app}\kz2-install.ini"; Section: "online"; Key: "check_updates"; String: "0"; Tasks: not checkupdates
; [controls] layout: original is the default; the launcher's --controls changes it later
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "layout"; String: "modern"; Tasks: modernpad
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "layout"; String: "original"; Tasks: not modernpad
; [controls] prompts (auto when nothing else is ticked); the launcher's --prompts changes it later
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "prompts"; String: "ps3"; Tasks: promptsps3
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "prompts"; String: "ps4"; Tasks: promptsps4
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "prompts"; String: "xbox"; Tasks: promptsxbox
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "prompts"; String: "keyboard"; Tasks: promptskeyboard
Filename: "{app}\kz2-install.ini"; Section: "controls"; Key: "prompts"; String: "auto"; Tasks: not promptsps3 and not promptsps4 and not promptsxbox and not promptskeyboard
; [display] mode (borderless, the default, when nothing else is ticked); the launcher's --display changes it later
Filename: "{app}\kz2-install.ini"; Section: "display"; Key: "mode"; String: "windowed"; Tasks: displaywindowed
Filename: "{app}\kz2-install.ini"; Section: "display"; Key: "mode"; String: "fullscreen"; Tasks: displayfullscreen
Filename: "{app}\kz2-install.ini"; Section: "display"; Key: "mode"; String: "borderless"; Tasks: not displaywindowed and not displayfullscreen

[Icons]
Name: "{group}\{#AppDirName}"; Filename: "{app}\{#LauncherExe}"; WorkingDir: "{app}"
; --repair: launch.py checks the install against manifest.json, re-runs the game-file checks, rebuilds what changed
Name: "{group}\Verify and rebuild"; Filename: "{app}\{#LauncherExe}"; Parameters: "--repair"; WorkingDir: "{app}"
; --controls: asks Original (default) or Modern pad layout, writes [controls] layout in kz2-install.ini
Name: "{group}\Controls"; Filename: "{app}\{#LauncherExe}"; Parameters: "--controls"; WorkingDir: "{app}"
; --prompts: moves to the next button prompt set (Auto, PS3, PS4/PS5, Xbox, Keyboard), writes [controls] prompts
Name: "{group}\Button prompts"; Filename: "{app}\{#LauncherExe}"; Parameters: "--prompts"; WorkingDir: "{app}"
; --display: moves to the next display mode (Windowed, Borderless, Fullscreen), writes [display] mode
Name: "{group}\Display"; Filename: "{app}\{#LauncherExe}"; Parameters: "--display"; WorkingDir: "{app}"
; --online: the Online settings window (Off, re-psn or a community server; launch.py, online_dialog.py, D56). It writes
; repsn.ini and community.ini in the shared folder %APPDATA%\PS3Recomp (every port's; never removed by this uninstaller)
; or {app}\shared for a portable install (the player's settings, kept like keybinds.ini)
Name: "{group}\Online settings"; Filename: "{app}\{#LauncherExe}"; Parameters: "--online"; WorkingDir: "{app}"
; --support-package: one zip of the logs, crash reports, settings and system facts for a bug report, user folders and
; the PC name left out (launch.py, support.py; from Project Vekta, MIT); written to {app}\logs, nothing uploaded
Name: "{group}\Make a support package"; Filename: "{app}\{#LauncherExe}"; Parameters: "--support-package"; WorkingDir: "{app}"
Name: "{group}\Project page"; Filename: "{#SiteURL}"
Name: "{group}\Uninstall {#AppDirName}"; Filename: "{uninstallexe}"; IconFilename: "{app}\kz2-uninstall.ico"
Name: "{autodesktop}\{#AppDirName}"; Filename: "{app}\{#LauncherExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#LauncherExe}"; Description: "Start {#AppDirName}"; Flags: nowait postinstall skipifsilent; Check: BuildSucceeded
Filename: "{code:InstallLogPath}"; Description: "Open the install log"; Flags: shellexec postinstall skipifsilent unchecked
Filename: "{#ProjectURL}/issues"; Description: "Report a problem (attach the install log)"; Flags: shellexec postinstall skipifsilent unchecked; Check: BuildBroke
Filename: "{#SiteURL}"; Description: "Open the project page ({#SiteText})"; Flags: shellexec postinstall skipifsilent unchecked

[UninstallDelete]
; Every {app} line runs only in a folder this setup owns (Check: OwnedDir; the [InstallDelete] lines too): an empty or
; new folder, or an earlier Project Pyrrhus install. InstallDirProblem refuses any other non-empty folder. A folder
; deleted whole also needs no junction or symbolic link on its way (OwnedSub, DataSub: NoLinkOnWay).
; The generated derivative goes with the port; the player's dump, update and RPCS3 folder are never touched.
Type: filesandordirs; Name: "{app}\build"; Check: OwnedSub('build')
Type: filesandordirs; Name: "{app}\logs"; Check: OwnedSub('logs')
; The update packages downloaded from Sony (update_get.py: update-fetch\<title id>\, and RPCS3's install notes there)
Type: filesandordirs; Name: "{app}\update-fetch"; Check: OwnedSub('update-fetch')
; The game's writable VFS root (launch.py ensure_vfs; from 0.1.8 the cache root, launch.py cache_root, and link-free: an update
; drops the link, the folder with the player's caches stays, the recorded alt folder too). Before: vfs\PS3_GAME is a directory junction to the
; player's dump and is removed as a link by CurUninstallStepChanged(usUninstall) before this list runs; nothing
; here recurses into vfs itself, so the dump is never reached even when the junction could not be removed.
; RemoveVfsFolders (CurUninstallStepChanged) deletes each VFS folder whole once its links are gone; these lines are
; what is left to do when a link could not be removed.
Type: filesandordirs; Name: "{app}\vfs\psarc-cache"; Check: OwnedSub('vfs\psarc-cache')
Type: filesandordirs; Name: "{app}\vfs\cache"; Check: OwnedSub('vfs\cache')
Type: files; Name: "{app}\vfs\link.json"; Check: OwnedDir
Type: dirifempty; Name: "{app}\vfs"; Check: OwnedDir
; The second VFS place (launch.py alt_vfs_root, issue #20), one per install: {localappdata}\{#AppDirName}\vfs-<key>
; (InstallKey), used when the install folder's drive cannot hold the link; removed by RemoveVfsFolders like the one
; above. Only the folder itself goes once the last install's place is gone.
Type: dirifempty; Name: "{localappdata}\{#AppDirName}"
; Portable layout: the runtime's caches sit in the install folder (saves: AskDeleteSaves).
Type: filesandordirs; Name: "{app}\cache"; Check: OwnedSub('cache')
Type: files; Name: "{app}\kz2-install.ini"; Check: OwnedDir
; version.ini (launch.py write_version_ini): what the game's menu shows, rewritten at each start; not
; a setting, so it goes either way (in {app} when portable, else in the data folder below).
Type: files; Name: "{app}\version.ini"; Check: OwnedDir
Type: files; Name: "{app}\version.ini.tmp"; Check: OwnedDir
Type: files; Name: "{app}\kz2-uninstall.ico"; Check: OwnedDir
; What the launcher and firstrun.py write into {app} that Inno did not install (adapted from Project Helghast, KZ3
; Project Helghast v0.1.1: an uninstall left the folder behind): the first-run log the launcher names (launch.FIRSTRUN_LOG) with its
; time-stamped earlier copies (firstrun.rotate), and a setup log written here. tools/release/test_uninstall_covers.py
; keeps this list complete.
Type: files; Name: "{app}\{#FileBase}-firstrun*.log"; Check: OwnedDir
Type: files; Name: "{app}\{#SetupBase}*.log"; Check: OwnedDir
; A decrypted disc ISO's files, copied out of it by firstrun.py (iso_dest: {app}\game\disc). The player's ISO itself
; stays where it is, so this copy goes with the port (vfs\PS3_GAME, the link to it, is removed first).
Type: filesandordirs; Name: "{app}\game"; Check: OwnedSub('game')
; KZ3's uninstall test: Python's byte-code caches (kz2-setup\release\__pycache__, written when the launcher imports
; firstrun.py) kept the install folder alive, and caches in the data folder outlived a "keep my saves" answer.
; Caches are not saves: they go either way; gamedata stays unless asked.
Type: filesandordirs; Name: "{app}\kz2-setup"; Check: OwnedSub('kz2-setup')
; The VM kit pre-flight: the SPU lift imports the toolkit's scripts, leaving ps3recomp\tools\__pycache__ behind after
; an uninstall. The payload's own folders go whole (as [InstallDelete] replaces them whole).
Type: filesandordirs; Name: "{app}\ps3recomp"; Check: OwnedSub('ps3recomp')
Type: filesandordirs; Name: "{app}\port"; Check: OwnedSub('port')
Type: filesandordirs; Name: "{app}\toolchain"; Check: OwnedSub('toolchain')
Type: filesandordirs; Name: "{app}\re"; Check: OwnedSub('re')
Type: filesandordirs; Name: "{userappdata}\{#AppDirName}\cache"; Check: DataSub('cache')
; The runtime's shader cache and pipeline record (scratch\rsx_shader_cache_v*, pso-template-own.bin) and its debug
; dumps sit in scratch\ under the working folder: caches, not saves.
Type: filesandordirs; Name: "{userappdata}\{#AppDirName}\scratch"; Check: DataSub('scratch')
Type: filesandordirs; Name: "{app}\scratch"; Check: OwnedSub('scratch')
; vkd3d-proton's own cache when the launcher's VKD3D_SHADER_CACHE_PATH is not used (an older launcher, a direct start):
; vkd3d-proton.cache, or vkd3d-proton.kz2.exe.cache in newer Proton builds (seen with Proton GE in a Wine test)
Type: files; Name: "{userappdata}\{#AppDirName}\vkd3d-proton*.cache*"
; gameplay.ini (launch.py ensure_gameplay_ini, firstrun.py, an earlier change) is the player's settings file like keybinds.ini: kept
Type: files; Name: "{userappdata}\{#AppDirName}\version.ini"
Type: files; Name: "{userappdata}\{#AppDirName}\version.ini.tmp"
Type: files; Name: "{app}\vkd3d-proton*.cache*"; Check: OwnedDir
Type: dirifempty; Name: "{userappdata}\{#AppDirName}"

[Code]
var
  SourcePage: TInputOptionWizardPage;
  RpcsPage, DumpPage, UpdatePage: TInputDirWizardPage;
  EbootPage: TInputFileWizardPage;
  { the check page (install_check.py): every slot's state before the build; CheckState ok, warn, wrong or '' (the
    helper gave no result: the build's first step checks the files) }
  CheckPage: TWizardPage;
  CheckMemo: TNewMemo;
  CheckGoOn: TNewCheckBox;
  CheckState: String;
  { "Get the update from Sony" (update_get.py): the check page's button, shown when the update slot
    is missing or wrong; a No to the offer is remembered for this setup run (no second offer) }
  CheckGetUpd: TNewButton;
  FetchDeclined: Boolean;
  { the install folder this setup run downloaded into before installing (it then holds update-fetch\ only, and
    InstallDirProblem must still treat it as new: OnlyFetchDir) }
  FetchMadeDir: String;
  { Game paths used by the build: the pages' values, or what rpcs3_import.py found in the player's RPCS3 folder }
  DumpDir, UpdateDir, EbootFile, RpcsRoot: String;
  DumpInfo: TNewStaticText;
  DumpIsoBtn: TNewButton;
  TrilogyNoted: Boolean;
  RegionNoted: Boolean;
  AllowOutside, BuildSkipped: Boolean;
  BuildOK, BuildStopped: Boolean;
  StopBtn: TNewButton;
  StopFile: String;
  OurLog: String;
  { InstallDirProblem: the folder is empty, new or an earlier Project Pyrrhus install; the install-folder deletes need it }
  DirOwned: Boolean;
  { the same answer in the uninstaller (OwnedDir), taken once before the first delete }
  UninstOwned, UninstOwnedSet: Boolean;
  CheckBtn, ReleaseBtn: TNewButton;
  CheckLbl: TNewStaticText;
  ReleaseURL: String;
  { why the build stopped: firstrun.py's REASON lines after RESULT ok=0 in the status file (from Project Helghast PR #11) }
  BuildReason, BuildFailStep: String;
  { the EBOOT page's version test, once per picked file (hashing 16 MB on every page change would stall the wizard) }
  EbootTested, EbootTestResult, EbootTableText: String;
  { RunHelper (issue #22): one marquee page for every helper wait, a counter for unique result files, the vcheck
    Python extracted once, and the EBOOT hash the --eboot-kind run gave (so the version test does not hash again) }
  HelperPage: TOutputMarqueeProgressWizardPage;
  HelperSeq: Integer;
  VcheckReady: Boolean;
  EbootHashPath, EbootHashValue: String;
  { the helper's E1/H1 verdict on that file (rpcs3_import --identify: firstrun_check.check_eboot_elf and the shared
    EBOOT id table): level OK, WARN or FAIL and the check's text; empty Path = no verdict (the helper did not run) }
  EbootVerdictPath, EbootVerdictLevel, EbootVerdictText: String;

function LogName: String;
begin
  { <setup name>.log, e.g. Project-Pyrrhus-setup.log next to the started setup.exe }
  Result := ChangeFileExt(ExtractFileName(ExpandConstant('{srcexe}')), '.log');
end;

function InstallLogPath(Param: String): String;
begin
  if OurLog <> '' then Result := OurLog
  else Result := AddBackslash(ExpandConstant('{src}')) + LogName;
end;

function BuildSucceeded: Boolean;
begin
  Result := BuildOK or not WizardIsTaskSelected('buildnow');
end;

function BuildFailed: Boolean;
begin
  Result := not BuildSucceeded;
end;

{ "Report a problem" on the finish page: a failed build, not one the player stopped }
function BuildBroke: Boolean;
begin
  Result := BuildFailed and not BuildStopped;
end;

function Field(Line, Key: String): String;
var
  P: Integer;
begin
  Result := '';
  P := Pos(' ' + Key + '=', Line);
  if P = 0 then Exit;
  Result := Copy(Line, P + Length(Key) + 2, MaxInt);
  P := Pos(' ', Result);
  if P > 0 then Result := Copy(Result, 1, P - 1);
end;

procedure OpenURL(URL: String);
var
  ErrorCode: Integer;
begin
  ShellExec('open', URL, '', '', SW_SHOWNORMAL, ewNoWait, ErrorCode);
end;

procedure ReleaseClick(Sender: TObject);
begin
  { The download happens in the browser, from the release page, on the player's own click. }
  if ReleaseURL <> '' then OpenURL(ReleaseURL);
end;

{ The bundled Python and the helper scripts in the temp folder's vcheck, for the pages before anything is installed: extracted
  once per run (they sit at the start of the solid stream, [Files]) }
function VcheckExtracted: Boolean;
begin
  if not VcheckReady then
    try
      ExtractTemporaryFiles('{tmp}\vcheck\*');
      VcheckReady := True;
    except
      Log('vcheck: could not extract the bundled Python (' + GetExceptionMessage + ')');
    end;
  Result := VcheckReady;
end;

function TickCount: Cardinal;
  external 'GetTickCount@kernel32.dll stdcall';

{ A result file no earlier run writes to: a helper given up on at its time limit may still finish later, and must not
  answer the next question }
function HelperResFile(Base: String): String;
begin
  HelperSeq := HelperSeq + 1;
  Result := ExpandConstant('{tmp}\') + Base + '-' + IntToStr(HelperSeq) + '.txt';
end;

{ Runs one bundled Python helper hidden without stopping the window (issue #22: Exec with ewWaitUntilTerminated
  stops the wizard's message loop, so on a slow or sleeping drive Windows marks the window "Not responding" until the
  helper ends). Started with ewNoWait like RunBuild; the wait polls for ResFile in 100 ms slices on a marquee page
  whose Animate processes the window's messages. Every helper writes ResFile whole with one rename as its last act
  (rpcs3_import._write, version_check --result-file), and writes status=error on an unexpected error, so the file's
  presence is the end. Name and the time taken go to the install log, never the arguments (they hold the player's
  paths). True = ResFile is there; False = it could not start or gave no result within TimeoutSec. }
function RunHelper(Name, Exe, Params, WorkDir, ResFile, Caption: String; TimeoutSec: Integer): Boolean;
var
  RC: Integer;
  T0, Ms: Cardinal;
begin
  Result := False;
  DeleteFile(ResFile);
  T0 := TickCount;
  if not Exec(Exe, Params, WorkDir, SW_HIDE, ewNoWait, RC) then begin
    Log('helper ' + Name + ': could not start (' + SysErrorMessage(RC) + ')');
    Exit;
  end;
  if HelperPage = nil then
    HelperPage := CreateOutputMarqueeProgressPage('Please wait', 'This takes a moment, longer on a slow drive.');
  HelperPage.SetText(Caption, '');
  HelperPage.Show;
  try
    repeat
      HelperPage.Animate;
      Sleep(100);
      Ms := TickCount - T0;
    until FileExists(ResFile) or (Ms >= TimeoutSec * 1000);
    Result := FileExists(ResFile);
  finally
    HelperPage.Hide;
  end;
  if Result then
    Log(Format('helper %s: done in %d.%d s', [Name, Ms div 1000, (Ms mod 1000) div 100]))
  else
    Log(Format('helper %s: no result after %d s (given up; the wizard goes on as if it had not run)', [Name, TimeoutSec]));
end;

procedure CheckNowClick(Sender: TObject);
var
  Py, Script, Res, L, Status: String;
  Lines: TArrayOfString;
begin
  { One click = consent for one check. Nothing is sent but the request (version_check.py docstring). }
  CheckBtn.Enabled := False;
  CheckLbl.Caption := 'Asking GitHub...';
  WizardForm.Refresh;
  { ASSUMPTION: ExtractTemporaryFiles keeps the entries' relative folders under the temp folder (Inno 6 help); untested. }
  Py := ExpandConstant('{tmp}\vcheck\python\python.exe');
  Script := ExpandConstant('{tmp}\vcheck\version_check.py');
  Res := HelperResFile('vcheck');
  L := '';
  { 8 s per network wait in the helper; 30 s in all covers a name lookup that hangs (urllib's timeout does not) }
  if VcheckExtracted and RunHelper('version check', Py, '"' + Script + '" --current "{#AppVersion}" --timeout 8 ' +
       '--result-file "' + Res + '"', '', Res, 'Asking GitHub for the latest version...', 30) then
    if LoadStringsFromFile(Res, Lines) and (GetArrayLength(Lines) >= 1) then L := Lines[0];
  { The one log line (merged into the install log next to setup.exe); offline is not an error dialog. }
  if L = '' then L := 'VERSION status=error (the check could not run)';
  Log('version check: ' + L);
  Status := Field(L, 'status');
  if Status = 'newer' then begin
    ReleaseURL := Field(L, 'url');
    if (ReleaseURL = '') or (ReleaseURL = '-') then ReleaseURL := '{#ProjectURL}/releases';
    CheckLbl.Caption := 'Version ' + Field(L, 'latest') + ' is out (this setup is {#AppVersion}).';
    ReleaseBtn.Visible := True;
  end else if Status = 'current' then
    CheckLbl.Caption := 'This is the latest version ({#AppVersion}).'
  else
    CheckLbl.Caption := 'GitHub did not answer (offline or blocked). Nothing else changes.';
  CheckBtn.Enabled := True;
end;

procedure ShowBuildError;
var
  R: Integer;
  Why, Again: String;
begin
  { Shown while the build page is still up (its header, not "Installing", behind it). Three labels
    for Yes/No/Cancel: the third is "Close" (KZ3 wizard test). The failing step's own reason comes first, the same
    text as the log (from Project Helghast PR #11: the box said only where the log is). }
  Why := '';
  if BuildReason <> '' then Why := BuildReason + #13#10 + #13#10;
  if BuildFailStep = 'check' then
    Again := 'Fix this, then start {#AppName} again: it checks your game files first and asks again only for the ' +
      'ones that are wrong. To report it, attach this log on the issues page; it holds no personal folders and ' +
      'nothing of the game.'
  else
    Again := 'Start {#AppName} again: it resumes where it stopped. To report it, attach this log on the issues ' +
      'page; it holds no personal folders and nothing of the game.';
  repeat
    R := TaskDialogMsgBox('The build did not finish.',
      { A path has no spaces to wrap at: it ran past the dialog's edge (KZ3 wizard test); "Open log" opens it }
      Why + 'The log is at:' + #13#10 + MinimizePathName(InstallLogPath(''), WizardForm.Font, ScaleX(380)) + #13#10#13#10 +
      Again,
      mbError, MB_YESNOCANCEL, ['Open log', 'Report a problem', 'Close'], 0);
    if R = IDYES then OpenURL(InstallLogPath(''))
    else if R = IDNO then OpenURL('{#ProjectURL}/issues');
  until (R <> IDYES) and (R <> IDNO);
end;

const
  FR_PRIVATE = $10;
  HeadFont = 'Rajdhani';

var
  HeadFontFile: String;

function AddFontResourceEx(FileName: String; Flags: Cardinal; Reserved: Integer): Integer;
  external 'AddFontResourceExW@gdi32.dll stdcall';
function RemoveFontResourceEx(FileName: String; Flags: Cardinal; Reserved: Integer): Integer;
  external 'RemoveFontResourceExW@gdi32.dll stdcall';

{ Rajdhani Bold for the headings only; body text, buttons and pickers keep the Windows UI font
  for readability, DPI, high contrast and screen readers. Loaded for this process only (FR_PRIVATE). }
function InitializeSetup: Boolean;
var
  F: String;
begin
  Result := True;
  try
    ExtractTemporaryFile('Rajdhani-Bold.ttf');
    F := ExpandConstant('{tmp}\Rajdhani-Bold.ttf');
    if AddFontResourceEx(F, FR_PRIVATE, 0) > 0 then HeadFontFile := F;
  except
    HeadFontFile := '';
  end;
  if HeadFontFile <> '' then Log('headings font: Rajdhani loaded (private)')
  else Log('headings font: Rajdhani did not load; the headings keep the Windows UI font');
end;

procedure DeinitializeSetup;
begin
  if HeadFontFile <> '' then RemoveFontResourceEx(HeadFontFile, FR_PRIVATE, 0);
end;

procedure HeadingFont(F: TFont; Size: Integer);
begin
  F.Name := HeadFont;
  F.Style := [fsBold];
  if Size > 0 then F.Size := Size;
end;

procedure ApplyHeadingFonts;
begin
  if HeadFontFile = '' then Exit;
  { Rajdhani is set smaller than Segoe UI at the same point size (lower x-height); a few points more keeps the
    titles' visual size. ASSUMPTION: sizes checked in KZ3's Proton screenshots, not on Windows yet. }
  HeadingFont(WizardForm.WelcomeLabel1.Font, 0);
  HeadingFont(WizardForm.FinishedHeadingLabel.Font, 0);
  HeadingFont(WizardForm.PageNameLabel.Font, WizardForm.PageNameLabel.Font.Size + 2);
  { The label keeps the Windows font's height: at +2 pt Rajdhani's descenders (g, y, p) were cut off (KZ3 wizard
    test). Give it room above and below; the description moves down a little. }
  WizardForm.PageNameLabel.Top := WizardForm.PageNameLabel.Top - ScaleY(2);
  WizardForm.PageNameLabel.Height := WizardForm.PageNameLabel.Height + ScaleY(6);
  WizardForm.PageDescriptionLabel.Top := WizardForm.PageDescriptionLabel.Top + ScaleY(2);
end;

{ '' when the disc archive is there, as USRDIR\data_ps3.psarc or as the parts a FAT32 drive makes of a file over
  4 GiB (data_ps3.psarc.66600, .66601, ... in order, no gap; read as one file), else the message naming the missing
  file. Usr = the dump's USRDIR with a trailing backslash. As firstrun_check.py split_parts (from Project Helghast v0.1.3). }
function ArchiveProblem(Usr: String): String;
var
  N, K: Integer;
begin
  Result := '';
  if FileExists(Usr + 'data_ps3.psarc') then Exit;
  N := 66600;
  while FileExists(Usr + 'data_ps3.psarc.' + IntToStr(N)) do N := N + 1;
  if N > 66600 then begin
    { parts 66600 up to N-1 exist; a later one means the numbering has a gap at N }
    for K := N + 1 to N + 40 do
      if FileExists(Usr + 'data_ps3.psarc.' + IntToStr(K)) then begin
        Result := 'PS3_GAME\USRDIR\data_ps3.psarc.' + IntToStr(N) + ' is missing (the archive is split into parts ' +
          'data_ps3.psarc.66600, .66601, ... that must be numbered without a gap).';
        Exit;
      end;
    Exit;
  end;
  for K := 66601 to 66640 do
    if FileExists(Usr + 'data_ps3.psarc.' + IntToStr(K)) then begin
      Result := 'PS3_GAME\USRDIR\data_ps3.psarc.66600 is missing (the archive is split into parts ' +
        'data_ps3.psarc.66600, .66601, ... that must be numbered without a gap).';
      Exit;
    end;
  Result := 'PS3_GAME\USRDIR\data_ps3.psarc is missing.';
end;

{ True when Dir is OneDrive's folder or inside it (the OneDrive, OneDriveConsumer and OneDriveCommercial environment
  variables, case-insensitive prefix match on whole path components; silent installs too). Adapted from Project
  Helghast (the Killzone 3 PC port, same author, MIT), Project Helghast v0.1.2; the same rule as firstrun_check.py O1. }
function InOneDrive(Dir: String): Boolean;
var
  D, B: String;
  I: Integer;
  Vars: array of String;
begin
  Result := False;
  D := Lowercase(RemoveBackslashUnlessRoot(Dir));
  SetArrayLength(Vars, 3);
  Vars[0] := 'OneDrive';
  Vars[1] := 'OneDriveConsumer';
  Vars[2] := 'OneDriveCommercial';
  for I := 0 to 2 do begin
    B := Lowercase(RemoveBackslashUnlessRoot(GetEnv(Vars[I])));
    if (B <> '') and ((D = B) or (Pos(B + '\', D) = 1)) then
      Result := True;
  end;
end;

{ True when Dir has a character the build's CMake cannot take in a path: '[' or ']' (CMake's list bracket rule) or ';'
  (its list separator); the build would fail at the compiler check. The same failure reported on Project Helghast
  (#20); the same rule as firstrun_check.py P1. }
function HasBadPathChar(Dir: String): Boolean;
begin
  Result := (Pos('[', Dir) > 0) or (Pos(']', Dir) > 0) or (Pos(';', Dir) > 0);
end;

{ True when Dir holds nothing (or does not exist). }
function DirIsEmpty(Dir: String): Boolean;
var
  R: TFindRec;
begin
  Result := True;
  if FindFirst(AddBackslash(Dir) + '*', R) then begin
    try
      repeat
        if (R.Name <> '.') and (R.Name <> '..') then begin
          Result := False;
          Break;
        end;
      until not FindNext(R);
    finally
      FindClose(R);
    end;
  end;
end;

{ True when Dir is a Project Pyrrhus install: our marker file, or an install from before the marker (every installer
  since the first, b86025b0, put kz2-setup\release\firstrun.py there), or the launcher exe with a kz2-install.ini
  that names a game folder ([paths] dump, WritePaths). A launcher exe next to some manifest.json is not enough. }
function DirIsOurs(Dir: String): Boolean;
var
  D: String;
begin
  D := AddBackslash(Dir);
  Result := FileExists(D + '{#OwnedMarker}') or FileExists(D + 'kz2-setup\release\firstrun.py') or
    (FileExists(D + '{#LauncherExe}') and IniKeyExists('paths', 'dump', D + 'kz2-install.ini'));
end;

{ True when Path itself (not what it points to) is a junction, a symbolic link or another reparse point. No recursive
  delete goes through one, so a link to the player's own folder never takes that folder with it. }
function IsReparse(Path: String): Boolean;
var
  R: TFindRec;
begin
  Result := False;
  if FindFirst(RemoveBackslashUnlessRoot(Path), R) then begin
    try
      { $400 = FILE_ATTRIBUTE_REPARSE_POINT (a local const section does not compile in Pascal Script: ISCC 6.7.3 }
      {   "'BEGIN' expected", the 2026-11-26 compile) }
      Result := (R.Attributes and $400) <> 0;
    finally
      FindClose(R);
    end;
  end;
end;

{ True when no folder from Base down to Base\Rel (Rel: "build", "vfs\cache") is a reparse point (IsReparse). }
function NoLinkOnWay(Base, Rel: String): Boolean;
var
  P, Rest: String;
  I: Integer;
begin
  Result := True;
  P := RemoveBackslashUnlessRoot(Base);
  Rest := Rel;
  while Rest <> '' do begin
    I := Pos('\', Rest);
    if I = 0 then begin
      P := P + '\' + Rest;
      Rest := '';
    end else begin
      P := P + '\' + Copy(Rest, 1, I - 1);
      Rest := Copy(Rest, I + 1, Length(Rest));
    end;
    if IsReparse(P) then begin
      Log('kept (a junction or symbolic link, never followed): ' + P);
      Result := False;
      Exit;
    end;
  end;
end;

{ Check: of every install-folder line in [InstallDelete] and [UninstallDelete]: set by PrepareToInstall, true only for an
  empty or new folder or one of ours, so neither an install nor an uninstall deletes files this setup did not make. }
function OwnedDir: Boolean;
begin
  if IsUninstaller then begin
    { the uninstaller decides once, before anything is removed (the marker or the launcher is still there) }
    if not UninstOwnedSet then begin
      UninstOwned := DirIsOurs(ExpandConstant('{app}'));
      UninstOwnedSet := True;
    end;
    Result := UninstOwned;
  end else
    Result := DirOwned;
end;

{ Check: of every [InstallDelete] and [UninstallDelete] line that deletes an install-folder folder whole: the folder is
  ours (OwnedDir) and no folder on the way is a junction or symbolic link (NoLinkOnWay). }
function OwnedSub(Rel: String): Boolean;
begin
  Result := OwnedDir and NoLinkOnWay(ExpandConstant('{app}'), Rel);
end;

{ Check: the same for a folder in the per-user data folder (Roaming AppData, Project Pyrrhus). }
function DataSub(Rel: String): Boolean;
begin
  Result := NoLinkOnWay(ExpandConstant('{userappdata}\{#AppDirName}'), Rel);
end;

{ True when Dir has a character outside ASCII (an accented Windows user name in the default folder, say) }
function HasNonAscii(Dir: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to Length(Dir) do
    if Ord(Dir[I]) > 127 then begin
      Result := True;
      Exit;
    end;
end;

{ '' or a warning for the folder page (firstrun_check.py P2, the same words): letters outside A to Z are not tested
  with the build. Not a refusal: the default folder holds the Windows user name, so many players would be shut out. }
function InstallDirNote(Dir: String): String;
begin
  Result := '';
  if HasNonAscii(Dir) then
    Result := 'The folder ' + RemoveBackslashUnlessRoot(Dir) + ' has letters outside A to Z in its path. The build ' +
      'is not tested with them and may stop. If it does, install again into a folder whose path has only A to Z, ' +
      'digits, spaces and - _ . ( ), for example C:\Games\{#AppDirName}.' + #13#10 + #13#10 + 'Use this folder anyway?';
end;

{ '' when Dir (the final install folder) is acceptable, else the reason }
{ True when Dir is the folder this setup run downloaded the update into (FetchMadeDir) and it holds nothing but that
  download (update-fetch): still an empty folder for InstallDirProblem. Any other entry = not ours. }
function OnlyFetchDir(Dir: String): Boolean;
var
  R: TFindRec;
begin
  Result := (FetchMadeDir <> '') and (CompareText(AddBackslash(Dir), AddBackslash(FetchMadeDir)) = 0);
  if Result and FindFirst(AddBackslash(Dir) + '*', R) then begin
    try
      repeat
        if (R.Name <> '.') and (R.Name <> '..') and (CompareText(R.Name, 'update-fetch') <> 0) then Result := False;
      until not FindNext(R);
    finally
      FindClose(R);
    end;
  end;
end;

function InstallDirProblem(Dir: String): String;
var
  D: String;
begin
  Result := '';
  D := RemoveBackslashUnlessRoot(Dir);
  if DirExists(D) and not DirIsEmpty(D) and not DirIsOurs(D) and not OnlyFetchDir(D) then begin
    Result := 'The folder ' + D + ' already holds files that are not from {#AppDirName}. Setup installs only into an ' +
      'empty or new folder, or over an earlier {#AppDirName} install, so that installing, updating or uninstalling ' +
      'never deletes files it did not put there. Choose an empty or new folder (the default, ' +
      '%LOCALAPPDATA%\Programs\{#AppDirName}, is fine).';
    Exit;
  end;
  if InOneDrive(D) then
    Result := 'The folder ' + D + ' is inside OneDrive, which syncs the build''s thousands of files while it runs ' +
      'and locks them. Choose a folder outside OneDrive (the default, %LOCALAPPDATA%\Programs\{#AppDirName}, is fine).'
  else if HasBadPathChar(D) then
    Result := 'The folder ' + D + ' has [, ] or ; in its path, which the game''s build (CMake) cannot handle. ' +
      'Choose a folder without them (the default, %LOCALAPPDATA%\Programs\{#AppDirName}, is fine).';
end;

{ Before any file is written, for the wizard and for silent installs with /DIR= alike (a silent install never clicks
  Next on the folder page) }
{ Dump and update pages (adapted from Project Helghast v0.1.2): a pick one or two levels too deep is stepped
  up, and the disc's TITLE_ID is read from PARAM.SFO and named. Quick checks only; firstrun_check.py (D1-D3, U1-U3,
  E1) runs as the build's first step and repeats them. }
function EndsWithName(Dir, Name: String): Boolean;
begin
  Result := CompareText(ExtractFileName(RemoveBackslashUnlessRoot(Dir)), Name) = 0;
end;

{ The pick is a decrypted disc ISO: an existing file whose name ends in .iso (adapted from Project Helghast, KZ3
  v0.1.2). The page does not open it (Pascal here cannot seek in a 7 GB file); firstrun_check.py reads the image's
  PARAM.SFO, EBOOT.BIN and data_ps3.psarc in the first build step and says "this ISO is encrypted; use a decrypted
  dump" or what else is wrong, then firstrun.py copies its game files into the install folder (game\disc). }
function IsIsoPick(Path: String): Boolean;
begin
  Path := Trim(Path);
  Result := (Path <> '') and (CompareText(ExtractFileExt(Path), '.iso') = 0) and FileExists(Path) and not DirExists(Path);
end;

{ What a wrong folder holds, for the page messages: 'it holds 3 folders and 1 files', 'it is empty' or 'there is no
  such folder' (from Project Helghast PR #14) }
function FolderSummary(Dir: String): String;
var
  FR: TFindRec;
  NDirs, NFiles: Integer;
begin
  if not DirExists(Dir) then begin
    Result := 'there is no such folder';
    Exit;
  end;
  NDirs := 0;
  NFiles := 0;
  if FindFirst(AddBackslash(Dir) + '*', FR) then begin
    try
      repeat
        if (FR.Name <> '.') and (FR.Name <> '..') then begin
          if (FR.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then NDirs := NDirs + 1 else NFiles := NFiles + 1;
        end;
      until not FindNext(FR);
    finally
      FindClose(FR);
    end;
  end;
  if NDirs + NFiles = 0 then Result := 'it is empty'
  else Result := 'it holds ' + IntToStr(NDirs) + ' folders and ' + IntToStr(NFiles) + ' files';
end;

{ The first subfolder of Dir that holds Rel (PS3_GAME\PARAM.SFO, PARAM.SFO), else '': a pick one level too high
  (from Project Helghast PR #14) }
function SubWith(Dir, Rel: String): String;
var
  FR: TFindRec;
  More: Boolean;
begin
  Result := '';
  if not DirExists(Dir) then Exit;
  if FindFirst(AddBackslash(Dir) + '*', FR) then begin
    try
      More := True;
      while More and (Result = '') do begin
        if (FR.Name <> '.') and (FR.Name <> '..') and ((FR.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
           FileExists(AddBackslash(Dir) + FR.Name + '\' + Rel) then
          Result := AddBackslash(Dir) + FR.Name;
        More := FindNext(FR);
      end;
    finally
      FindClose(FR);
    end;
  end;
end;

{ A pick of PS3_GAME or PS3_GAME\USRDIR becomes the folder that holds PS3_GAME (as firstrun_check.py resolve_dump) }
function ResolveDump(Dir: String): String;
var
  D: String;
begin
  D := RemoveBackslashUnlessRoot(Trim(Dir));
  Result := D;
  if IsIsoPick(D) then Exit;
  if (D = '') or FileExists(AddBackslash(D) + 'PS3_GAME\PARAM.SFO') then Exit;
  if EndsWithName(D, 'USRDIR') and EndsWithName(ExtractFileDir(D), 'PS3_GAME') then D := ExtractFileDir(D);
  if EndsWithName(D, 'PS3_GAME') then begin
    D := RemoveBackslashUnlessRoot(ExtractFileDir(D));
    if FileExists(AddBackslash(D) + 'PS3_GAME\PARAM.SFO') then Result := D;
  end;
end;

{ A pick of USRDIR inside the update folder becomes the update folder (as firstrun_check.py resolve_update) }
function ResolveUpdate(Dir: String): String;
var
  D: String;
begin
  D := RemoveBackslashUnlessRoot(Trim(Dir));
  Result := D;
  if (D <> '') and EndsWithName(D, 'USRDIR') and FileExists(AddBackslash(ExtractFileDir(D)) + 'PARAM.SFO') then
    Result := RemoveBackslashUnlessRoot(ExtractFileDir(D));
end;

{ Little-endian integer of Bytes bytes at the 0-based offset P of S; 0 past the end (the same reader as
  firstrun_check.py read_sfo) }
function SfoInt(S: AnsiString; P, Bytes: Integer): Integer;
var
  B: Integer;
begin
  Result := 0;
  if (P < 0) or (P + Bytes > Length(S)) then Exit;
  for B := Bytes - 1 downto 0 do Result := Result * 256 + Ord(S[P + B + 1]);
end;

{ A NUL-terminated string at the 0-based offset P of S, at most Max bytes }
function SfoText(S: AnsiString; P, Max: Integer): String;
var
  I: Integer;
begin
  Result := '';
  I := P + 1;
  while (I <= Length(S)) and (I <= P + Max) and (Ord(S[I]) <> 0) do begin
    Result := Result + Chr(Ord(S[I]));
    I := I + 1;
  end;
end;

{ One field of a PARAM.SFO (magic NUL P S F, key table start at 8, data table start at 12, entry count at 16, 16-byte
  entries from 20: key offset u16, format u16, length u32, max length u32, data offset u32); '' when absent }
function SfoField(Path, Key: String): String;
var
  S: AnsiString;
  KT, DT, N, I, E: Integer;
begin
  Result := '';
  if not LoadStringFromFile(Path, S) then Exit;
  if (Length(S) < 20) or (Ord(S[1]) <> 0) or (Ord(S[2]) <> 80) or (Ord(S[3]) <> 83) or (Ord(S[4]) <> 70) then Exit;
  KT := SfoInt(S, 8, 4);
  DT := SfoInt(S, 12, 4);
  N := SfoInt(S, 16, 4);
  if N > 200 then N := 200;
  for I := 0 to N - 1 do begin
    E := 20 + 16 * I;
    if SfoText(S, KT + SfoInt(S, E, 2), 32) = Key then begin
      Result := SfoText(S, DT + SfoInt(S, E + 12, 4), SfoInt(S, E + 4, 4));
      Exit;
    end;
  end;
end;

function DiscSfo(Dump: String): String;
begin
  Result := AddBackslash(Dump) + 'PS3_GAME\PARAM.SFO';
end;

{ The Killzone Trilogy disc: its PS3_GAME is Killzone 2 itself (BCUS98116) with disc VERSION 02.00 (ASSUMPTION from
  Project Helghast's read-only survey of that disc; untested here), so it is named, not refused }
function IsTrilogy(Dump: String): Boolean;
begin
  Result := SfoField(DiscSfo(Dump), 'VERSION') = '02.00';
end;

{ The Killzone 2 title ids, as firstrun_check.py TITLE_IDS (REGIONS): the US disc (tested; the Trilogy's PS3_GAME
  carries the same id, VERSION 02.00) and the European, Asian and Japanese discs (D53: accepted, untested). A folder
  hint offers only these as the disc dump }
function KnownDiscId(Id: String): Boolean;
begin
  Result := (Id = 'BCUS98116') or (Id = 'BCES00081') or (Id = 'BCAS20066') or (Id = 'BCJS30032');
end;

{ 'US', 'European', 'Asian' or 'Japanese' for a Killzone 2 title id (firstrun_check.py REGIONS adj), else '' }
function RegionAdj(Id: String): String;
begin
  if Id = 'BCUS98116' then Result := 'US'
  else if Id = 'BCES00081' then Result := 'European'
  else if Id = 'BCAS20066' then Result := 'Asian'
  else if Id = 'BCJS30032' then Result := 'Japanese'
  else Result := '';
end;

{ The first subfolder of Dir whose PS3_GAME\PARAM.SFO has one of our title ids (KnownDiscId), else '': other games'
  dumps on a drive root are not offered (from Project Helghast PR #17; as firstrun_check.py looks_like_disc) }
function SubDisc(Dir: String): String;
var
  FR: TFindRec;
  More: Boolean;
begin
  Result := '';
  if not DirExists(Dir) then Exit;
  if FindFirst(AddBackslash(Dir) + '*', FR) then begin
    try
      More := True;
      while More and (Result = '') do begin
        if (FR.Name <> '.') and (FR.Name <> '..') and ((FR.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
           KnownDiscId(SfoField(DiscSfo(AddBackslash(Dir) + FR.Name), 'TITLE_ID')) then
          Result := AddBackslash(Dir) + FR.Name;
        More := FindNext(FR);
      end;
    finally
      FindClose(FR);
    end;
  end;
end;

{ '' when the folder holds a Killzone 2 disc (KnownDiscId) with its archive, else the message; Id = the title id
  found ('' when none) }
{ Added 2026-11-26 (as firstrun_check.py single_iso): a disc pick that is a folder with no PS3_GAME and exactly one .iso file
  in it -> that file's path; else ''. The dump page offers it with one Yes (a player picked the folder of their ISO). }
function SingleIso(Dir: String): String;
var
  R: TFindRec;
  N: Integer;
  F: String;
begin
  Result := '';
  if (Dir = '') or not DirExists(Dir) or DirExists(AddBackslash(Dir) + 'PS3_GAME') then Exit;
  N := 0;
  F := '';
  if FindFirst(AddBackslash(Dir) + '*.iso', R) then begin
    try
      repeat
        { FindFirst's *.iso also matches a short 8.3 name (KZ2DIS~1.ISO for a longer extension such as .isox): only a
          long name that itself ends in .iso counts, as single_iso in firstrun_check.py }
        if ((R.Attributes and FILE_ATTRIBUTE_DIRECTORY) = 0) and (CompareText(ExtractFileExt(R.Name), '.iso') = 0) then begin
          N := N + 1;
          F := R.Name;
        end;
      until not FindNext(R);
    finally
      FindClose(R);
    end;
  end;
  if N = 1 then Result := AddBackslash(Dir) + F;
end;

{ dev_hdd0\game\<id> for the update hints, as firstrun_check.py game_dir: the player's own disc's title id when the
  dump page found one in PS3_GAME\PARAM.SFO; for a disc ISO the setup does not read the image (firstrun_check.py
  own_disc_id does, in the build's first check, and names the id then), so the hint says so; else the same
  placeholder as firstrun_check.py. }
function GameDirHint(Dump: String): String;
var
  Id: String;
begin
  if IsIsoPick(Dump) then begin
    Result := 'dev_hdd0\game\<your disc''s title id> (the build''s first check reads it from your ISO and names it)';
    Exit;
  end;
  Id := SfoField(DiscSfo(Dump), 'TITLE_ID');
  if KnownDiscId(Id) then Result := 'dev_hdd0\game\' + Id
  else Result := 'dev_hdd0\game\<your disc''s title id>';
end;

function DumpProblem(Dir: String; var Id: String): String;
var
  Title, Sub: String;
begin
  Id := '';
  Result := '';
  if IsIsoPick(Dir) then Exit
  else if (CompareText(ExtractFileExt(Dir), '.iso') = 0) and not DirExists(Dir) then
    Result := 'The ISO file ' + Dir + ' was not found.'
  else if not DirExists(AddBackslash(Dir) + 'PS3_GAME') then begin
    { Project Helghast PR #14: say what is there (a drive root given as the dump read as an EBOOT problem), where
      PS3_GAME is when it is one folder down, and an update folder given as the dump (as firstrun_check.py disc_found) }
    Result := Dir + ' holds no PS3_GAME folder (' + FolderSummary(Dir) + ')';
    Sub := SubDisc(Dir);
    if Sub <> '' then Result := Result + '; PS3_GAME is one folder down: pick ' + Sub;
    if (FileExists(AddBackslash(Dir) + 'PARAM.SFO') and FileExists(AddBackslash(Dir) + 'USRDIR\EBOOT.BIN')) or
       FileExists(AddBackslash(Dir) + 'USRDIR\added_data_ps3.psarc') then
      Result := Result + '. It looks like the 1.29 update folder: give it as the update, and the disc dump here';
    Result := Result + '. Select the folder that holds PS3_GAME (picking PS3_GAME itself also works), or a ' +
      'decrypted .iso file (picked as a file).';
  end else if not FileExists(DiscSfo(Dir)) then
    Result := 'This folder does not look like a Killzone 2 disc dump: PS3_GAME\PARAM.SFO is missing. Select the ' +
      'folder that holds PS3_GAME (picking PS3_GAME itself also works), or a decrypted .iso file.'
  else begin
    Id := SfoField(DiscSfo(Dir), 'TITLE_ID');
    Title := SfoField(DiscSfo(Dir), 'TITLE');
    if Id = '' then
      Result := 'PS3_GAME\PARAM.SFO in this folder has no readable TITLE_ID, so it is not a game dump.'
    else if not KnownDiscId(Id) then
      Result := 'This is ' + Id + ' (' + Title + '), not Killzone 2. The port needs a Killzone 2 disc: ' +
        'BCUS98116 (US), BCES00081 (Europe), BCAS20066 (Asia) or BCJS30032 (Japan); other releases are not supported.'
    else
      Result := ArchiveProblem(AddBackslash(Dir) + 'PS3_GAME\USRDIR\');
    if KnownDiscId(Id) and (Result <> '') then
      Result := 'This is Killzone 2 (' + Id + ') but the dump is incomplete: ' + Result + ' Copy the dump again.';
  end;
end;

{ '' when the update's PARAM.SFO names the disc's TITLE_ID (as firstrun_check.py U1), else the message. A disc of
  one region with another region's update is a mixed set: each disc needs its own region's update }
function UpdateIdProblem(Dir, DiscId: String): String;
var
  Id: String;
begin
  Result := '';
  Id := SfoField(AddBackslash(Dir) + 'PARAM.SFO', 'TITLE_ID');
  if Id = '' then
    Result := 'The update''s PARAM.SFO has no readable TITLE_ID.'
  else if (DiscId <> '') and (Id <> DiscId) and (RegionAdj(Id) <> '') and (RegionAdj(DiscId) <> '') then
    Result := 'This is the ' + RegionAdj(Id) + ' update (' + Id + '), but the disc dump is the ' + RegionAdj(DiscId) +
      ' disc (' + DiscId + '). Each disc needs the 1.29 update of its own region: pick the ' + RegionAdj(DiscId) +
      ' update (dev_hdd0\game\' + DiscId + '), or use the ' + RegionAdj(Id) + ' disc with this update.'
  else if (DiscId <> '') and (Id <> DiscId) then
    Result := 'This update is for ' + Id + ', but the disc dump is ' + DiscId + '. Pick the Killzone 2 update ' +
      '(dev_hdd0\game\' + DiscId + ').';
end;

{ The update page's quick check: PARAM.SFO, USRDIR\EBOOT.BIN, the update's own archive USRDIR\added_data_ps3.psarc
  and its patch folder USRDIR\patch_data_ps3 (issue #16: the game stops at the main menu without
  the update's data; firstrun_check.py U3 FAILs for both) }
function UpdateOK(Dir: String): Boolean;
var
  D: String;
begin
  D := AddBackslash(Dir);
  Result := FileExists(D + 'PARAM.SFO') and FileExists(D + 'USRDIR\EBOOT.BIN') and
    FileExists(D + 'USRDIR\added_data_ps3.psarc') and DirExists(D + 'USRDIR\patch_data_ps3');
end;

{ Why a folder is not the update: the path, what is missing or what is there instead (a disc dump, the disc's
  PS3_GAME); '' when UpdateOK. From Project Helghast PR #14, as firstrun_check.py update_found. }
function UpdateProblem(Dir: String): String;
var
  D, Miss, Sub: String;
begin
  Result := '';
  if UpdateOK(Dir) then Exit;
  D := AddBackslash(Dir);
  if not DirExists(Dir) then
    Result := Dir + ': there is no such folder.'
  else if DirExists(D + 'PS3_GAME') then
    Result := Dir + ' holds PS3_GAME: that is a disc dump, not the update. Give it as the disc dump.'
  else if FileExists(D + 'PARAM.SFO') and (SfoField(D + 'PARAM.SFO', 'CATEGORY') = 'DG') then
    Result := Dir + ' holds the disc''s PARAM.SFO: that is the disc''s PS3_GAME folder, not the update.'
  else begin
    Miss := '';
    if not FileExists(D + 'PARAM.SFO') then Miss := 'PARAM.SFO';
    if not FileExists(D + 'USRDIR\EBOOT.BIN') then begin
      if Miss <> '' then Miss := Miss + ', ';
      Miss := Miss + 'USRDIR\EBOOT.BIN';
    end;
    if not FileExists(D + 'USRDIR\added_data_ps3.psarc') then begin
      if Miss <> '' then Miss := Miss + ', ';
      Miss := Miss + 'USRDIR\added_data_ps3.psarc';
    end;
    if not DirExists(D + 'USRDIR\patch_data_ps3') then begin
      if Miss <> '' then Miss := Miss + ', ';
      Miss := Miss + 'USRDIR\patch_data_ps3';
    end;
    Result := Dir + ' does not hold ' + Miss;
    if FileExists(D + 'PARAM.SFO') or FileExists(D + 'USRDIR\EBOOT.BIN') then
      Result := Result + '.'
    else begin
      Result := Result + ' (' + FolderSummary(Dir) + ')';
      Sub := SubWith(Dir, 'PARAM.SFO');
      if Sub <> '' then Result := Result + '; PARAM.SFO is one folder down: pick ' + Sub;
      Result := Result + '.';
    end;
    { 2026-12-09 (two player reports): the 1.29 update is not cumulative; with APP_VER 01.29 and the update's data
      absent, 1.29 was most likely installed without 1.28 first (firstrun_check.py no_128_text) }
    if ((not FileExists(D + 'USRDIR\added_data_ps3.psarc')) or (not DirExists(D + 'USRDIR\patch_data_ps3'))) and
       FileExists(D + 'PARAM.SFO') and (SfoField(D + 'PARAM.SFO', 'APP_VER') = '01.29') then
      Result := Result + ' Likely cause: 1.29 was installed without 1.28 first (1.29 is not cumulative). Install ' +
        'the 1.28 package of your region, then 1.29 again, into the same folder.';
  end;
end;

{ eboot_sha256.json (firstrun_check.py's table, extracted from the setup on first use): the shared EBOOT id table,
  one flat object per title id and version with its app_ver, size and sha256 (an earlier change's builds list and the old
  form, a "1.29" key per object, read the same way). Only the fallback version test uses it (EbootProblem without the
  helper's verdict). '' when it cannot be read (then no EBOOT is refused). From Project Helghast PR #11. }
function EbootTable: String;
var
  A: AnsiString;
begin
  if EbootTableText = '' then begin
    try
      ExtractTemporaryFile('eboot_sha256.json');
      if LoadStringFromFile(ExpandConstant('{tmp}\eboot_sha256.json'), A) then EbootTableText := String(A);
    except
      Log('EBOOT table: not readable (' + GetExceptionMessage + '); the EBOOT page checks only that the file exists');
    end;
    if EbootTableText = '' then EbootTableText := '-';
  end;
  Result := EbootTableText;
  if Result = '-' then Result := '';
end;

{ The digits after '"Key": ' in Text ('' if none) }
function JsonNumber(Text, Key: String): String;
var
  P, I: Integer;
begin
  Result := '';
  P := Pos('"' + Key + '": ', Text);
  if P = 0 then Exit;
  I := P + Length(Key) + 4;
  while (I <= Length(Text)) and (Text[I] >= '0') and (Text[I] <= '9') do begin
    Result := Result + Text[I];
    I := I + 1;
  end;
end;

{ The string after '"Key": "' in Text, up to the next quote ('' if none) }
function JsonString(Text, Key: String): String;
var
  P: Integer;
begin
  Result := '';
  P := Pos('"' + Key + '": "', Text);
  if P = 0 then Exit;
  Result := Copy(Text, P + Length(Key) + 5, MaxInt);
  P := Pos('"', Result);
  if P > 0 then Result := Copy(Result, 1, P - 1) else Result := '';
end;

{ The known version of the EBOOT at Path by its size, the way firstrun_check E1 tells it (EBOOT_ELF_SIZES, the same
  sizes as the table); How says whether the SHA-256 matches the table's too (H1). '' = not a known EBOOT. }
{ The EBOOT's SHA-256: the one the EBOOT page's helper run gave (rpcs3_import --eboot-kind --sha256, off the window
  thread, issue #22); else hashed here (a silent /EBOOT=, or the helper did not run: 16 MB, about a second at most) }
function EbootSha256(Path: String): String;
begin
  if (EbootHashPath <> '') and (CompareText(Path, EbootHashPath) = 0) and (EbootHashValue <> '') then begin
    Result := EbootHashValue;
    Exit;
  end;
  try
    Result := GetSHA256OfFile(Path);
  except
    Result := '';
  end;
end;

function EbootVersionOf(Path: String; var How: String): String;
var
  T, R, K, S, V, Want, Got: String;
  P, Q, E: Integer;
  Size: Int64;
begin
  Result := '';
  How := '';
  T := EbootTable;
  if (T = '') or not FileSize64(Path, Size) then Exit;
  R := T;
  E := Pos(#125, R);
  while E > 0 do begin
    { each innermost object: from the last opening brace before a closing one up to it }
    K := Copy(R, 1, E - 1);
    P := Length(K);
    while (P > 0) and (K[P] <> #123) do P := P - 1;
    S := Copy(K, P, MaxInt);
    if (P > 0) and (JsonNumber(S, 'size') <> '') and (StrToInt64Def(JsonNumber(S, 'size'), -1) = Size) then begin
      { the per-build list: the version from app_ver ('01.29' -> '1.29'); the old form: the key before the object }
      V := JsonString(S, 'app_ver');
      if V <> '' then begin
        if (Length(V) > 2) and (V[1] = '0') and (V[2] <> '.') then V := Copy(V, 2, MaxInt);
      end else begin
        K := Copy(K, 1, P - 1);
        Q := Length(K);
        while (Q > 0) and (K[Q] <> '"') do Q := Q - 1;
        K := Copy(K, 1, Q - 1);
        Q := Length(K);
        while (Q > 0) and (K[Q] <> '"') do Q := Q - 1;
        V := Copy(K, Q + 1, MaxInt);
      end;
      Result := V;
      Want := Lowercase(JsonString(S, 'sha256'));
      Got := Lowercase(EbootSha256(Path));
      if (Want <> '') and (Got = Want) then How := 'size and SHA-256' else How := 'size only, SHA-256 ' + Got;
      Exit;
    end;
    R := Copy(R, E + 1, MaxInt);
    E := Pos(#125, R);
  end;
end;

{ 'Killzone 2 1.29 (BCUS98116, US)': a version for a title id (firstrun_check.py build_name; region names of REGIONS) }
function BuildName(V, Id: String): String;
var
  R: String;
begin
  if Id = 'BCUS98116' then R := 'US'
  else if Id = 'BCES00081' then R := 'Europe'
  else if Id = 'BCAS20066' then R := 'Asia'
  else if Id = 'BCJS30032' then R := 'Japan'
  else R := '';
  if R = '' then Result := 'Killzone 2 ' + V else Result := 'Killzone 2 ' + V + ' (' + Id + ', ' + R + ')';
end;

{ '' when the EBOOT may be used; else why not. With the helper's verdict for this file (EbootEncrypted, the page's
  Next): its FAIL text, the same as the first-run check's E1/H1 (another version such as the disc's 1.01 one, a build
  this port does not run). Without it (a silent /EBOOT=, or the helper did not run): the table's version by size,
  refused when it is another one (from Project Helghast PR #11, its issue #8: the page took the disc's EBOOT and the
  build stopped later, with the reason only in the log). The texts name what is wrong and the needed title, version
  and region, no paths and no how-to (shared EBOOT id table). An unknown EBOOT passes (the build's
  first step checks it). UpdateDir is unused (kept for the callers). Tested once per file name. }
function EbootProblem(Path, UpdateDir: String): String;
var
  V, How, Id: String;
begin
  Result := '';
  { a fresh verdict on every Next (a file made again under the same name is judged again) }
  if (EbootVerdictPath <> '') and (CompareText(Path, EbootVerdictPath) = 0) then begin
    Log('EBOOT verdict: ' + EbootVerdictLevel + ' ' + EbootVerdictText);
    if EbootVerdictLevel = 'FAIL' then Result := EbootVerdictText;
    Exit;
  end;
  if CompareText(Path, EbootTested) = 0 then begin
    Result := EbootTestResult;
    Exit;
  end;
  begin
    V := EbootVersionOf(Path, How);
    if V <> '' then Log('EBOOT: ' + V + ' (by ' + How + ')') else Log('EBOOT: not a known size; the build checks it');
    if (V <> '') and (V <> '{#EbootTarget}') then begin
      if WizardSilent then Id := SfoField(DiscSfo(ExpandConstant('{param:DUMP|}')), 'TITLE_ID')
      else Id := SfoField(DiscSfo(DumpPage.Values[0]), 'TITLE_ID');
      if not KnownDiscId(Id) then Id := 'BCUS98116';
      Result := 'This EBOOT is ' + BuildName(V, '');
      if V = '{#DiscEboot}' then Result := Result + ', the disc''s own version';
      Result := Result + '. This release needs ' + BuildName('{#EbootTarget}', Id) + '.';
    end;
  end;
  EbootTested := Path;
  EbootTestResult := Result;
end;

{ The helper's WARN text for this file ('' when none): untested build, another region's, unknown or modified
  (firstrun_check H1). The page asks whether to use the file anyway; the build's check shows it again. }
function EbootWarning(Path: String): String;
begin
  Result := '';
  if (EbootVerdictPath <> '') and (CompareText(Path, EbootVerdictPath) = 0) and (EbootVerdictLevel = 'WARN') then
    Result := EbootVerdictText;
end;

{ The install folder (OneDrive and the like), and for a silent install a known EBOOT of another version given with
  /EBOOT= (the same text as the EBOOT page): Setup ends with exit code 7 and nothing is installed. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  E: String;
begin
  Result := InstallDirProblem(ExpandConstant('{app}'));
  if Result <> '' then Log('install folder refused: ' + Result);
  if (Result = '') and (InstallDirNote(ExpandConstant('{app}')) <> '') then
    Log('install folder note (P2): letters outside A to Z in ' + ExpandConstant('{app}'));
  { Refused above otherwise; a folder that is empty, new or ours may have its named folders replaced }
  DirOwned := (Result = '');
  E := ExpandConstant('{param:EBOOT|}');
  if (Result = '') and WizardSilent and (E <> '') and FileExists(E) then begin
    if EbootProblem(E, ResolveUpdate(ExpandConstant('{param:UPDATE|}'))) <> '' then begin
      Result := 'Silent install stopped: ' + E + ': ' +
        EbootProblem(E, ResolveUpdate(ExpandConstant('{param:UPDATE|}')));
      { one line in the log next to setup.exe }
      SaveStringToFile(InstallLogPath(''), Result + #13#10, True);
    end;
  end;
end;

{ "Browse for ISO file...": the folder page's own Browse picks folders only }
procedure DumpIsoClick(Sender: TObject);
var
  F: String;
begin
  F := DumpPage.Values[0];
  if not IsIsoPick(F) then F := '';
  if GetOpenFileName('Pick your decrypted Killzone 2 disc image', F, '', 'ISO images (*.iso)|*.iso|All files|*.*', 'iso') then
    DumpPage.Values[0] := F;
end;

{ The page names what it found in the picked folder, so a wrong pick is clear before Next }
procedure DumpEditChange(Sender: TObject);
var
  D, Id, Problem: String;
begin
  D := ResolveDump(DumpPage.Values[0]);
  Problem := DumpProblem(D, Id);
  if Trim(D) = '' then DumpInfo.Caption := ''
  else if IsIsoPick(D) then
    DumpInfo.Caption := 'ISO image ' + ExtractFileName(D) + '. Setup checks the disc inside it when the build starts, ' +
      'then copies its game files (about 7 GB) into the install folder.'
  else if (Problem = '') and IsTrilogy(D) then
    DumpInfo.Caption := 'Found: ' + Id + ' (Killzone 2 from the Killzone Trilogy disc: untested)'
  else if Problem = '' then DumpInfo.Caption := 'Found: ' + Id + ' (Killzone 2, US disc)'
  else if Id <> '' then DumpInfo.Caption := 'Found: ' + Id + '. ' + Problem
  else DumpInfo.Caption := 'No Killzone 2 dump found here: PS3_GAME\PARAM.SFO is missing.';
end;

procedure InitializeWizard;
begin
  ApplyHeadingFonts;
  SourcePage := CreateInputOptionPage(wpSelectTasks, 'Your game files',
    'Where are your Killzone 2 files?',
    'Setup needs your own disc dump (US BCUS98116; the European BCES00081, Asian BCAS20066 and Japanese BCJS30032 ' +
    'discs are untested), the 1.29 update of the same region and the decrypted EBOOT. It reads them in ' +
    'place: never changed, never copied.', True, False);
  SourcePage.Add('Use my RPCS3 install (setup finds the disc, the update and the EBOOT for you)');
  SourcePage.Add('I will pick the folders myself');
  RpcsPage := CreateInputDirPage(SourcePage.ID, 'Your RPCS3 folder',
    'Setup looks at Killzone 2 in your RPCS3.',
    'Pick the folder of your RPCS3 (the one with rpcs3.exe or its config folder). Leave it empty to look in ' +
    'RPCS3''s usual places; setup asks before it uses one. Setup looks only at Killzone 2 (BCUS98116, BCES00081, BCAS20066, BCJS30032) in its files. If RPCS3 ' +
    'keeps the disc outside this folder, setup asks before reading it there.', False, '');
  RpcsPage.Add('RPCS3 folder:');
  DumpPage := CreateInputDirPage(RpcsPage.ID, 'Your disc dump',
    'Killzone 2: US disc (BCUS98116), or European, Asian or Japanese (untested), decrypted.',
    'Pick the folder that holds PS3_GAME (picking PS3_GAME itself also works), or a decrypted .iso file. Setup ' +
    'never changes it; a folder is read in place, the files of an ISO are copied out of it into the install folder ' +
    '(about 7 GB).', False, '');
  DumpPage.Add('Disc dump folder (holds PS3_GAME) or decrypted ISO file:');
  DumpIsoBtn := TNewButton.Create(DumpPage);
  DumpIsoBtn.Parent := DumpPage.Surface;
  DumpIsoBtn.Left := 0;
  DumpIsoBtn.Top := DumpPage.Edits[0].Top + DumpPage.Edits[0].Height + ScaleY(8);
  DumpIsoBtn.Width := ScaleX(150);
  DumpIsoBtn.Height := ScaleY(24);
  DumpIsoBtn.Caption := 'Browse for &ISO file...';
  DumpIsoBtn.OnClick := @DumpIsoClick;
  { What the picked folder holds (its title id), under the edit (adapted from Project Helghast v0.1.2) }
  DumpInfo := TNewStaticText.Create(DumpPage);
  DumpInfo.Parent := DumpPage.Surface;
  DumpInfo.Left := 0;
  DumpInfo.Top := DumpIsoBtn.Top + DumpIsoBtn.Height + ScaleY(10);
  DumpInfo.AutoSize := False;
  DumpInfo.WordWrap := True;
  DumpInfo.Width := DumpPage.SurfaceWidth;
  DumpInfo.Height := ScaleY(48);
  DumpPage.Edits[0].OnChange := @DumpEditChange;
  UpdatePage := CreateInputDirPage(DumpPage.ID, 'Update 1.29',
    'The port is built on 1.29.',
    'Pick the folder that holds the 1.29 update of your disc''s region, named after the disc''s title id (BCUS98116 ' +
    'for the US disc; BCES00081, BCAS20066 or BCJS30032 for the others). Install 1.28, then 1.29, into it: 1.29 ' +
    'alone is not enough.' + #13#10 +
    'RPCS3: once you install both in RPCS3 (see its documentation), it is in RPCS3''s dev_hdd0\game folder.' + #13#10 +
    'PS3: copy dev_hdd0\game\<the title id> from the console.', False, '');
  UpdatePage.Add('1.29 update folder (named after the disc''s title id):');
  EbootPage := CreateInputFilePage(UpdatePage.ID, 'Decrypted EBOOT',
    'The 1.29 update''s EBOOT, decrypted.',
    'The port cannot decrypt it. It needs EBOOT.elf, the decrypted form of EBOOT.BIN in the 1.29 update''s USRDIR ' +
    'folder (dev_hdd0\game\<title id>\USRDIR), made from your own copy. Not the disc''s PS3_GAME\USRDIR\EBOOT: ' +
    'that one is 1.01, and this release needs the 1.29 one. This project ships no decryption tools or instructions.');
  EbootPage.Add('EBOOT.elf:', 'ELF files (*.elf)|*.elf|All files|*.*', '.elf');
  CheckPage := CreateCustomPage(EbootPage.ID, 'Check your files',
    'Every file is checked before the build starts.');
  CheckMemo := TNewMemo.Create(CheckPage);
  CheckMemo.Parent := CheckPage.Surface;
  CheckMemo.ReadOnly := True;
  CheckMemo.ScrollBars := ssVertical;
  CheckMemo.WordWrap := True;
  CheckMemo.SetBounds(0, 0, CheckPage.SurfaceWidth, CheckPage.SurfaceHeight - ScaleY(28));
  CheckGoOn := TNewCheckBox.Create(CheckPage);
  CheckGoOn.Parent := CheckPage.Surface;
  CheckGoOn.Caption := 'Continue past the items marked WARN (they may still work)';
  CheckGoOn.SetBounds(0, CheckPage.SurfaceHeight - ScaleY(20), CheckPage.SurfaceWidth, ScaleY(20));
  CheckGoOn.Visible := False;
  { Shown only when the update slot is missing or wrong (then the page's state is "wrong" and CheckGoOn is hidden, so
    the two never share the row); its OnClick is set in CurPageChanged (GetUpdateClick comes after RunCheckPage) }
  CheckGetUpd := TNewButton.Create(CheckPage);
  CheckGetUpd.Parent := CheckPage.Surface;
  CheckGetUpd.Caption := 'Get the update from Sony...';
  CheckGetUpd.SetBounds(0, CheckPage.SurfaceHeight - ScaleY(24), ScaleX(200), ScaleY(24));
  CheckGetUpd.Visible := False;
  { Install over an earlier version: the folders picked last time (RegisterPreviousData) }
  { RPCS3 is offered first when its usual folder exists here (display only; rpcs3_import.py does the real search) }
  SourcePage.Values[0] := True;
  SourcePage.Values[1] := False;
  if DirExists(ExpandConstant('{userappdata}\rpcs3')) then
    RpcsPage.Values[0] := ExpandConstant('{userappdata}\rpcs3')
  else if DirExists(ExpandConstant('{localappdata}\Programs\rpcs3')) then
    RpcsPage.Values[0] := ExpandConstant('{localappdata}\Programs\rpcs3');
  if GetPreviousData('UseRpcs3', '1') = '0' then begin
    SourcePage.Values[0] := False;
    SourcePage.Values[1] := True;
  end;
  if GetPreviousData('Rpcs3Dir', '') <> '' then RpcsPage.Values[0] := GetPreviousData('Rpcs3Dir', '');
  DumpPage.Values[0] := GetPreviousData('DumpDir', '');
  UpdatePage.Values[0] := GetPreviousData('UpdateDir', '');
  EbootPage.Values[0] := GetPreviousData('EbootFile', '');

  { Welcome page: "Check now" (one-shot, opt-in by the click) and, after a newer release is found, its page. }
  CheckBtn := TNewButton.Create(WizardForm);
  CheckBtn.Parent := WizardForm.WelcomePage;
  CheckBtn.Left := WizardForm.WelcomeLabel2.Left;
  { Two text lines of room under the button (KZ3 wizard test: one line ran past the page's right edge) }
  CheckBtn.Top := WizardForm.WelcomePage.Height - ScaleY(72);
  CheckBtn.Width := ScaleX(160);
  CheckBtn.Height := ScaleY(24);
  CheckBtn.Caption := 'Check for a new version';
  CheckBtn.OnClick := @CheckNowClick;
  ReleaseBtn := TNewButton.Create(WizardForm);
  ReleaseBtn.Parent := WizardForm.WelcomePage;
  ReleaseBtn.Left := CheckBtn.Left + CheckBtn.Width + ScaleX(8);
  ReleaseBtn.Top := CheckBtn.Top;
  ReleaseBtn.Width := ScaleX(140);
  ReleaseBtn.Height := CheckBtn.Height;
  ReleaseBtn.Caption := 'Open release page';
  ReleaseBtn.Visible := False;
  ReleaseBtn.OnClick := @ReleaseClick;
  CheckLbl := TNewStaticText.Create(WizardForm);
  CheckLbl.Parent := WizardForm.WelcomePage;
  CheckLbl.Left := CheckBtn.Left;
  CheckLbl.Top := CheckBtn.Top + CheckBtn.Height + ScaleY(6);
  CheckLbl.AutoSize := False;
  CheckLbl.WordWrap := True;
  CheckLbl.Width := WizardForm.WelcomePage.Width - CheckLbl.Left - ScaleX(16);
  CheckLbl.Height := ScaleY(30);
  CheckLbl.Caption := 'One anonymous request to GitHub, only on your click. Nothing about you or the game is sent.';

  { Directory page: Inno's folder icon left an empty gap under Proton and the page reads the same
    without it, so the text starts at the icon's left edge on every system. }
  WizardForm.SelectDirBitmapImage.Visible := False;
  WizardForm.SelectDirLabel.Width := WizardForm.SelectDirLabel.Left + WizardForm.SelectDirLabel.Width -
    WizardForm.SelectDirBitmapImage.Left;
  WizardForm.SelectDirLabel.Left := WizardForm.SelectDirBitmapImage.Left;
end;

{ Kept with the uninstall entry for the next install over this one }
procedure RegisterPreviousData(PreviousDataKey: Integer);
begin
  if SourcePage.Values[0] then SetPreviousData(PreviousDataKey, 'UseRpcs3', '1')
  else SetPreviousData(PreviousDataKey, 'UseRpcs3', '0');
  SetPreviousData(PreviousDataKey, 'Rpcs3Dir', RpcsPage.Values[0]);
  SetPreviousData(PreviousDataKey, 'DumpDir', DumpPage.Values[0]);
  SetPreviousData(PreviousDataKey, 'UpdateDir', UpdatePage.Values[0]);
  SetPreviousData(PreviousDataKey, 'EbootFile', EbootPage.Values[0]);
end;

{ Ready page: the picked game folders too }
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo,
  MemoGroupInfo, MemoTasksInfo: String): String;
begin
  if SourcePage.Values[0] then begin
    Result := MemoDirInfo + NewLine + NewLine +
      'Your game files (read in place, never copied):' + NewLine +
      Space + 'From your RPCS3 install: ';
    if RpcsPage.Values[0] <> '' then Result := Result + RpcsPage.Values[0]
    else Result := Result + 'found in the usual places when the build starts (setup asks first)';
  end else if IsIsoPick(DumpPage.Values[0]) then
    Result := MemoDirInfo + NewLine + NewLine +
      'Your game files (the ISO''s files are copied into the install, about 7 GB; the rest is read in place):' + NewLine +
      Space + 'Disc image: ' + DumpPage.Values[0] + NewLine +
      Space + '1.29 update: ' + UpdatePage.Values[0] + NewLine +
      Space + 'Decrypted EBOOT: ' + EbootPage.Values[0]
  else
    Result := MemoDirInfo + NewLine + NewLine +
      'Your game files (read in place, never copied):' + NewLine +
      Space + 'Disc dump: ' + DumpPage.Values[0] + NewLine +
      Space + '1.29 update: ' + UpdatePage.Values[0] + NewLine +
      Space + 'Decrypted EBOOT: ' + EbootPage.Values[0];
  if MemoGroupInfo <> '' then Result := Result + NewLine + NewLine + MemoGroupInfo;
  { The group labels' leading line break comes after Inno's indent: move the indent past it }
  StringChangeEx(MemoTasksInfo, Space + NewLine, NewLine + Space, True);
  if MemoTasksInfo <> '' then Result := Result + NewLine + NewLine + MemoTasksInfo;
end;

{ ---- "Get the update from Sony": all logic is in tools/release/update_get.py and the shared
  update_fetch.py (Project Helghast, vendored unchanged; host-tested, test_update_fetch.py). This only shows
  the helper's offer, asks the two questions (both default to No) and passes the answers; nothing is contacted before
  the first Yes, and RPCS3 is started only after the second. }

{ A quoted command-line argument; trailing backslashes (a drive root such as D:\) are doubled so they cannot escape
  the closing quote and swallow the next argument (the rule of Project Helghast's QArg) }
function QArg(S: String): String;
var
  N: Integer;
begin
  N := 0;
  while (N < Length(S)) and (S[Length(S) - N] = '\') do N := N + 1;
  Result := '"' + S + Copy(S, Length(S) - N + 1, N) + '"';
end;

{ All values of Key in the helper's key=value lines, joined by Sep; '' when none }
function FetchKV(Lines: TArrayOfString; Key, Sep: String): String;
var
  I: Integer;
begin
  Result := '';
  for I := 0 to GetArrayLength(Lines) - 1 do
    if Pos(Key + '=', Lines[I]) = 1 then begin
      if Result <> '' then Result := Result + Sep;
      Result := Result + Copy(Lines[I], Length(Key) + 2, MaxInt);
    end;
end;

{ Where the disc's title id comes from: the picked dump (and RPCS3 from the usual places for the install), or the
  player's RPCS3 folder (its games.yml names the disc) }
function UpdateFetchSource: String;
begin
  if not SourcePage.Values[0] then
    Result := '--disc ' + QArg(DumpPage.Values[0]) + ' --rpcs3 auto'
  else if Trim(RpcsPage.Values[0]) = '' then
    Result := '--rpcs3 auto'
  else
    Result := '--rpcs3 ' + QArg(RemoveBackslashUnlessRoot(RpcsPage.Values[0]));
end;

{ One update_get.py run (offer, run or clean) through RunHelper; the packages go to <install folder>\update-fetch }
function UpdateFetchRun(Cmd, Args, Caption: String; Limit: Integer; var Lines: TArrayOfString): Boolean;
var
  ResFile, V: String;
begin
  Result := False;
  if not VcheckExtracted then Exit;
  V := ExpandConstant('{tmp}\vcheck\');
  ResFile := HelperResFile('update-' + Cmd);
  Result := RunHelper('update_get ' + Cmd, V + 'python\python.exe', QArg(V + 'update_get.py') + ' ' + Cmd + ' ' +
    Args + ' --root ' + QArg(RemoveBackslashUnlessRoot(WizardDirValue)) + ' --out ' + QArg(ResFile), '', ResFile,
    Caption, Limit) and LoadStringsFromFile(ResFile, Lines);
end;

{ The offer, the two questions, the download and RPCS3's install, the clean-up question. -> the installed update
  folder (first-run's U1-U3 passed on it), or '' (nothing to offer, a No, or a failure the player was shown) }
function GetUpdateFromSony: String;
var
  Lines: TArrayOfString;
  Offer, Install, Clean, Args, Status: String;
begin
  Result := '';
  if FetchDeclined then Exit;
  if not UpdateFetchRun('offer', UpdateFetchSource, 'Reading your disc...', 120, Lines) then begin
    Log('update fetch: the offer did not run');
    Exit;
  end;
  if FetchKV(Lines, 'status', '') <> 'ok' then begin
    Log('update fetch: nothing to offer');
    Exit;
  end;
  Offer := FetchKV(Lines, 'line', #13#10);
  Install := FetchKV(Lines, 'install', '');
  Clean := FetchKV(Lines, 'clean', '');
  Log('update fetch: offered');
  if MsgBox(Offer + #13#10 + #13#10 + 'Download it from Sony now?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) <> IDYES
  then begin
    FetchDeclined := True;
    Log('update fetch: declined');
    Exit;
  end;
  Args := UpdateFetchSource + ' --yes';
  if (Install <> '') and (MsgBox(Install, mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
    Args := Args + ' --yes-install'
  else
    Log('update fetch: RPCS3 not to be started');
  FetchMadeDir := RemoveBackslashUnlessRoot(WizardDirValue);
  { The shared fetch's own limits end it well within this: each package's deadline is its size at 50 KB/s plus 2
    minutes, and each RPCS3 install 10 minutes }
  if not UpdateFetchRun('run', Args, 'Downloading the update from Sony and checking it (then your RPCS3 installs ' +
     'it). This takes a few minutes.', 7200, Lines) then begin
    Log('update fetch: no result');
    MsgBox('The download did not finish. Try again, or install the update by hand (see Getting your files).',
      mbError, MB_OK);
    Exit;
  end;
  Status := FetchKV(Lines, 'status', '');
  Log('update fetch: ' + Status + ' (' + FetchKV(Lines, 'code', '') + ')');
  if Status = 'ok' then begin
    Result := FetchKV(Lines, 'update', '');
    if (Clean <> '') and (MsgBox('The update is installed and checked: ' + Result + #13#10 + #13#10 + Clean,
        mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then begin
      if UpdateFetchRun('clean', UpdateFetchSource, 'Deleting the downloaded packages...', 120, Lines) then
        Log('update fetch: packages deleted');
    end;
  end else
    MsgBox(FetchKV(Lines, 'reason', #13#10 + #13#10), mbError, MB_OK);
end;

{ The check page: install_check.py on the picked files (or on the RPCS3 folder) and the install folder; its page
  lines go into the memo, its status decides whether Next is allowed. No result = not blocked (the build's first step,
  firstrun_check.py, checks the files anyway) and the memo says so. }
procedure RunCheckPage;
var
  Lines: TArrayOfString;
  ResFile, Params, V: String;
  I: Integer;
begin
  CheckState := '';
  CheckGoOn.Checked := False;
  CheckGoOn.Visible := False;
  CheckGetUpd.Visible := False;
  CheckMemo.Lines.Clear;
  V := ExpandConstant('{tmp}\vcheck\');
  if VcheckExtracted then begin
    ResFile := HelperResFile('install-check');
    Params := '"' + V + 'install_check.py" --root "' + WizardDirValue + '" --manifest "' + V + 'manifest.json"' +
      ' --toolkit-cmake "' + V + 'toolkit-CMakeLists.txt" --result-file "' + ResFile + '"';
    if SourcePage.Values[0] and (Trim(RpcsPage.Values[0]) = '') then
      Params := Params + ' --rpcs3 auto'
    else if SourcePage.Values[0] then
      Params := Params + ' --rpcs3 "' + RpcsPage.Values[0] + '"'
    else
      Params := Params + ' --dump "' + DumpPage.Values[0] + '" --update "' + UpdatePage.Values[0] + '" --eboot "' +
        EbootPage.Values[0] + '"';
    if RunHelper('install check', V + 'python\python.exe', Params, '', ResFile, 'Checking your files...', 180) and
       LoadStringsFromFile(ResFile, Lines) then
      for I := 0 to GetArrayLength(Lines) - 1 do begin
        if Pos('status=', Lines[I]) = 1 then CheckState := Copy(Lines[I], 8, MaxInt);
        if Pos('LINE ', Lines[I]) = 1 then CheckMemo.Lines.Add(Copy(Lines[I], 6, MaxInt));
        if Pos('CHECK', Lines[I]) = 1 then Log('install check: ' + Copy(Lines[I], 1, Pos(' reason=', Lines[I] + ' reason=') - 1));
        { no usable update (U0/U1/U3): the download from Sony is offered (not after a No in this setup run) }
        if ((Pos('CHECK slot=update state=missing', Lines[I]) = 1) or
            (Pos('CHECK slot=update state=wrong', Lines[I]) = 1)) and not FetchDeclined then
          CheckGetUpd.Visible := True;
      end;
  end;
  if CheckState = '' then
    CheckMemo.Lines.Add('The check could not run here. The build''s first step checks your files and says what is ' +
      'wrong, if anything.');
  if CheckGetUpd.Visible then begin
    CheckMemo.Lines.Add('');
    CheckMemo.Lines.Add('Setup can download the update (1.28, then 1.29) for your disc from Sony''s own servers ' +
      'and have your RPCS3 install it: "Get the update from Sony..." below shows what and from where first.');
  end;
  CheckGoOn.Visible := CheckState = 'warn';
end;

{ The check page's button: the download, then the page checks again (with the new update folder on the manual route) }
procedure GetUpdateClick(Sender: TObject);
var
  Upd: String;
begin
  Upd := GetUpdateFromSony;
  if (Upd <> '') and not SourcePage.Values[0] then UpdatePage.Values[0] := Upd;
  RunCheckPage;
end;

{ The manual update page, when the picked folder is no usable update: the download from Sony is offered once; True
  when it installed one (the page then holds the new folder and Next goes on) }
function UpdateFromSonyOK: Boolean;
var
  Upd: String;
begin
  Upd := GetUpdateFromSony;
  Result := (Upd <> '') and UpdateOK(Upd);
  if Result then UpdatePage.Values[0] := Upd;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = CheckPage.ID then begin
    CheckGetUpd.OnClick := @GetUpdateClick;
    RunCheckPage;
  end;
  if (CurPageID = wpFinished) and BuildFailed then begin
    if BuildStopped then
      WizardForm.FinishedLabel.Caption := 'Project Pyrrhus is installed; the build was stopped. Start Project ' +
        'Pyrrhus to resume it where it stopped.'
    else
      WizardForm.FinishedLabel.Caption := 'Project Pyrrhus is installed, but the build did not finish. Start ' +
        'Project Pyrrhus to try again from where it stopped, or report the problem with the install log.';
  end;
  if (CurPageID = wpFinished) and BuildSkipped then
    WizardForm.FinishedLabel.Caption := 'Project Pyrrhus is installed. Your game files are not set up yet: start ' +
      'Project Pyrrhus and it asks again (it can use your RPCS3 folder, or you pick the folders).';
  if (CurPageID = EbootPage.ID) and (EbootPage.Values[0] = '') then
    EbootPage.Values[0] := AddBackslash(UpdatePage.Values[0]) + 'USRDIR\EBOOT.elf';
end;

{ RPCS3 path: the folder page only for it, the three manual pages only for the other }
function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  { Silent: the game pages are skipped, so Inno's own folder check never sees their empty fields (it refused the
    whole install: "You must enter a full path with drive letter", VM kit pre-flight); RunBuild reads /DUMP= etc. }
  if WizardSilent and ((PageID = SourcePage.ID) or (PageID = RpcsPage.ID) or (PageID = DumpPage.ID) or
     (PageID = UpdatePage.ID) or (PageID = EbootPage.ID) or (PageID = CheckPage.ID)) then begin
    Result := True;
    Exit;
  end;
  if PageID = RpcsPage.ID then Result := not SourcePage.Values[0]
  else if (PageID = DumpPage.ID) or (PageID = UpdatePage.ID) or (PageID = EbootPage.ID) then
    Result := SourcePage.Values[0];
end;

{ The manual EBOOT page: is the picked file still an encrypted SELF? Same test as the text UI (rpcs3_import.py
  --eboot-kind, rpcs3_locate.eboot_kind). It runs before anything is installed, so it uses the Python and the two
  scripts extracted to the temp folder (vcheck). True = encrypted, Msg = the help text. Any failure to run it = not encrypted
  (the build's own check, firstrun_check E1, still refuses an encrypted file). }
function EbootEncrypted(Path: String; var Msg: String): Boolean;
var
  Lines: TArrayOfString;
  ResFile, Params, Id: String;
  I: Integer;
begin
  Result := False;
  Msg := '';
  EbootVerdictPath := '';
  EbootVerdictLevel := '';
  EbootVerdictText := '';
  if not VcheckExtracted then Exit;
  ResFile := HelperResFile('eboot-kind');
  Params := '"' + ExpandConstant('{tmp}\vcheck\rpcs3_import.py') + '" --eboot-kind "' + Path + '" --out "' + ResFile + '"';
  { The same run hashes the file and gives the first-run check's verdict on it (E1/H1: version, build, region;
    an earlier change), with the disc's title id when the dump page's folder names one }
  Params := Params + ' --identify --target {#EbootTarget}';
  Id := SfoField(DiscSfo(DumpPage.Values[0]), 'TITLE_ID');
  if KnownDiscId(Id) then Params := Params + ' --title ' + Id;
  if not RunHelper('EBOOT check', ExpandConstant('{tmp}\vcheck\python\python.exe'), Params, '', ResFile,
      'Checking your EBOOT.elf...', 120) then Exit;
  if not LoadStringsFromFile(ResFile, Lines) then Exit;
  EbootHashPath := '';
  EbootHashValue := '';
  for I := 0 to GetArrayLength(Lines) - 1 do begin
    if Pos('level=', Lines[I]) = 1 then begin
      EbootVerdictPath := Path;
      EbootVerdictLevel := Copy(Lines[I], 7, MaxInt);
    end;
    if Pos('text=', Lines[I]) = 1 then EbootVerdictText := Copy(Lines[I], 6, MaxInt);
    if Pos('status=encrypted', Lines[I]) = 1 then Result := True;
    if Pos('help=', Lines[I]) = 1 then Msg := Copy(Lines[I], 6, MaxInt);
    if Pos('sha256=', Lines[I]) = 1 then begin
      EbootHashPath := Path;
      EbootHashValue := Copy(Lines[I], 8, MaxInt);
    end;
  end;
  if Result and (Msg = '') then Msg := 'This EBOOT is still encrypted.';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  D, EbootMsg, Problem, Id, Iso: String;
  FreeB, TotalB: Int64;
begin
  Result := True;
  { A silent install simulates the Next clicks (Inno help, NextButtonClick); a box here would wait for a click
    nobody makes. The game paths then come from /DUMP= /UPDATE= /EBOOT= (RunBuild) and firstrun_check.py checks them. }
  if WizardSilent then Exit;
  { OneDrive and the like: said on the folder page already; PrepareToInstall repeats it for silent installs }
  if CurPageID = wpSelectDir then begin
    Problem := InstallDirProblem(WizardDirValue);
    if Problem <> '' then begin
      MsgBox(Problem, mbError, MB_OK);
      Result := False;
    end else if InstallDirNote(WizardDirValue) <> '' then
      { a warning, not a refusal: the folder is taken when the player says Yes (firstrun_check P2 says it again) }
      Result := MsgBox(InstallDirNote(WizardDirValue), mbConfirmation, MB_YESNO or MB_DEFBUTTON1) = IDYES;
  end;
  if CurPageID = RpcsPage.ID then begin
    D := AddBackslash(RpcsPage.Values[0]);
    if (RpcsPage.Values[0] <> '') and not (FileExists(D + 'rpcs3.exe') or FileExists(D + 'config\games.yml') or
        FileExists(D + 'games.yml') or FileExists(D + 'config\vfs.yml') or FileExists(D + 'vfs.yml')) then begin
      MsgBox('This does not look like an RPCS3 folder (rpcs3.exe or config\games.yml is needed). Select the ' +
        'folder of your RPCS3, or leave it empty to look in the usual places.', mbError, MB_OK);
      Result := False;
    end;
  end;
  { Quick checks only; firstrun_check.py (D1-D3, U1-U3, E1) runs as the build's first step. }
  if CurPageID = DumpPage.ID then begin
    { The folder that holds PS3_GAME is used from here on, whichever level was picked }
    DumpPage.Values[0] := ResolveDump(DumpPage.Values[0]);
    Iso := SingleIso(DumpPage.Values[0]);
    if Iso <> '' then begin
      if WizardSilent then
        Log('disc dump: the folder holds no PS3_GAME and one ISO, ' + ExtractFileName(Iso) + ': using it')
      else if MsgBox('This folder holds no PS3_GAME folder, but one disc image:' + #13#10 + ExtractFileName(Iso) + #13#10#13#10 +
                     'Use it?', mbConfirmation, MB_YESNO) <> IDYES then
        Iso := '';
      if Iso <> '' then DumpPage.Values[0] := Iso;
    end;
    Problem := DumpProblem(DumpPage.Values[0], Id);
    if Problem <> '' then begin
      MsgBox(Problem, mbError, MB_OK);
      Result := False;
    end else if IsIsoPick(DumpPage.Values[0]) then begin
      Log('disc dump: decrypted ISO ' + DumpPage.Values[0] + ' (read by the build''s first step)');
      { the copy out of the ISO: about 7 GB for the game files, room for the build }
      if GetSpaceOnDisk64(ExtractFileDrive(WizardDirValue), FreeB, TotalB) and
         (FreeB < Int64(10) * 1024 * 1024 * 1024) then
        Result := MsgBox('The install folder''s drive has less than 10 GB free; copying the game files out of the ' +
          'ISO needs about 7 GB and the build about 2 GB more. Go on anyway?', mbConfirmation,
          MB_YESNO or MB_DEFBUTTON2) = IDYES;
    end else begin
      Log('disc dump: ' + DumpPage.Values[0] + ', TITLE_ID ' + Id + ', disc VERSION ' +
        SfoField(DiscSfo(DumpPage.Values[0]), 'VERSION'));
      if IsTrilogy(DumpPage.Values[0]) and (not TrilogyNoted) then begin
        TrilogyNoted := True;
        MsgBox('This is Killzone 2 (BCUS98116) from the Killzone Trilogy disc. The port is built and tested on the ' +
          'stand-alone US disc; the Trilogy copy is untested. The first-run check compares its game archive with ' +
          'the known one. Setup goes on.', mbInformation, MB_OK);
      end;
      if (Id <> 'BCUS98116') and (RegionAdj(Id) <> '') and (not RegionNoted) then begin
        { D53: the European, Asian and Japanese discs are accepted as untested (firstrun_check.py D1 WARN) }
        RegionNoted := True;
        MsgBox('This is the ' + RegionAdj(Id) + ' Killzone 2 disc (' + Id + '). It is supported but untested: the ' +
          'port''s code is the same for every region, but this disc''s data differs from the US disc''s, and no one ' +
          'has played it through on the port yet. It needs the ' + RegionAdj(Id) + ' 1.29 update (dev_hdd0\game\' +
          Id + '). Setup goes on.', mbInformation, MB_OK);
      end;
    end;
  end else if CurPageID = UpdatePage.ID then begin
    UpdatePage.Values[0] := ResolveUpdate(UpdatePage.Values[0]);
    D := AddBackslash(UpdatePage.Values[0]);
    Problem := '';
    if FileExists(D + 'PARAM.SFO') then
      Problem := UpdateIdProblem(UpdatePage.Values[0], SfoField(DiscSfo(DumpPage.Values[0]), 'TITLE_ID'));
    if Problem <> '' then begin
      MsgBox(Problem, mbError, MB_OK);
      Result := False;
    end else if not UpdateOK(UpdatePage.Values[0]) then begin
      { No usable update here: first the offer to download it from Sony (once per setup run, both questions default
        to No); only when that installed nothing, the steps below }
      if not UpdateFromSonyOK then begin
      { A missing 1.29 update stops here with the steps; Next again = check again. UpdateProblem names the path and
        what is wrong there (Project Helghast PR #14).
        ASSUMPTION: the exact RPCS3/PS3 wording is to be checked against RPCS3's own docs before release. }
      MsgBox('The 1.29 update was not found in this folder: ' + UpdateProblem(UpdatePage.Values[0]) + #13#10 + #13#10 +
        'The update folder is the installed update of your disc''s region (' +
        GameDirHint(DumpPage.Values[0]) + ') and holds PARAM.SFO, USRDIR\EBOOT.BIN, ' +
        'USRDIR\added_data_ps3.psarc and the folder USRDIR\patch_data_ps3. The port is built on 1.29.' + #13#10 + #13#10 +
        'To add it:' + #13#10 +
        '  - on your PS3: install the 1.29 update for Killzone 2, then copy the game''s update ' +
        'folder from dev_hdd0\game\<the disc''s title id>; or' + #13#10 +
        '  - with RPCS3: install the 1.29 update in RPCS3 (see its documentation).' + #13#10 + #13#10 +
        'Then select the folder again and press Next to check again.', mbError, MB_OK);
      Result := False;
      end;
    end;
  end else if CurPageID = CheckPage.ID then begin
    if CheckState = 'wrong' then begin
      MsgBox('Some items are marked FIX. Go Back, change them, and the check runs again. The build does not start ' +
        'until they are fixed.', mbError, MB_OK);
      Result := False;
    end else if (CheckState = 'warn') and not CheckGoOn.Checked then begin
      MsgBox('Some items are marked WARN: they may still work, or may not. Tick "Continue past the items marked ' +
        'WARN" to go on, or go Back and change them.', mbInformation, MB_OK);
      Result := False;
    end else if CheckState = 'warn' then
      Log('install check: the player continued past the items marked WARN');
  end else if CurPageID = EbootPage.ID then begin
    { A folder typed in: its EBOOT.elf, else its USRDIR\EBOOT.elf (as the first run's console question, Project Helghast v0.1.4) }
    D := AddBackslash(Trim(EbootPage.Values[0]));
    if DirExists(EbootPage.Values[0]) then begin
      if FileExists(D + 'EBOOT.elf') then EbootPage.Values[0] := D + 'EBOOT.elf'
      else if FileExists(D + 'USRDIR\EBOOT.elf') then EbootPage.Values[0] := D + 'USRDIR\EBOOT.elf'
      else begin
        MsgBox('No EBOOT.elf in this folder (looked for ' + D + 'EBOOT.elf and ' + D + 'USRDIR\EBOOT.elf). ' +
          'Select the decrypted EBOOT.elf file itself.', mbError, MB_OK);
        Result := False;
        Exit;
      end;
    end;
    if FileExists(EbootPage.Values[0]) and EbootEncrypted(EbootPage.Values[0], EbootMsg) then begin
      MsgBox(EbootMsg, mbError, MB_OK);
      Result := False;
    end else if not FileExists(EbootPage.Values[0]) then begin
      MsgBox('No file at ' + EbootPage.Values[0] + ': EBOOT.elf is missing. The port cannot decrypt it. It needs a ' +
        'decrypted EBOOT.elf, made from your own copy (what it must be: ' +
        'https://github.com/undecuple/project-pyrrhus/blob/main/docs/GETTING-FILES.md).', mbError, MB_OK);
      Result := False;
    end else begin
      Problem := EbootProblem(EbootPage.Values[0], UpdatePage.Values[0]);
      if Problem <> '' then begin
        MsgBox(Problem, mbError, MB_OK);
        Result := False;
      end else if EbootWarning(EbootPage.Values[0]) <> '' then
        Result := MsgBox(EbootWarning(EbootPage.Values[0]) + #13#10 + #13#10 + 'Use this file anyway?',
          mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
    end;
  end;
end;

{ "key=value" field of a PROGRESS/RESULT line }
function StepLabel(Name: String): String;
begin
  { The labels of firstrun.py's step table }
  if Name = 'check' then Result := 'Checking the game files'
  else if Name = 'load' then Result := 'Loading the EBOOT'
  else if Name = 'ppu-lift' then Result := 'Lifting PPU code'
  else if Name = 'configure' then Result := 'Configuring the build'
  else if Name = 'compile' then Result := 'Compiling'
  else Result := 'Finishing';
end;

function Clock(Secs: Integer): String;
begin
  Result := Format('%d:%.2d:%.2d', [Secs div 3600, (Secs div 60) mod 60, Secs mod 60]);
end;

procedure StopClick(Sender: TObject);
begin
  { firstrun.py --stop-file: it ends the running tool (the whole process tree), leaves no marker for that step and
    writes RESULT step=cancelled; the next start resumes at that step. }
  if MsgBox('Stop the build now?' + #13#10 + #13#10 + 'The steps already done are kept: the next start of ' +
            'Project Pyrrhus resumes where it stopped.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) <> IDYES then Exit;
  SaveStringToFile(StopFile, 'stop', False);
  Log('build: stop requested by the player');
  StopBtn.Enabled := False;
  StopBtn.Caption := 'Stopping...';
end;

{ ---- "Use my RPCS3 install": all logic is in tools/release/rpcs3_import.py (host-tested, test_rpcs3_import.py);
  this only asks the questions and passes the answers. It reads results from key=value files. }
function Rpcs3Import(Args: String; var OutFile: String): Boolean;
var
  Cmd, Caption: String;
  Lines: TArrayOfString;
  Limit: Integer;
begin
  { A fresh result file per run (HelperResFile): a run given up on at its limit cannot answer a later one }
  OutFile := HelperResFile('rpcs3');
  { The arguments hold the player's paths: the Inno log gets the command name only }
  Cmd := Copy(Args, 1, Pos(' ', Args + ' ') - 1);
  Log('rpcs3_import: ' + Cmd);
  { --detect looks in the usual places and at the root of every fixed drive (a sleeping disk spins up first);
    --save-copy copies a save. Generous limits: the window answers all along (RunHelper). }
  Limit := 300;
  Caption := 'Looking for Killzone 2 in your RPCS3...';
  if Cmd = '--detect' then Caption := 'Looking for your RPCS3...'
  else if Cmd = '--save-copy' then begin
    Caption := 'Copying your RPCS3 save...';
    Limit := 900;
  end else if Cmd = '--save-dryrun' then Caption := 'Looking at your RPCS3 save...';
  Result := RunHelper('rpcs3_import ' + Cmd, ExpandConstant('{app}\toolchain\python\python.exe'),
    '"' + ExpandConstant('{app}\kz2-setup\release\rpcs3_import.py') + '" ' + Args + ' --out "' + OutFile + '"',
    ExpandConstant('{app}'), OutFile, Caption, Limit);
  { status=error: the helper stopped on an unexpected error (rpcs3_import.main); the callers' "did not run" path }
  if Result and LoadStringsFromFile(OutFile, Lines) and (GetArrayLength(Lines) >= 1) and
     (Pos('status=error', Lines[0]) > 0) then begin
    Log('rpcs3_import ' + Cmd + ': stopped on an unexpected error');
    Result := False;
  end;
end;

{ All values of Key in a key=value file, one per line joined by NewLine; '' when none }
function KVAll(Lines: TArrayOfString; Key: String; Sep: String): String;
var
  I: Integer;
begin
  Result := '';
  for I := 0 to GetArrayLength(Lines) - 1 do
    if Pos(Key + '=', Lines[I]) = 1 then begin
      if Result <> '' then Result := Result + Sep;
      Result := Result + Copy(Lines[I], Length(Key) + 2, MaxInt);
    end;
end;

function KV(Lines: TArrayOfString; Key: String): String;
var
  P: Integer;
begin
  Result := KVAll(Lines, Key, #13#10);
  P := Pos(#13#10, Result);
  if P > 0 then Result := Copy(Result, 1, P - 1);
end;

function RpcsArgs(Cmd: String): String;
begin
  Result := Cmd + ' --rpcs3 "' + RemoveBackslashUnlessRoot(RpcsRoot) + '"';
  if AllowOutside then Result := Result + ' --allow-outside';
end;

{ Fills DumpDir/UpdateDir/EbootFile from the player's RPCS3. False = the player left it (the first start asks again). }
function ResolveRpcs3: Boolean;
var
  ResFile, Msg, Probs: String;
  Lines: TArrayOfString;
  Done: Boolean;
  I: Integer;
begin
  Result := False;
  ResFile := ExpandConstant('{tmp}\rpcs3.txt');
  RpcsRoot := RpcsPage.Values[0];
  AllowOutside := False;
  if RpcsRoot = '' then begin
    if not (Rpcs3Import('--detect', ResFile) and LoadStringsFromFile(ResFile, Lines) and (KV(Lines, 'status') = 'ok')) then begin
      MsgBox('No RPCS3 folder was found in the usual places. Start Project Pyrrhus later and give the folder ' +
        'of your RPCS3, or pick the game folders yourself.', mbInformation, MB_OK);
      Exit;
    end;
    RpcsRoot := KV(Lines, 'root');
    if MsgBox('Found RPCS3 at ' + RpcsRoot + #13#10#13#10 + 'Use it for the game files? Setup looks only at ' +
        'Killzone 2 (BCUS98116, BCES00081, BCAS20066, BCJS30032) in it, in place.', mbConfirmation, MB_YESNO) <> IDYES then Exit;
  end;
  Done := False;
  while not Done do begin
    if not (Rpcs3Import(RpcsArgs('--resolve'), ResFile) and LoadStringsFromFile(ResFile, Lines)) then begin
      MsgBox('The RPCS3 lookup did not run.', mbError, MB_OK);
      Exit;
    end;
    if KV(Lines, 'status') = 'ok' then begin
      DumpDir := KV(Lines, 'dump');
      UpdateDir := KV(Lines, 'update');
      EbootFile := KV(Lines, 'eboot');
      Result := True;
      Exit;
    end else if KV(Lines, 'status') = 'approval' then begin
      if MsgBox('RPCS3''s own settings keep some of Killzone 2 outside that folder:' + #13#10 +
          KVAll(Lines, 'outside', #13#10) + #13#10#13#10 + 'Read it there too? Setup looks only at ' +
          'Killzone 2 (BCUS98116, BCES00081, BCAS20066, BCJS30032) in it.', mbConfirmation, MB_YESNO) <> IDYES then Exit;
      AllowOutside := True;
    end else begin
      Probs := '';
      for I := 0 to GetArrayLength(Lines) - 1 do
        if (Pos('problem=', Lines[I]) = 1) and (Pos('|', Lines[I]) < Length(Lines[I])) then   { empty text: the help says it }
          Probs := Probs + Copy(Lines[I], Pos('|', Lines[I]) + 1, MaxInt) + #13#10;
      StringChangeEx(Probs, #31, #13#10, True);   { the lookup breaks long paths with #31 (the box clips long words) }
      Msg := Probs + #13#10 + KVAll(Lines, 'help', #13#10#13#10);
      if MsgBox(Msg + #13#10#13#10 + 'Retry checks again. Cancel leaves the game files for the first start.',
          mbError, MB_RETRYCANCEL) <> IDRETRY then Exit;
    end;
  end;
end;

function SaveDataDir: String;
begin
  if WizardIsTaskSelected('portable') then Result := ExpandConstant('{app}')
  else Result := ExpandConstant('{userappdata}\{#AppDirName}');
end;

{ After a good build: the optional, separate "Import your RPCS3 save" question. Copies only on a yes; an existing
  save is replaced only after a second yes. Counts only; no save contents or names reach the log. }
procedure OfferSaveImport;
var
  ResFile, Dry: String;
  Lines: TArrayOfString;
begin
  ResFile := ExpandConstant('{tmp}\rpcs3-save.txt');
  if not (Rpcs3Import(RpcsArgs('--save-dryrun') + ' --data-dir "' + RemoveBackslashUnlessRoot(SaveDataDir) + '"', ResFile)
          and LoadStringsFromFile(ResFile, Lines)) or (KV(Lines, 'status') <> 'ok') then Exit;
  Dry := KVAll(Lines, 'line', #13#10);
  if MsgBox('Import your RPCS3 save for Killzone 2?' + #13#10#13#10 + Dry + #13#10#13#10 +
      'Optional. It is copied unchanged; RPCS3''s own copy is never touched.', mbConfirmation,
      MB_YESNO or MB_DEFBUTTON2) <> IDYES then begin
    Log('rpcs3 save import: the player said no');
    Exit;
  end;
  Rpcs3Import(RpcsArgs('--save-copy') + ' --data-dir "' + RemoveBackslashUnlessRoot(SaveDataDir) + '"', ResFile);
  if LoadStringsFromFile(ResFile, Lines) and (KV(Lines, 'status') = 'exists') then begin
    if MsgBox('You already have a Killzone 2 save here. Replace it with the RPCS3 one?' + #13#10#13#10 +
        'Files that are only in yours stay.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      Rpcs3Import(RpcsArgs('--save-copy') + ' --overwrite --data-dir "' + RemoveBackslashUnlessRoot(SaveDataDir) +
        '"', ResFile)
    else begin
      Log('rpcs3 save import: kept the existing save');
      Exit;
    end;
  end;
  if LoadStringsFromFile(ResFile, Lines) then begin
    Log(KV(Lines, 'line'));
    if KV(Lines, 'status') = 'copied' then MsgBox('Your RPCS3 save was copied.', mbInformation, MB_OK)
    else MsgBox('The save could not be copied. Nothing was changed in RPCS3.', mbError, MB_OK);
  end;
end;

procedure RunBuild;
var
  Page: TOutputProgressWizardPage;
  Py, Script, Status, Params, L, Name, Pct: String;
  Lines: TArrayOfString;
  RC, Elapsed, P, I: Integer;
  Finished: Boolean;
begin
  DumpDir := DumpPage.Values[0];
  UpdateDir := UpdatePage.Values[0];
  EbootFile := EbootPage.Values[0];
  if WizardSilent then begin
    { Silent install (/SILENT, /VERYSILENT): no pages and no questions. The game paths come from the command line,
      /DUMP=<folder with PS3_GAME> /UPDATE=<update folder> /EBOOT=<EBOOT.elf> (/JOBS=N limits the compile jobs);
      without /DUMP= nothing is built and the first start of Project Pyrrhus asks. The RPCS3 lookup asks questions,
      so it is never used here. }
    DumpDir := ResolveDump(ExpandConstant('{param:DUMP|}'));
    UpdateDir := ResolveUpdate(ExpandConstant('{param:UPDATE|}'));
    EbootFile := ExpandConstant('{param:EBOOT|}');
    if DumpDir = '' then begin
      BuildSkipped := True;
      BuildStopped := True;
      Log('silent install without /DUMP=: nothing built; the first start asks for the game files');
      Exit;
    end;
  end else if SourcePage.Values[0] and not ResolveRpcs3 then begin
    BuildSkipped := True;
    BuildStopped := True;
    Log('rpcs3 import: no game files from RPCS3; the first start asks again');
    Exit;
  end;
  Py := ExpandConstant('{app}\toolchain\python\python.exe');
  Script := ExpandConstant('{app}\kz2-setup\release\firstrun.py');
  Status := ExpandConstant('{tmp}\firstrun.status');
  StopFile := ExpandConstant('{tmp}\firstrun.stop');
  Params := '"' + Script + '" --root "' + ExpandConstant('{app}') + '"' +
    ' --dump "' + DumpDir + '" --update "' + UpdateDir + '"' +
    ' --eboot "' + EbootFile + '"' +
    ' --rpcs3 "' + RemoveBackslashUnlessRoot(RpcsRoot) + '"' +
    ' --toolchain "' + ExpandConstant('{app}\toolchain\llvm-mingw') + '"' +
    ' --log-dir "' + ExpandConstant('{src}') + '" --log-name "' + LogName + '"' +
    ' --status-file "' + Status + '" --stop-file "' + StopFile + '"';
  if StrToIntDef(ExpandConstant('{param:JOBS|0}'), 0) > 0 then
    Params := Params + ' --jobs ' + IntToStr(StrToIntDef(ExpandConstant('{param:JOBS|0}'), 0));
  { RPCS3 paths stay out of the Inno log; firstrun.py's own log redacts them (<RPCS3>/...) }
  if SourcePage.Values[0] and not WizardSilent then Log('firstrun: ' + Py + ' (game paths from the RPCS3 import)')
  else Log('firstrun: ' + Py + ' ' + Params);
  Page := CreateOutputProgressPage('Building Project Pyrrhus', 'From your own game files: usually 5 to 30 minutes.');
  { The wizard has no Cancel after the files are copied: our own Stop. Buttons and the note sit
    under the progress bar; SetProgress in the loop below keeps them answering clicks. }
  StopBtn := TNewButton.Create(Page);
  StopBtn.Parent := Page.Surface;
  StopBtn.Left := Page.ProgressBar.Left;
  StopBtn.Top := Page.ProgressBar.Top + Page.ProgressBar.Height + ScaleY(16);
  StopBtn.Width := ScaleX(110);
  StopBtn.Height := ScaleY(24);
  StopBtn.Caption := 'Stop the build';
  StopBtn.OnClick := @StopClick;
  with TNewStaticText.Create(Page) do begin
    Parent := Page.Surface;
    Left := StopBtn.Left + StopBtn.Width + ScaleX(12);
    Top := StopBtn.Top + ScaleY(4);
    AutoSize := False;
    WordWrap := True;
    Width := Page.SurfaceWidth - Left;
    Height := ScaleY(30);
    Caption := 'Stopping keeps the finished steps: the next start of Project Pyrrhus resumes the build.';
  end;
  Page.SetProgress(0, 1000);
  Page.Show;
  try
    if not Exec(Py, Params, ExpandConstant('{app}'), SW_HIDE, ewNoWait, RC) then begin
      SuppressibleMsgBox('Could not start the build (' + SysErrorMessage(RC) + ').', mbError, MB_OK, IDOK);
      Exit;
    end;
    Finished := False;
    { SetProgress processes the window's messages (the Stop button's click, repaints); Sleep alone would not. }
    while not Finished do begin
      Sleep(250);
      Page.SetProgress(Page.ProgressBar.Position, 1000);
      if LoadStringsFromFile(Status, Lines) and (GetArrayLength(Lines) >= 2) then begin
        if Pos('LOG path=', Lines[0]) = 1 then OurLog := Copy(Lines[0], 10, MaxInt);
        L := Lines[1];
        if Pos('RESULT ', L) = 1 then begin
          Finished := True;
          BuildOK := Field(L, 'ok') = '1';
          BuildStopped := Field(L, 'step') = 'cancelled';
          BuildFailStep := Field(L, 'step');
          { firstrun.py writes the RESULT line and its REASON lines in one replace of the file }
          BuildReason := '';
          for I := 2 to GetArrayLength(Lines) - 1 do
            if Pos('REASON ', Lines[I]) = 1 then begin
              if BuildReason <> '' then BuildReason := BuildReason + #13#10;
              BuildReason := BuildReason + Copy(Lines[I], 8, MaxInt);
            end;
        end else if Pos('PROGRESS ', L) = 1 then begin
          Name := Field(L, 'name');
          Elapsed := StrToIntDef(Field(L, 'elapsed'), 0);
          Pct := Field(L, 'pct');
          P := Pos('.', Pct);
          if P > 0 then Pct := Copy(Pct, 1, P - 1);
          if Name = 'compile' then
            Page.SetText(StepLabel(Name) + ' ' + Field(L, 'done') + ' / ' + Field(L, 'total'),
              'Step ' + Field(L, 'step') + ', elapsed ' + Clock(Elapsed))
          else
            Page.SetText(StepLabel(Name), 'Step ' + Field(L, 'step') + ', elapsed ' + Clock(Elapsed));
          Page.SetProgress(StrToIntDef(Pct, 0) * 10, 1000);
        end;
      end;
    end;
    StopBtn.Visible := False;
    if BuildStopped then
      Page.SetText('Build stopped', 'Start Project Pyrrhus to resume it.')
    else if not BuildOK then begin
      Page.SetText('The build did not finish', 'The install log says why.');
      if BuildReason <> '' then Log('build stopped at ' + BuildFailStep + ': ' + BuildReason);
      if WizardSilent then Log('build: did not finish; the install log says why')
      else ShowBuildError;
    end;
  finally
    Page.Hide;
  end;
end;

procedure MergeInnoLog;
var
  Lines: TArrayOfString;
  I: Integer;
  Home: String;
begin
  { One file per run: Inno's own log appended to firstrun.py's, user folder redacted. }
  if not LoadStringsFromFile(ExpandConstant('{log}'), Lines) then Exit;
  Home := GetEnv('USERPROFILE');
  for I := 0 to GetArrayLength(Lines) - 1 do
    if Home <> '' then StringChangeEx(Lines[I], Home, '%USERPROFILE%', True);
  SaveStringToFile(InstallLogPath(''), #13#10 + '# --- Inno Setup log ---' + #13#10, True);
  SaveStringsToFile(InstallLogPath(''), Lines, True);
end;

{ The game folders the wizard resolved, written whether or not "Build now" is ticked: the launcher's first start
  (a build left for later, or one that stopped at a FAIL) checks these first (firstrun.py --check-first) instead of
  asking again in a console (from Project Helghast v0.1.3). From [Code], not [INI]: Inno's setup log prints every [INI] value.
  Without a build the RPCS3 lookup is not run (it asks questions); the first start's own RPCS3 lookup finds them. }
procedure WritePaths;
var
  Ini: String;
begin
  if not WizardIsTaskSelected('buildnow') then begin
    if WizardSilent then begin
      DumpDir := ExpandConstant('{param:DUMP|}');
      UpdateDir := ExpandConstant('{param:UPDATE|}');
      EbootFile := ExpandConstant('{param:EBOOT|}');
    end else if not SourcePage.Values[0] then begin
      DumpDir := DumpPage.Values[0];
      UpdateDir := UpdatePage.Values[0];
      EbootFile := EbootPage.Values[0];
    end;
  end;
  if (DumpDir = '') or (UpdateDir = '') then Exit;
  Ini := ExpandConstant('{app}\kz2-install.ini');
  SetIniString('paths', 'dump', DumpDir, Ini);
  SetIniString('paths', 'update', UpdateDir, Ini);
  SetIniString('paths', 'eboot', EbootFile, Ini);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and WizardIsTaskSelected('buildnow') then begin
    RunBuild;
    if BuildOK and SourcePage.Values[0] and (RpcsRoot <> '') and not WizardSilent then OfferSaveImport;
  end;
  if CurStep = ssPostInstall then WritePaths;
  { The folder is ours from now on (DirIsOurs): a later update or this uninstaller may delete what it made here }
  if (CurStep = ssPostInstall) and DirOwned then
    SaveStringToFile(ExpandConstant('{app}\{#OwnedMarker}'),
      'This folder is a Project Pyrrhus install. Its setup and uninstaller delete only the folders they made here.' + #13#10, False);
  if CurStep = ssDone then MergeInnoLog;
end;

procedure AskDeleteSaves(Dir: String);
begin
  if DirExists(Dir) and not UninstallSilent then
    if MsgBox('Delete your Project Pyrrhus saves and settings too?' + #13#10 + Dir + #13#10 + #13#10 +
              'No keeps them for a later install.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Dir, True, True, True);
end;

procedure AskDeletePortableSaves(App: String);
begin
  { only our own install's gamedata, never through a junction or symbolic link }
  if not OwnedDir or not NoLinkOnWay(App, 'gamedata') then Exit;
  if not DirExists(App + '\gamedata') or UninstallSilent then Exit;
  if MsgBox('Delete your Project Pyrrhus saves and settings too?' + #13#10 + App + '\gamedata' + #13#10 + #13#10 +
            'No keeps them for a later install.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then begin
    DelTree(App + '\gamedata', True, True, True);
    RemoveDir(App);
  end;
end;

{ launch.py install_key: six hex digits of SHA-256 over the install folder's path as UTF-16LE, after "/" -> "\",
  A-Z lower-cased (Lowercase is ASCII only, as the Python side) and trailing "\" removed (not after a drive letter).
  The launcher computes the same from its own folder, so the uninstaller finds this install's second VFS place
  without reading anything the launcher wrote. }
function InstallKey(App: String): String;
var
  S: String;
begin
  S := Lowercase(App);
  StringChangeEx(S, '/', '\', True);
  while (Length(S) > 3) and (S[Length(S)] = '\') do
    S := Copy(S, 1, Length(S) - 1);
  Result := Copy(Lowercase(GetSHA256OfUnicodeString(S)), 1, 6);
end;

{ Delete one VFS folder the launcher and the game made: first its links (PS3_GAME, the link check's link-test) with
  RemoveDir, which on a junction removes the link only and never its target; then, only when no link is left, the
  folder whole (the game's caches, /dev_hdd0 and /dev_hdd1 files, trophies, link.json). When a link is still there
  (it could not be removed, or PS3_GAME is a real folder with the player's files), nothing is deleted by recursion:
  the [UninstallDelete] lines remove only the named files beside it. }
procedure RemoveVfsFolder(Dir: String);
begin
  if (Dir = '') or not DirExists(Dir) then Exit;
  if IsReparse(Dir) then begin
    Log('VFS folder kept (it is itself a junction or symbolic link): ' + Dir);
    Exit;
  end;
  RemoveDir(Dir + '\PS3_GAME');
  RemoveDir(Dir + '\link-test');
  RemoveDir(Dir + '\link-test-target');
  if DirExists(Dir + '\PS3_GAME') or DirExists(Dir + '\link-test') then begin
    Log('VFS folder kept (a link or a folder with files is still in it): ' + Dir);
    Exit;
  end;
  DelTree(Dir, True, True, True);
end;

{ True for a folder named vfs-<something> directly in our own LOCALAPPDATA folder: the only kind of path a [vfs] alt
  record is acted on (a hand-edited record cannot point the uninstaller anywhere else). }
function IsOwnAltVfs(Dir: String): Boolean;
begin
  Result := (Dir <> '') and
            (CompareText(RemoveBackslashUnlessRoot(ExtractFileDir(Dir)), ExpandConstant('{localappdata}\{#AppDirName}')) = 0) and
            (CompareText(Copy(ExtractFileName(Dir), 1, 4), 'vfs-') = 0) and (Length(ExtractFileName(Dir)) > 4);
end;

{ The shared second place of an earlier unreleased launcher (vfs in our LOCALAPPDATA folder) served whichever install
  linked it last; launch.py migrate_alt leaves "a link to another game folder ... for its own install". The same rule
  here: it is this install's only when its link.json target is this install's game folder ([paths] dump + PS3_GAME,
  as json.dump writes it: "target": "...", backslashes doubled). No record, another target or a name json.dump
  escapes (non-ASCII) keeps it. }
function LegacyVfsIsOurs(Dir: String): Boolean;
var
  J: AnsiString;
  T: String;
begin
  Result := False;
  T := GetIniString('paths', 'dump', '', ExpandConstant('{app}\kz2-install.ini'));
  if (T = '') or not LoadStringFromFile(Dir + '\link.json', J) then Exit;
  T := AddBackslash(T) + 'PS3_GAME';
  StringChangeEx(T, '\', '\\', True);
  Result := Pos(Lowercase('"target": "' + T + '"'), Lowercase(String(J))) > 0;
end;

{ Every VFS folder this install made: vfs in the install folder, its own second place (computed, and as the launcher
  recorded it in kz2-install.ini [vfs] alt, in case the two spell the folder differently), and the one shared second
  place of an earlier unreleased launcher (vfs in our LOCALAPPDATA folder) when it links this install's game folder
  (LegacyVfsIsOurs; another install may still use it). }
procedure RemoveVfsFolders;
var
  Rec: String;
begin
  RemoveVfsFolder(ExpandConstant('{app}\vfs'));
  RemoveVfsFolder(ExpandConstant('{localappdata}\{#AppDirName}\vfs-') + InstallKey(ExpandConstant('{app}')));
  Rec := GetIniString('vfs', 'alt', '', ExpandConstant('{app}\kz2-install.ini'));
  if IsOwnAltVfs(Rec) then
    RemoveVfsFolder(Rec);
  Rec := ExpandConstant('{localappdata}\{#AppDirName}\vfs');
  if LegacyVfsIsOurs(Rec) then
    RemoveVfsFolder(Rec)
  else if DirExists(Rec) then
    Log('shared VFS folder kept (it does not link this install''s game folder): ' + Rec);
end;

{ True when App holds nothing but our marker and the uninstaller's own files (unins000.exe, .dat, .msg, which Inno
  removes after this step): only then may the marker go. }
function OnlyUninstallerLeft(App: String): Boolean;
var
  R: TFindRec;
  N, E: String;
begin
  Result := True;
  if FindFirst(AddBackslash(App) + '*', R) then begin
    try
      repeat
        N := R.Name;
        E := Lowercase(ExtractFileExt(N));
        if (N <> '.') and (N <> '..') and (CompareText(N, '{#OwnedMarker}') <> 0) and
           not ((CompareText(Copy(N, 1, 5), 'unins') = 0) and ((E = '.exe') or (E = '.dat') or (E = '.msg'))) then begin
          Result := False;
          Break;
        end;
      until not FindNext(R);
    finally
      FindClose(R);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { Ask before removing saves, default keep (silent uninstall keeps them). A normal install keeps saves in
    APPDATA, a portable one in the install folder (launch.py data_dir: gamedata). }
  if CurUninstallStep = usUninstall then begin
    { Never in a folder that is not ours (DirIsOurs: the marker, or an install from before it) }
    if not OwnedDir then begin
      Log('uninstall: ' + ExpandConstant('{app}') + ' has no {#OwnedMarker} and no launcher; its folders are left alone');
      Exit;
    end;
    { The links to the dump go first (RemoveDirectory on a junction removes the link only, never the target). }
    RemoveVfsFolders;
    Exit;
  end;
  if CurUninstallStep <> usPostUninstall then Exit;
  AskDeleteSaves(ExpandConstant('{userappdata}\{#AppDirName}'));
  { Nothing more in a folder that is not ours: not its gamedata, not its marker, not the folder }
  if not OwnedDir then Exit;
  { Portable: launch.py's data folder is the install folder itself (gamedata = cellSaveData). }
  AskDeletePortableSaves(ExpandConstant('{app}'));
  { The marker goes last, in code, so every [UninstallDelete] line above still found the folder ours, and only when
    nothing but the uninstaller's own files is left. Kept gamedata (a "No", a silent uninstall) or a locked file keeps
    it (an install from before the marker gets one), so a reinstall into the same folder is not refused. }
  if OnlyUninstallerLeft(ExpandConstant('{app}')) then
    DeleteFile(ExpandConstant('{app}\{#OwnedMarker}'))
  else begin
    if not FileExists(ExpandConstant('{app}\{#OwnedMarker}')) then
      SaveStringToFile(ExpandConstant('{app}\{#OwnedMarker}'),
        'This folder is a Project Pyrrhus install. Its setup and uninstaller delete only the folders they made here.' + #13#10, False);
    Log('uninstall: ' + ExpandConstant('{app}') + ' still holds files; {#OwnedMarker} stays');
  end;
  RemoveDir(ExpandConstant('{app}'));
end;
