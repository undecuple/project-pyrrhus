# Changelog

All notable changes for players, newest first, in the style of [Keep a Changelog](https://keepachangelog.com/). The
port is early and experimental (partly playable): see [RELEASE-CRITERIA.md](docs/RELEASE-CRITERIA.md). Versions follow
`vMAJOR.MINOR.PATCH`; up to `v0.1.13` every release was a GitHub pre-release, from `v0.1.14` they are full releases.

## [Unreleased]

### Added
- **Opt-in developer change, combat freezes from the SPU DMA watchdog (patch 7024, #118):** with `KZ2_DMA_REPEAT_PROGRESS=1` the watchdog that slows an SPU job re-reading the same memory over and over (1 ms per read after 2 ms) no longer slows a job whose registers change between the reads, that is a job that is working rather than waiting (up to `KZ2_DMA_REPEAT_PROGRESS_MS`, default 100 ms, per episode). The AI job AI.TerrainReappearance re-reads one 512-byte block hundreds of times as part of its work; slowed down, it ran up to a second while the main thread waited for it. Real waits are still slowed as before, and the game's own state is the same either way. Off by default until a timed comparison; host test `test_dma_repeat_progress.sh`.
- **Opt-in developer change, main-thread cost of SPU coherency checks (patch 7025, #121):** with `KZ2_COH_DECAY_MS=N` the table of memory lines that SPU jobs have reserved is swept every N ms, so lines no SPU job is using any more stop sending every main-thread write to them through the slow, locked path. Lines with a live reservation and watched lines are always kept. Off by default until a timed comparison (try 100); host test `test_coh_decay.sh`.
- **Keyboard and mouse (issue #123):** the mouse wheel can be bound like a key: `WheelUp` and `WheelDown` in `keybinds.ini` (for example `triangle = Q, WheelDown` to change weapon with the wheel), or scroll the wheel on the Keyboard page when it asks for a key. Each notch is one press. Nothing is bound to the wheel by default. Thanks to Jiahang-Yang for the request.
- **Sound (issue #119):** a stereo output option: `stereo = 1` under `[audio]` in `gameplay.ini` (or `KZ2_AUDIO_STEREO=1` for one run) tells the game the sound output is stereo, so it makes its own stereo mix for headphones and stereo speakers instead of a 5.1 mix folded down to two channels (the fold-down put the rear reverb into the dialogue). Off by default (`auto`, which is `0` in this version); a new `gameplay.ini` lists it. Thanks to UncleAggro for the report and the test.
- **Antialiasing, experimental and off by default (patches 2303, 6113, issue #120):** the switch `LD_AA_DIAG2=1` draws the game's 2x antialiased scene on a real 2-sample target with the console's diagonal sample pattern, instead of two samples side by side, which is meant to let the game's own edge smoothing work on near-horizontal edges as on the PS3. What the game reads back stays the same. Not yet tested on a GPU; it stays off until it is.
- **macOS post effects, first part of the fix for #88 (patches 6114, 6115, 6116; off by default, for testing):** with `PS3RECOMP_ENG_SYNC_WB=1` the Mac renderer copies the game's render targets back to memory at the same points the PS3 has them there, so depth of field, bloom, ILR and grain no longer read old pixels; Intel Macs also get the needed sync before each copy. Not yet tested on a Mac, so the stop-gap that turns these effects off on Apple silicon stays until a test run confirms the fix; Windows is unchanged.
- **Experimental macOS developer build:** native ARM64/Metal build script, a Cocoa run-loop bridge and portable runtime fixes. The synthetic boot passes on an Apple M4 Pro offscreen and in a window. With the LGPL-only FFmpeg that `tools/runtime/ffmpeg-lgpl-macos.sh` builds, Killzone 2 1.29 runs on that Mac through the movies, the menu and into the first mission, in the contributor's scripted runs (no physical controller); the SPU post effects start off there and other gaps are in [KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md). See [the Mac build instructions](docs/BUILDING.md#building-on-macos).

### Fixed
- **Shadows (patch 2190, issue #115):** the pixel shaders that compare against a shadow map no longer fail to compile on Windows, so the object shadows they draw (under furniture, along walls) are no longer skipped. They are compiled as before first and, only when that fails (on Windows), again for shader model 5.1, which has room for the shadow samplers; on Linux and the Steam Deck (Proton) they compile as before, as Proton cannot compile these shaders for shader model 5.1. Every other shader is unchanged and keeps its cached copy. Found and measured by Simon3Sarkis. Not yet compared by eye with the PS3.
- **macOS (issue #88):** on Apple ARM64 the post effects (depth of field, bloom, ILR/vignette, film grain) start off, because on the Metal renderer they smeared and washed out the picture; `KZ2_DOF=1` and `KZ2_POST_CLEAR=0` turn them back on for testing. Windows and Linux keep their defaults. Reported by erikomis. A temporary measure until the cause is fixed.
- **Mouse look (issue #124):** the mouse now aims the mounted guns (the cruiser's broadside gun) and the EXO's view, which before could only be aimed with a pad. It uses the same sensitivity as on foot and the game's own turning limits. Not yet tried in the game; `KZ2_MOUSE_MOUNTED=0` switches it off. Thanks to Jiahang-Yang for the report.
- **Speed, SPU (issue #117):** the setup and the portable zip now carry the native SPU job table, so the first-run build puts the faster native code for skinning, the post-processing passes, EdgeAnim and VertexJob into the game again (0.1.13 and 0.1.14 left every one of them on the slower translated code: about +4 fps in the reporter's same-run comparison). An existing install rebuilds its SPU code once on its next start. The build now stops with a clear message if the table is missing instead of quietly building without it. Thanks to UncleAggro for the report and the measurement.
- **macOS fibers:** a finished job fiber of the game's scheduler is reused instead of freed. Each new fiber had a 32 MiB stack that macOS's `makecontext` zeroed, 3.7 % of all samples.

### Changed
- **Opt-in developer change, one sleep helper for short guest sleeps (patch 6112):** with `PS3_USLEEP_HELPER=1`, a guest sleep of 1 ms or more re-arms one timer per thread instead of creating and closing a timer every call, and a guest thread that polls with back-to-back sleeps under 1 ms (64 in a row for over 5 ms, the detector from the J-Stars port's patch 6009) waits on that timer instead of spinning a CPU core. The main thread keeps its precise spin unless `PS3_USLEEP_WAIT` selects it (`all`, `main`, thread names, `-name` to exclude). Off by default; the game sees the same results, only wake-up timing changes. Not yet measured in the game.

## [0.1.14] - 2026-11-30 (release)

### Added
- **Game-file check:** if you pick the folder that holds your disc image instead of the image itself, and it holds exactly one `.iso` and no `PS3_GAME`, the setup and the console ask once and use it (the launcher and RecompLauncher take it and say so in the log). If you pick `dev_hdd0\game` as the update, the folder of your own disc's title id in it is offered the same way.
- **Game-file check:** the disc, the update and the EBOOT are compared by release (US, Europe, Asia, Japan), and a mismatch is said first in plain words, such as "Your disc is the European version (BCES00081), but this EBOOT is from the US release (BCUS98116)". The messages name your own disc's title id, including the `dev_hdd0\game\<id>` folder, instead of a US example.
- **Game-file check:** the update message says what the folder holds: an update package (`.pkg`) that is not installed yet, another region's update, or another version (from its `PARAM.SFO`). A picked file that is the encrypted `EBOOT.BIN` gets one line saying the port needs the decrypted `EBOOT.elf`, with a link to [GETTING-FILES.md](docs/GETTING-FILES.md).
- **Game-file check:** when the same check fails twice in a row with the same unchanged files (within an hour), a short numbered guide pointing to [GETTING-FILES.md](docs/GETTING-FILES.md) follows the check's own lines. The launcher's `logs\launcher.log` now records the check's result and its check ids (no paths), so a support package shows why the setup stopped.
- **First-run build:** on Windows it now runs with a clean search path (only its own compiler, CMake, Ninja and Python and the Windows folders), so another MinGW or GCC installed on the PC can no longer be picked up by mistake; a folder with letters outside A to Z (such as an accented user name) gets a clear warning in the setup and in the first-run check
- **Setup:** installs only into an empty or new folder, or over an earlier Project Pyrrhus install; a folder that already holds other files is refused, and the setup and the uninstaller delete their own folders only in a folder that is a Project Pyrrhus install (marked by `kz2-owned.txt`), so they never delete files they did not put there. They never delete through a folder link (a junction or symbolic link), and an uninstall that keeps your portable saves keeps the folder's mark, so you can install into it again
- **Releases:** from 0.1.14 a release is a full GitHub release (0.1.1 to 0.1.13 were pre-releases); the port is still early and experimental. The portable zip is now named `Project-Pyrrhus-<version>-Windows-x64.zip` (it was `-portable.zip`), so launchers can tell which system it is for
- **First-run build:** with under 8 GiB of free memory when the build starts, its steps run at below-normal priority so the PC stays usable while it compiles; with more, nothing changes. Adapted from Project Vekta
- **Launcher:** "Make a support package" in the Start menu (or `Project Pyrrhus.exe --support-package` in a portable folder) writes one zip of the newest logs, up to 10 crash reports, your settings and a few facts about the PC, with your user folders, account name, network server names and the PC's name left out, for you to attach to a bug report; nothing is uploaded ([TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md#where-the-logs-are-and-what-to-attach-to-an-issue)). Adapted from Project Vekta
- **Releases:** each tagged release gets a signed build-provenance statement for the setup program and the portable zip, which anyone can check with `gh attestation verify <file> --repo undecuple/project-pyrrhus` (adapted from Project Vekta). The workflow step has not run yet; it first runs at the next tag
- **RecompLauncher:** the portable zip carries a `recomplauncher.json`, the file the launcher reads to set the game up from your own copy (disc dump or decrypted ISO, the 1.29 update and, if it is not in the update folder, the decrypted EBOOT), start it and show its display, pad layout and button prompt settings; a "Get it on RecompLauncher" badge is in the README. Not yet tried in the launcher itself
- **README:** badges and section dividers restyled in the site's colours; the divider images are drawn by a small generator and checked by a test
- **Website:** the project page is now a game-style menu (arrow keys, Enter and Esc, or a game pad) with an in-page screenshot viewer (previous and next, swipe, Esc to close); it works without scripts, and a plain page (`plain.html`) carries the same content. The page's only script is its own and uses no network or storage.
- **Setup and launcher:** a [troubleshooting page](docs/TROUBLESHOOTING.md) organised by what you see (setup or build fails, black screen or nothing on Play, a stop at the menu, a pad not detected, slow or stuttering), with where the logs are and what to attach to an issue; the [FAQ](docs/FAQ.md) now says what installing an update keeps and what it rebuilds, and says that only the DualShock 4 has been hand-tested (other pads are untested).

### Fixed
- **Speed of source builds (patch 6107):** a Windows build made from the source after the 2026-11-25 SPU changes ran at about 3 fps: a quirk of the Windows linker read the switches of the fast SPU path from the wrong place, so every SPU job fell back to the slow path. Each switch now has its own storage, and a host test (`tools/runtime/test_spu_gate_weak_pe.sh`, run in CI) checks the linked result.
- **Synchronization:** preserve the recursive attribute when creating a lightweight mutex, return “busy” for a contended nonblocking lock attempt, and reject misaligned cellSync mutexes before touching their memory. Adapted from ps3recomp PR #621 by Max Leiter; covered by host regression tests without game data. No game run was performed for these changes.
- **SPU math on ARM64 (patch 6086):** `fma`, `fms` and `fnms` now flush subnormal results to zero on hosts without SSE4.1, as the Windows build does. A new host test runs all 150 SPU helpers on both paths and found these three the only ones that differed; all now match bit for bit. On builds without SSE4.1 only, the double-precision helpers (`dfa`, `dfs`, `dfm` and the four fused forms) now pick the NaN a result keeps by the x86 rule, step by step in written order, instead of leaving it to the compiler's operand order (found by the same test in CI: `dfma` and `dfnma` differed when two inputs of a word were NaN); builds with SSE4.1, the Windows build included, compile the same code as before.
- **macOS speed, SPU (patches 7041, 7042):** on Apple ARM64 the SPU helpers that dominated a first-mission profile now run as NEON, bit for bit the same as the Windows build's SSE4.1 paths (all 150 helpers, 3,000,000 cases):
  - `shufb` and its `ra == rb` and hoisted forms took 35.7 % of all process samples as a byte loop;
  - `xr_mask`, the quadword byte permutes (`rotqby` and the rest) and `fma`/`fms`/`fnms` came next.
  In the contributor's scripted runs on an Apple M4 Pro (60 s windows of the first mission) gameplay went from about 5 to 24-27 frames per second. Host test `test_spu_neon_coverage.py` covers every `shufb` control byte and every byte-permute shift.
- **macOS speed, SPU masks (patch 7044):** the exponent-255 word test every float helper runs now returns at once in the usual case and tests three or four words in one go. It had been the largest single item of the profile.
- **SPU entry gate and fma flush (patch 7045):** every lifted SPU function no longer re-tests five debug switches on entry: once spu_hop_init has read them all off, the gate is one load (on every host; with any of `SPU_LS_LOWREAD`, `SPU_SMC_WATCH`, `SPU_WWS_PROBE` or `SPU_LS_WATCH` set nothing changes). On ARM64 the `fma` subnormal flush is three vector instructions instead of four branchy word tests, the same words as before.
- **Opt-in developer change, macOS audio plugins (patch 7043, lift):** the Amadeus audio plugin modules are now lifted at LS 0x8400, where the audio job loads them, and are recognised by their header (the job DMAs a heap copy). Before, they ran in the SPU interpreter: 25-30 million steps a second and 13 % of all samples in combat. The lifted code is used only when its bytes match what was loaded. Opt-in (`KZ2_SPU_AMADEUS_PLUGINS=1`, set by the macOS lift script `tools/lift-kz2-macos.py`, which is not in the repository yet), so the Windows build and other lifts are unchanged until it is checked there. It has not yet been seen running in a scene that loads the plugins.
- **Opt-in developer change, SPU code no longer interpreted (lift seeds):** eleven SPU function entries that only a computed branch reaches -- in the EdgeAnim, particle manager, particle update and Amadeus jobs -- are now lifted from `re/spu_entry_seeds_v129.tsv`, found with `SPU_INTERP_HIST=1`. Opt-in (`KZ2_SPU_ENTRY_SEEDS=1`, set by the macOS lift script `tools/lift-kz2-macos.py`, which is not in the repository yet), so the Windows build and other lifts are unchanged until it is checked there. They had been the SPU interpreter's whole remaining load, about 1 % of one thread in the cruiser; a run from the mission start into play entered the interpreter zero times.
- **macOS boot stall (patch 6089):** lightweight condition variables (`sys_lwcond`) now wait and wake on every host. Their wait and signal used to compile only on Windows: elsewhere a wait returned at once without releasing its mutex, so the game's file-streaming threads deadlocked on the first read and the screen stayed black.
- **macOS fonts (patch 6109):** the system fontset now finds `fonts/` next to the executable on macOS, where there is no `/proc/self/exe`; the FIOS cache stamp reads the executable path the same way.
- **macOS speed, frame thread (patch 6087):** the frame thread's sleep between FIFO passes was a no-op everywhere but Windows, so it spun at the outer loop's full rate -- ~35k message pumps a second, each a dispatch to the main queue, and a busy core. It sleeps 4 ms like the Windows build now (`nanosleep`, which takes waits past one second; host test `test_posix_sleep_ms.py`): pumps dropped 122x (in the contributor's 400 s scripted session, ~280 per 10 s; it was ~34,600).
- **POSIX SPURS kernel wake (patch 7046):** the SPURS kernel threads signal each other without the lock when nobody sleeps, and a waiter watches for new work for 20 us (`KZ2_KWAKE_SPIN_US`, 0 = off) before it sleeps. Windows keeps its own path. Host test `test_kwake_posix.py` checks that no signal is lost.
- **POSIX SPURS kernel wake (patch 7047):** all generation counter accesses are atomic, so a signal can advance the counter while a waiter reads it. Signaling still skips the mutex when no waiter is asleep.

## [0.1.13] - 2026-11-13 (pre-release)

### Added
- **Online:** an Online settings window (Start menu > Online settings) to choose Off, a compatible server, or a community server you add yourself, one at a time. Killzone 2 does not play online yet; the choice is kept for later updates.

### Changed
- **Performance:** in busy scenes the renderer spends less time checking textures: it now asks Windows which memory pages were written instead of re-reading every texture each frame. In the busiest views of our scripted Corinth Sands runs under Proton the slowest frames got about 2.8 ms faster; average fps did not change measurably. `LD_TEX_WW=0` turns it off.

### Fixed
- **Setup and launcher:** when RPCS3 lists Killzone 2 as a decrypted .iso disc image, setup now reads that file, the same way it does when you pick the .iso yourself, instead of saying it is not a folder (reported by u/NoReplacement5381 on Reddit). An encrypted .iso is still refused. When no decrypted EBOOT.elf is found, the message now says so once instead of twice.
- **Setup and launcher:** a native Windows first-run build no longer rejects its freshly generated Lua unwind continuations when Python writes the lifted sources with CRLF line endings. The generation receipt now hashes the source bytes that were actually written; the focused test and all 38 release-tool Python tests pass on Windows 11 with Python 3.12.10. A patched v0.1.12 portable payload then completed all seven first-run steps in about 11 minutes, passed the final build check and started through the packaged launcher. No screenshot was taken, so the picture was not checked. Contributed by @Tzeentchnet (#69).

## [0.1.12] - 2026-11-10 (pre-release)

### Added
- Options > Display has a **Skip intro (next start)** choice, saved in `display.ini`. It is off by default; `KZ2_SKIP_INTRO=0|1` overrides it for one run (#43). With it on, the game starts at the main menu, past the language and brightness pages and the intro movie. Switching it on and off in the menu was checked under Proton.

### Changed
- Your EBOOT is now recognised by its SHA-256, else by its program segments, so a correct 1.29 EBOOT made by a tool that pads the file differently is still accepted. The messages name only what is wrong and the EBOOT the port needs (title id, version, region). A 1.29-sized EBOOT whose contents differ (patched or damaged) gets a warning saying so. Checked with the real EBOOTs and in the setup wizard under Proton.

### Fixed
- The setup's EBOOT page check could not run since 0.1.11 (a file it needs was not packed with it), so a still-encrypted EBOOT was only caught at the first build step. It is packed again, and the page now gives the same verdict as the first-run check; in the wizard under Proton it answers in under a second.
- When one of the game's scripts hits an error the game is built to recover from, it now recovers as on the PS3 instead of quitting (checked with a forced error). This may be the cause of the quit in #49: the reported log matches the forced error line for line, but the error there has not been reproduced yet and which script raises it is not known; the game's log now records a script's own error message, so a log from the moment it happens can name it.

## [0.1.11] - 2026-11-05 (pre-release)

### Added
- The European (BCES00081), Asian (BCAS20066) and Japanese (BCJS30032) discs are accepted as untested support, each with the 1.29 update of its own region. The code is the same (the 1.29 EBOOT is identical in all four regions), the disc data differs, and no one has played them through yet. The first-run check says "untested" and goes on (#48).
- `aim_assist_strength` in `gameplay.ini` (0 to 4, default 1 = the game's own strength) scales the aim assist's slowdown and pull.

### Changed
- The European, Asian and Japanese discs use their own title id for the update folder, saves and trophies; the log names the disc's and the update's ids and warns when they differ.
- Trophies are read from the running region's update when several regions' updates are installed.
- A disc of one region with another region's update is refused, and the message names both regions; a dump whose game archive belongs to another region's disc fails the archive check (A1).
- "Use my RPCS3 install" finds any of the four discs and always pairs it with the update of its own id.
- With a controller and `aim_assist = off`, the game's own stick smoothing stays; only the target help is removed. Mouse look is unchanged.

### Fixed
- Japanese, Korean and Chinese text is no longer blank: the game's system font now includes Noto Sans CJK (OFL), cut to the characters the game uses, with the Japanese, Korean, Simplified, Traditional and Hong Kong letterforms chosen by the game's language (the PS3 drew all Han characters in Japanese style).
- A crash with a stack overflow (0xC00000FD) when the game stopped itself after an internal error: the game now closes with a message and a log line instead (#49). The error that started it is not found yet; the log now records it.

## [0.1.10] - 2026-11-04 (pre-release)

### Added
- Optional DSU (cemuhook) motion: with `dsu_port = on` (or the server's port) in `gameplay.ini`, a pad whose gyro reaches Windows through DS4Windows, DualSenseX, BetterJoy, a Steam Deck or a phone DSU app turns the valves and arms the demolition charges by tilting, as a SIXAXIS does. Off by default; talks only to 127.0.0.1. Not yet tried with a real DSU server.

### Changed
- The European and Asian discs, planned for this version, move to 0.1.11, still as untested support (#48); this version supports only the US disc (BCUS98116) with the 1.29 update.
- SPU float values with an all-ones exponent take exact vector paths by default: the vertex job costs less per load, and the results are bit-identical to before (`KZ2_SPU_XRV=0` restores the old paths).
- The 8x8 light-probe tiles have their own texture pool by default (it was off in 0.1.9 until checked on a real display; LD_TILE_POOL=0 turns it off): far fewer texture uploads in busy scenes, same picture.

### Fixed
- Demolition charges now arm from the right stick (or Z/X) on a controller without a motion sensor: the arm windows are 42.5–47.5°, not the 33.4–37.3° assumed before, so the stick now tilts to 46° from a bit past half way (found and measured by Feralnet, #47). Checked by a test of the tilt maths only; not yet tried in the game.

## [0.1.9] - 2026-11-04 (pre-release)

### Fixed
- Russian text: letters the game's own fonts lack (Cyrillic, Greek) are drawn from a bundled Noto Sans; before, a Russian game showed only punctuation (#39).

### Added
- `gameplay.ini` is created next to `keybinds.ini` with every setting the game reads (aim assist, crouch and cover toggle, motion, the `[mouse]` keys) at its default, when the installer or the launcher finds none; an existing file is never changed.
- Keyboard: Z and X (`tilt_left` / `tilt_right` in `keybinds.ini`) turn valves and arm demolition charges: hold one to grab and tilt, then the other; they do nothing anywhere else.

### Changed
- The physics ray-cast job's bytecode loop has a native version, the same output bit for bit (off by default, KZ2_NATIVE_JOB_RAYCAST=1 turns it on; no measured fps change yet).
- An optional path for the game's small light-probe textures, which no longer fill the texture cache: about 40 % less GPU work per draw in a heavy scene (off by default, LD_TILE_POOL=1 turns it on; not yet checked on a real display).
- When a frame's GPU commands are filled in late, the renderer now continues as soon as they arrive instead of at its next 4 ms check: these waits are about 40 % shorter in a heavy scene, for a small fps gain (on by default; KZ2_PARK_WATCH=0 turns it off).

## [0.1.8] - 2026-11-03 (pre-release)

### Fixed
- The game's internal clock reads the real date on Windows (it read January 1970); save dates were already correct.
- If the window's back buffer cannot be fetched, the present skips its copy and resizes the window at the next present instead of using an empty buffer (this case was not reached in our runs).

### Changed
- Character skinning on the SPU side runs as native code: about twice as fast per batch, the same output bit for bit (on by default; KZ2_NATIVE_JOB_SKIN=0 turns it off).
- Options > Display has a VSync row (on by default; off allows tearing), and a frame that the screen is not ready for is skipped instead of holding up the game.
- The texture cache size is a setting; the default stays at 8,192 entries.
- The particle vertex relight and packing run as native SSE code by default, the same output bit for bit and about 5 % less SPU time for that job (KZ2_NATIVE_JOB_VJLIGHT=0 goes back to the previous native form, KZ2_NATIVE_JOB_VJVERT=0 to the recompiled SPU code).
- FSR 1 now runs before the HUD: the HUD, crosshair and subtitles are drawn at the window's resolution, not upscaled.
- The game folder can be read in place: with a new install the launcher makes no folder link (writes go to the install's vfs folder; saves and settings stay where they are).

## [0.1.7] - 2026-11-02 (pre-release)

### Added
- `gameplay.ini` `motion = auto|on|off`: `auto` uses the controller's own tilt when it has a working accelerometer and the right stick otherwise; `off` always uses the right stick; `on` only the controller's tilt. The log says when a pad is reached over XInput (no motion sensors) and what that means for valves and charges (#36).
- Options > Display: Field of view (45-75, 45 = original; first-person only, cutscenes keep theirs), Upscaling (Off / FSR 1) and Sharpness rows, saved in display.ini (KZ2_FOV, RSX_UPSCALE, RSX_UPSCALE_SHARPNESS for one run). The shader cache is rebuilt once after this update (the renderer's sources changed).

### Fixed
- Demolition charges could not be armed, and valves turned only part way, with a controller that has no motion sensor or a pad mapper that stops the stick a little short of its end (a soft-lock in Blood Meridian). The game's valve and charge code follows the tilt with a one-degree dead band, and a charge arms only between about 33 and 37 degrees, so the old stand-in armed only in the last 4 % of the stick's travel. The right stick now drives that code directly: hold L1 and R1 as the game asks and push the stick more than half way. A virtual pad that reports a gyro or an empty motion sensor no longer counts as a motion controller. Tested with host tests; not yet played through a valve or charge in the game (#36).
- With a controller scheme other than Standard 1 (or the Modern layout), the keyboard followed the buttons instead of the actions: F aimed and the right mouse button meleed. On foot, every key now does the action its `keybinds.ini` line names (right mouse zooms, F melees) whatever the layout; menus are unchanged. Checked under Proton with the Original and Modern layouts.
- Build fixes for a Linux host (#34): both CMake toolchain files set `CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY`, so a cross build no longer picks up host packages (`mingw-w64.cmake` now uses the distribution's MinGW-w64 sysroot, or `KZ2_MINGW_SYSROOT`, as its root path); a different `--toolchain` starts a fresh configure; the fall-back to the system GCC MinGW-w64 prints a note naming `--toolchain`. Checked with a test project and our own build, not on a real Fedora, Debian or Arch host.
- The sky in the first level is no longer green. Textures that came after a full upload buffer were skipped and stayed empty; the buffer is now submitted and the texture uploaded. Shown in scripted runs, not yet confirmed on Windows.

### Changed
- Particle vertex generation (the particle vertex job's vertex emitter, including its DMA transfer to the GPU buffer) runs as native code by default (bit-exact against the recompiled SPU code on recorded and synthetic inputs; 10-22 % less SPU time for that job in play; KZ2_NATIVE_JOB_VJVERT=0 turns it off).
- Known issues and roadmap: offline Skirmish with bots works (checked in a scripted run on one map); the docs had said it was not in the port.
- The game's fast path for system library calls keeps the caller's TOC slot, as the full path does (adapted from a J-Stars Victory VS+ PC port by Tsamiuy, MIT). The translated Killzone 2 code does not read that slot today; it guards against a later toolkit change.
- The README and NOTICE list the project's official channels, and say that builds come only from this repository's GitHub Releases.
- CI runs in a smaller Nix shell without RPCS3 and the GPU tools, which were built from source on every run; the checks and host tests are the same.

## [0.1.6] - 2026-10-30 (pre-release)

### Added
- Mouse look: the mouse turns the view directly through raw input, with no acceleration or smoothing. Sensitivity, zoomed sensitivity and inverted Y are set in `gameplay.ini` under `[mouse]` (`mouse_look`, `mouse_sensitivity`, `mouse_zoom_sensitivity`, `mouse_invert_y`). The pointer stays inside the window while you play and is let go in menus, when paused, or when you switch to another window. It does not work in vehicles or on mounted guns yet. Only checked in scripted test runs so far, not yet by hand. Adapted from Project Helghast.
- The game's menu shows the installed Project Pyrrhus version, and, when "Check for new versions" is on and the launcher's check found one, the newer release. The launcher passes this to the game in `version.ini`; the game itself still connects to nothing. `KZ2_VERSION_LINE=0` hides the line.
- The first lines of the game's log name the port version, when it was built, its patch set and whether it is an installed or portable copy.
- One more SPU job routine runs natively by default: the particle vertex job's copy routine (6 % less time per job run alone, 10 % with the start-up clear, in scripted runs). Its output matches the translated code bit for bit on the tested inputs. `KZ2_NATIVE_JOB_VJCOPY=0` uses the translated code instead.
- `KZ2_PROF_STACK=1` (off by default) adds caller chains to the profiler's samples outside the game's program.

### Changed
- The README is shorter: what you need, how to get it and the known problems first; the details moved to linked pages.
- With `aim_assist = auto` (the default), aim assist turns off while you aim with the mouse and comes back when you use a controller's stick.

### Fixed
- After updating over an older version, the game could keep using graphics pipelines saved by the older version, which lost the holographic sight's reticle and glow (#25); a second report of missing effects and models (#27) fits this, not confirmed. The saved pipeline list is now tied to the build that made it and is discarded after an update, with one line in the log; the first start after updating builds them again and can stutter briefly. Shown in scripted runs under Proton with a deliberately different build's cache; not yet confirmed on Windows.
- The optional lock-line profiler (`KZ2_LL_PROF`, off by default) no longer reads the clock on every unlock; under Wine that is a system call, and it made the profiled jobs look blocked.
- The game's log also hides the home folder on Linux and under Proton (`Z:/home/<name>`, `/home/<name>`), as it does for `C:\Users\<name>`.
- A missing downloadable-content licence is logged in one short line.

## [0.1.5] - 2026-10-30 (pre-release)

### Fixed
- The setup window keeps responding while it checks your game files, looks for your RPCS3, copies an RPCS3 save or asks GitHub for a newer version: these checks now run beside the window, with a short line saying what is happening, instead of holding it until they end (on a slow drive Windows could mark the window "Not responding"). The setup log gives each check's time. Refs #22.
- The game should now start when the install folder is on a drive where Windows refuses the folder link the launcher makes to your game files (the game reads them through that link and never writes into them). The launcher then makes the link, and keeps the game's caches, in a folder of its own under `%LOCALAPPDATA%\Project Pyrrhus` (one per install folder, so two installs never share it) on the Windows drive instead, and stays with that folder; uninstalling removes it and the link in it, never your game files. A failed link no longer leaves an empty `vfs\PS3_GAME` folder behind that made every later start refuse with "is a real folder"; such a folder left by an earlier version is removed (a folder with anything in it is never touched). The launcher tries the link before the first-run build, so a problem shows within seconds instead of after the build; when no link is possible anywhere, the message says folder links need a file system that supports them, such as NTFS, and for Windows' "corrupted and unreadable" answer it names both possible causes (a drive that does not support folder links, or a damaged file system). The first-run log and that message name the file system of each drive involved. Reading the game folder directly without a link is not offered, because the game would then write its caches into your game files. Tested with host tests only; not yet confirmed on Windows. Fixes #20 (also reported on Reddit).
- A rare crash in the main menu (about one start in twenty in our scripted runs under Proton): the SPU scheduler threads no longer use a Wine/Proton wait primitive that can corrupt its own wait list under load. No crash in 9 scripted runs since; not yet confirmed on native Windows.
- The runtime's other timed waits (the game's system calls, the SPU runtime and the system libraries) no longer use that Wine/Proton wait primitive either; a stress test that makes the primitive fail within a second passes on the replacement. Not yet confirmed on native Windows.
- SPU interrupts that arrive back to back now resume the interrupted job with its own registers.
- Your own lines in `kz2-install.ini` stay: the launcher and the first run used to rewrite the whole file on every change, dropping comments, lower-casing keys and failing on a `%` in a path, a repeated key or a file saved in the Windows code page. They now change only the value they set; comments, the spelling of keys and keys they do not know stay as you wrote them. Tested with host tests.
- The launcher no longer closes without a word when it cannot read or save `kz2-install.ini` (open in another program, read-only, or a folder in its place): it says so once, writes it to `logs\launcher.log` and goes on with the default settings. Any other unexpected error is also shown, with its details in `launcher.log`. Tested with host tests; not yet confirmed on Windows.
- A disc ISO with the install folder on a FAT32 drive: the first-run build now stops before copying anything and says why (FAT32 cannot hold a file of 4 GiB or more, and the game's main archive is about 6.5 GiB), instead of failing part-way through the copy. Tested with host tests.
- Uninstalling removes the whole folder the game writes its caches into (including the one under `%LOCALAPPDATA%\Project Pyrrhus` when that was used), after removing the link to your game files first; a link that cannot be removed keeps the folder, so nothing is ever deleted through it. The installer compiles with it; the uninstall itself is not yet confirmed on Windows.
- The setup and launcher logs also hide the user name in a Documents, Desktop or Downloads folder that Windows keeps outside your user folder (shown as `<Documents>`, `<Desktop>`, `<Downloads>`), in other accounts' folders (`<user>`), and in CMake's and URL-encoded forms of your user folder.

### Added
- Two more SPU jobs run natively by default: the animation job's decoding (15-22 % less time per job run in scripted runs) and the particle vertex job's start-up clear (3-11 % less). Their output matches the translated code bit for bit on the tested inputs. `KZ2_NATIVE_JOB_EDGEANIM=0` or `KZ2_NATIVE_JOB_VJCLEAR=0` uses the translated code instead.
- Estimated hardware requirements to play and to build (README and `docs/requirements.md`): estimates, provisional until the game runs at full speed; hand play is not measured.
- "Use my RPCS3 install" also finds an unzipped RPCS3 with its version in the folder name (such as `rpcs3-v0.0.34-...-win64`) in Documents, the Desktop and Downloads (also where Windows has moved them), Games or Emulators in your user folder, Program Files, and each local drive's root and its Games, Emulators, Emulator or PS3 folder, and accepts a picked `config` or `dev_hdd0` folder inside it. One level deep only. Adapted from Project Helghast. Tested with host tests.

### Changed
- Correction to 0.1.3's notes: zlib is linked into the game only when the build's compiler setup has it (our own Linux build). The first-run build of the installer and the portable zip has no zlib and uses the deflate decoder already in the runtime (from stb_image) for the same job; both decoders gave the same output in all 60 checks of our host test.
- Correction to 0.1.3's notes: `launcher.log` writes paths in your user folder as `%USERPROFILE%\...` (so `%APPDATA%` paths appear as `%USERPROFILE%\AppData\Roaming\...`); the `%APPDATA%\...` and `%LOCALAPPDATA%\...` forms are used in the game's own log.

## [0.1.4] - 2026-10-29 (pre-release)

### Fixed
- The release build now carries FFmpeg's headers into the installer and the portable zip, which the first run needs since 0.1.3; 0.1.3's own release build stopped there, so 0.1.3 was tagged but not released, and this version holds everything listed under it.

## [0.1.3] - 2026-10-29 (tagged, not released)

### Added
- Three optional gameplay settings, all off or original by default, kept in a new `gameplay.ini` next to `keybinds.ini` (or `KZ2_AIM_ASSIST`, `KZ2_CROUCH_TOGGLE`, `KZ2_COVER_TOGGLE` for one run): `crouch_toggle = 1` makes crouch a toggle (tap to crouch, tap to stand; the game has this option itself but only turns it on online), `cover_toggle = 1` makes take-cover a toggle (tap to take cover, tap again, sprint or jump to leave), and `aim_assist = off` switches the game's aim assist off (`auto`, the default, leaves it on for a pad and the keyboard). Hold to crouch and hold to take cover stay the default. Checked in scripted runs on the first level only.

### Changed
- A new install starts in a borderless window: the installer, the first-run prompt, the launcher and the game itself all default to it when no display setting exists yet; Alt+Enter switches to a window and back. An existing `display.ini` keeps its mode, and exclusive fullscreen stays opt-in.
- The game's whole post-processing chain (depth of field, upsampling, blur, bloom, film grain, Modulate, BloomIntegrate, ILR, Vignette, DepthToFuzzy, Downsample, Zero and the shared blend steps) now runs as native PC code by default, with bit-for-bit the same result as the SPU code on every input recorded in play. In our scripted runs on the first level its SPU time halved (31-42 to 16-19 milliseconds per frame), the median time from a button press to the frame being handed to Windows fell by about 12 ms, and the frame rate was ahead in 4 of 6 pairs (median 30.8 to 32.6 fps; the PC was shared with other work, so single pairs vary). Hand play is not measured. `KZ2_NATIVE_JOB_POST=0` goes back to the SPU code; `KZ2_NATIVE_JOB_<NAME>=0` does it for one job. A few copies of shared steps that never ran in our recordings stay on the SPU code.
- Depth of field now runs as native PC code by default, with bit-for-bit the same result (`KZ2_NATIVE_JOB_DOF=0` goes back to the SPU code). In four of four scripted pairs on the first level the native version was faster (median 18 to 32 fps on that route). Hand play is not measured.
- The game's data decompression (a zlib job that ran on the emulated SPU) now runs directly on the PC by default, with zlib 1.3.2 linked into the game (`KZ2_NATIVE_ZLIB=0` goes back to the SPU job). The decompressed data is byte for byte the same, checked on two levels. In our scripted runs Corinth Sands started about 10 seconds sooner (70 to 60 seconds in three pairs), and frame times in play were unchanged. Hand play is not measured.
- A frame waiting on a graphics job from the game's SPU code is resumed as soon as the job writes its result, instead of after a fixed 4 ms sleep. In two scripted pairs under Proton the wait between the game's frame request and the renderer's drain fell by 4 to 5 ms (median), and the whole time from a button press to the frame being handed to Windows fell by 2 ms in one pair and 12 ms in the other, to about 60 ms; the screen's own delay comes on top and was not measured. Hand play is not measured.
- The release notes on GitHub list each change as its own bullet, with the fixes in a list of their own, instead of one long paragraph.
- "Use my RPCS3 install" also finds a portable RPCS3 (the official Windows download is a zip) in a folder named `RPCS3` in Documents, on the Desktop, in Downloads or at the root of a local drive, such as `C:\RPCS3`. Only those folders are looked at, and only one with `rpcs3.exe`, `vfs.yml` or `games.yml` is offered. Picking the folder by hand works as before (#9).

### Fixed
- Moving or renaming the unpacked portable folder after (or during) the first run no longer breaks it: CMake's build files kept the old folder's paths, so the build stopped with "CMakeCache.txt directory ... is different" or wrote into a folder with the old name. The first run and the launcher now notice the move, follow saved paths that were inside the folder (an extracted ISO), start the compiler's configure in an empty build folder and keep the lifted code, so only the compile runs again, and only when the game is updated or the build was not finished. A finished game keeps starting as it is. Checked with tests that move a temporary install between runs, not yet with a real portable install on Windows.
- The intro movie and the cutscenes were black and silent in every v0.1.2 install: the first run built the game without its movie decoder, because the release did not ship FFmpeg's headers and the build did not ask for them, so the game never loaded the FFmpeg DLLs installed beside it. The release now ships the headers (`ffmpeg/include`, from the same LGPL FFmpeg build as the DLLs), the first run passes them to the build, the build stops if they are missing, and the first run's last check fails if the game was built without movie decoding. Installing this version over v0.1.2 rebuilds the game once. Reported by @kolomeets80 (#16).
- The game stopped at the main menu, right after the intro, when the 1.29 update's data did not reach it: the 1.29 game then reads the disc's menus, which do not match it. The first-run check now fails (it only warned) when the update folder lacks `USRDIR\added_data_ps3.psarc` or the `USRDIR\patch_data_ps3` folder, the setup's update page asks for both, and the launcher checks the update folder before every start and says what is missing instead of starting a game that stops. Reported by @kolomeets80 (#16).
- The game's log no longer shows the Windows user name: paths under `%APPDATA%`, `%LOCALAPPDATA%` and the user's own folder are written as `%APPDATA%\...`, `%LOCALAPPDATA%\...` and `%USERPROFILE%\...` in every line of the log (for example `display.ini` and `keybinds.ini`), and in the launcher's `launcher.log`. Reported by @kolomeets80 (#16).
- The setup and the first run refuse an install or build folder whose path contains `[`, `]` or `;`, with a message, instead of failing later in the build: the bundled CMake cannot work from such a folder. The same failure was reported on Project Helghast (its issue #20, not this repository's).
- On a laptop with two graphics chips (for example an Intel iGPU and an NVIDIA or AMD GPU) the game could draw on the weaker chip. It now picks the high-performance adapter first, falls back to the default adapter and then to the software renderer, and writes every adapter it found and which one it chose to the log. Not yet confirmed on a hybrid laptop. Reported by @feanor-noldorin (#13).
- Switching to exclusive fullscreen no longer leaves the picture frozen if the next present fails: the swap chain is resized after every switch, a failed present is recovered from (the game leaves fullscreen and keeps drawing in a borderless window; only a lost graphics device, or eight failures in a row, stops the picture). Only tried under Proton, not yet on real Windows.
- The first-run log no longer keeps the Windows user name when a path is written in its escaped form, with doubled backslashes (an error message, or a list or JSON of paths). Reported by @feanor-noldorin (#9).
- `bump_version.py` keeps each file's line endings instead of writing Windows line endings when run on Windows. Reported by @feanor-noldorin (#9).
- `tools/ps3recomp-patched.sh` stops before copying anything when git has checked the ps3recomp submodule out with Windows line endings (`core.autocrlf`, on by default in Git for Windows), and names the commands that fix it. Before, the patch series failed part-way through with a "patch does not apply" error. BUILDING.md has a note on cloning on Windows (#9).
- `tools/ps3recomp-patched.sh` finds a working Python 3 itself: `python3`, else `python`, else the Windows launcher `py -3`. On Windows, `python3` is often the Microsoft Store alias, and the script used to stop with exit code 49 after applying every patch. With no working Python, it now stops before copying anything and says what it tried (#9).

## [0.1.2] - 2026-10-28 (pre-release)

### Added
- A decrypted disc image (.iso) can be picked instead of a dump folder ("Browse for ISO file" in the setup, or the path in the console). The first run checks the disc inside it, then copies its game files (about 7 GB) into the install folder once; the ISO itself is only read. An encrypted ISO is refused with "this ISO is encrypted; use a decrypted dump".
- The setup reads the disc's title id and shows what it found under the folder ("Found: BCUS98116 (Killzone 2, US disc)"). Another game is refused by its title id and name. The Killzone Trilogy disc, whose Killzone 2 is the same title id, is named and allowed as untested.
- The game window shows the project's icon in its title bar and taskbar.

### Changed
- Picking the PS3_GAME or PS3_GAME/USRDIR folder of the dump, or the USRDIR folder of the update, works: the setup and the first run use the folder above.
- When the first start asks for the decrypted EBOOT, a folder is accepted too: it looks for EBOOT.elf in it and in its USRDIR folder, and says where it looked when it is not there. The setup's EBOOT page does the same.
- The update must carry the same title id as the disc; the setup and the first-run check say so when it does not.

### Fixed
- The folder hints of the setup and the first-run check offer only Killzone 2 dumps (other games' dumps on a drive are not named) and name up to three `.iso` files in the folder (or one level down on a drive) beside the folder hints. When no more input comes (a closed console), the first-run check stops with its FAIL lines instead of asking again. The same fixes as Project Helghast PR #17.
- Installing into a OneDrive folder is refused, as a precaution taken from a problem reported on Project Helghast: OneDrive synced the build's thousands of files while they were written and locked them. The first-run check also stops when the install or build folder is inside OneDrive (O1), or when a game file is only online in OneDrive (O2, before anything is read, so nothing is downloaded); right-click the game folders and choose "Always keep on this device".
- When the first-run console window is closed with its X, the launcher says so ("its window was closed before it finished; finished steps are kept") instead of showing an error code. It names the first-run log only when the log exists.
- When the setup or the first run stops, the setup's message box, the launcher's dialog and the portable zip's console say why (the same reason the log has). The next start checks your files first and asks again only for the one that was wrong. The setup's EBOOT page refuses the disc's 1.01 EBOOT and names the update's USRDIR folder, where the 1.29 one is; a silent install with /EBOOT= stops with the same text. Adapted from Project Helghast's fix for the same mix-up (its PR #11).
- When a check of your game files fails, the setup's message box, the launcher's dialog and the console say which input failed ("Disc dump", "1.29 update" or "EBOOT"), the path, what is there and what it must hold, and which inputs passed. A disc dump and an update given the wrong way round are named as such, a drive picked instead of a folder gets a pointer to the folders on it that look like the disc or the update, and the disc's PS3_GAME folder given as the update fails its check. Adapted from Project Helghast's fix for the same mix-ups (its PR #14).
- The setup's disc page says what a folder without PS3_GAME holds and where PS3_GAME is when it is one folder down; the update page names the path and the missing files, or says the folder is a disc dump.
- With a decrypted ISO as the disc, the first-run check could not load its ISO reader under the bundled Python, which does not look in the check's own folder; it now does.
- [Getting your files ready](docs/GETTING-FILES.md) lists what each input must contain, says that the update does not hold the disc archive, and warns against picking a drive instead of the dump folder or the .iso file.
- Uninstalling removes the whole install folder: the first-run logs and their earlier copies no longer keep it behind.
- "Verify and rebuild" counts only the files it checked.
- The game window's messages (input and window events) are now handled on every frame tick, the same fix as Project Helghast 0.1.4. In our tests a 3.7-second stretch with no messages handled, during a busy catch-up, is gone.
- The game's disk cache is rebuilt once when the installed build changes, so the first start after an update loads a little slower. This is a precaution taken from Project Helghast 0.1.4, where a cache left by an older build ended a level with error 20000; it has not been seen on Killzone 2.
- Files the game opens to create or append to are now opened the way the console does (the toolkit read three of the open flags with the wrong values). In our tests no visible change yet: the opens seen at start are read-only.
- The game window keeps responding while the game builds its graphics pipelines on the first start of a level, which can take several seconds with an empty shader cache: the window now has its own thread, so Windows no longer marks it as not responding. In our tests the longest stretch without an answer went from 7.9 s to 0.05 s; the first start of a level is still slower than later ones.

## [0.1.1] - 2026-10-28 (pre-release)

### Added
- A disc dump copied to a FAT32 drive, where the game archive is split into parts (data_ps3.psarc.66600, .66601, and so on), is accepted as it is by the setup, the first-run check and the game. A missing part is named.
- The first run checks the disc's game archive against the known copy (check A1) and says when it differs.
- The launcher log starts each run with a version line, so a shared log says which version made it.
- A new page, docs/GETTING-FILES.md, shows what the disc dump, the 1.29 update and the EBOOT must contain and what every first-run check means.

### Changed
- The game folders are given once: when the build is started later or a check fails, the first start checks the folders from the setup instead of asking for them again.
- When an upgrade changes the tables the game's code is translated with, the first start translates and builds the game again instead of reusing the old build.
- The help for using an RPCS3 install points to RPCS3's own documentation.

### Fixed
- Installed files carry the right time on PCs in time zones west of UTC (the Americas), so the first build does not loop on files dated in the future ("build.ninja still dirty after 100 tries"). The first run stops with a plain message if it finds such files.

## [0.1.0] - 2026-10-28 (tagged, not released)

The tag v0.1.0 marks the first build of the Windows installer and portable zip. It was never published as a release:
the fixes listed above came first, and the first published release is the next version.
