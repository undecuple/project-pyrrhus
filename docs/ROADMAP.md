# Roadmap

Where this build stood when it was frozen at 0.1.17, in the order it was planned. ✅ done · 🔧 started, stopped with the freeze · 📋 not started, moved to the Godot version.
Non-original features are opt-in where they change gameplay; display and input improvements may default on.
Where each feature of the PS3 game stands today, and the port-only features: [FEATURES.md](FEATURES.md). What is broken
or unfinished: [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

> **This build is frozen; the port is moving to Godot.** 0.1.17 is the last release of this static-recompilation build. The next version runs in the Godot engine: built on your PC from your own disc dump, with the game's code recompiled ahead of time and nothing emulated while it runs. It is work in progress, with no date yet, and every existing release stays downloadable. Details: [#149](https://github.com/undecuple/project-pyrrhus/issues/149).

[Release criteria](RELEASE-CRITERIA.md) say when a tag is a preview and when the port counts as playable.

## 1. The first level, then the campaign, playable at speed  🔧

| | |
|---|---|
| ✅ | Boots to the front end and its menus (main menu, Mission Select, Exit to desktop); the intro movie plays |
| ✅ | **First level** (Corinth River) loads, runs and is drawn lit and in proportion; the briefing cutscene plays with its subtitles |
| 🔧 | **Performance:** in scripted runs, 23.3 frames/s over one 330 s run of the first level (2026-10-22) and a median of 32.6 frames/s in short turn-and-walk windows with the native post-processing (2026-10-29); the goal is the PS3's steady 30. Shaders compiled on first use pause the first minute of an area; a pipeline list cut those pauses in scripted runs, and the installer ships a starting list |
| 🔧 | **In-level play by hand:** the first level was played with a DualShock 4 (2026-10-22, slow then); scripted runs reached the first fight, cover and checkpoint saves |
| ✅ | **Update 1.29 as the base version:** the build targets it and reads its added archive and patch files; the patches' effect on the game data is not checked yet |
| 🔧 | **Saves:** checkpoint saves are written in the first level. In-session restart was checked in one scripted section. Reload after relaunch and imported saves still need checks |
| 🔧 | **Audio and movies:** menu and in-game sound and music play; the intro movie plays (the other 27 are not tried yet); sound is mixed down to stereo |
| 🔧 | **Motion-control sections** (valves, charges) without motion sensors: the right stick now drives the game's valve and charge code (`motion = auto|on|off`); host-tested, not yet played through in the game |
| 📋 | **The whole campaign, start to finish:** only the first level has been played so far |
| 🔧 | **Installer and portable zip** (Windows): check your own disc dump, the 1.29 update and the decrypted EBOOT, then build the port on your machine with a bundled compiler; nothing of the game is shipped or downloaded. Versioned releases, early and experimental (pre-releases up to v0.1.13, full releases after; current <!-- version -->[v0.1.17](https://github.com/undecuple/project-pyrrhus/releases/tag/v0.1.17)<!-- /version -->) |
| ✅ | **Install without the link** to your game files: done for 0.1.8 (the game folder is read in place; an update keeps the caches where they are) |

## 2. PC display and settings  🔧

- 🔧 Windowed, borderless and exclusive fullscreen, chosen in the installer or the launcher, and Alt+Enter (tried under Proton only)
- ✅ Motion blur off by default while the port runs below 30 frames/s, with a switch to turn it back on
- ✅ Field of view (45-75), FSR 1 upscaling and its sharpness as rows on the game's own Display page (checked in scripted play under Proton)
- ✅ Since v0.1.8, FSR 1 upscales the scene before drawing the HUD at output resolution
- 📋 Motion blur strength and bloom as settings on the same page
- 📋 Widescreen and ultrawide: the view follows the window's shape, the HUD, menus and movies stay 16:9 and centred
- 📋 60 frames/s as an option (some of the game's timing breaks above 30)
- 📋 Surround sound (5.1 and 7.1 output)

## 3. Controls  🔧

- 🔧 Gamepads through SDL3: a DualShock 4 was played by hand, with its motion sensor; Xbox and DualSense pads are in the code, not yet tried by hand
- 🔧 Button prompts for PlayStation 3, PlayStation 4/5, Xbox or keyboard, and an Original or Modern pad layout
- 🔧 A Keyboard page in the main menu that saves key choices (checked in scripted runs only)
- 🔧 **Keyboard and mouse** play: mouse look was checked in scripted runs. Mouse look works on mounted guns from v0.1.15 and on the EXO from v0.1.17 (checked in scripted runs only). Other vehicles may still need a pad

## 4. Multiplayer  📋

- ✅ Skirmish against bots, offline (one map checked in a scripted run; other maps and modes not checked yet)
- 📋 Online Warzone through a self-hosted server is planned. The Online settings window saves a server choice for future use and defaults to Off
- 📋 A two-player campaign (Killzone 2 on PS3 has none): feasibility first

## 5. Later  📋

- 📋 Trophies, shown by the port only
- 📋 **More renderers:** superseded by the Godot version ([#149](https://github.com/undecuple/project-pyrrhus/issues/149)), which draws through the Godot engine
- 📋 **Going native:** superseded by the Godot version ([#149](https://github.com/undecuple/project-pyrrhus/issues/149)) ([what is native in this build](HOW-IT-WORKS.md#what-kind-of-port-is-this))

## Not planned

- Distributing the game or any part of it: you always bring your own copy

Where each feature stands: [FEATURES.md](FEATURES.md).

## In short

A playable first level first (frame rate, shader pauses on a first play, hand play), then the rest of the campaign, sound and the
local-build installer; later PC display
options, keyboard and mouse, and a stand-in for the campaign's motion-control sections. Gameplay changes stay optional.
See the [release criteria](RELEASE-CRITERIA.md).
