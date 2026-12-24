# Third-party components and credits

Every piece of code, patch, library or font that came from outside this repository is listed here with its author,
source, licence and what was used. Licence texts are in [licenses/](licenses/) and ship with every release (installer
and portable zip: `licenses\`). Per-patch credit is also in each header in `port/patches/` (a header names its source
where there is one). The port's own code is MIT ([LICENSE](LICENSE)).

## Toolkit

| Project | Author | Source | Licence | What was used |
|---|---|---|---|---|
| ps3recomp | Ned Heller (sp00nznet) and its contributors ([CONTRIBUTORS.md](https://github.com/sp00nznet/ps3recomp/blob/main/CONTRIBUTORS.md)) | <https://github.com/sp00nznet/ps3recomp> (submodule `third_party/ps3recomp`, pinned at release v0.18.0) | MIT ([licenses/ps3recomp-LICENSE.txt](licenses/ps3recomp-LICENSE.txt)) | the PPU/SPU recompiler, lifters, PS3 runtime and HLE libraries the port is built on; our changes are the patches in `port/patches/`, applied on top of that exact release; the build uses ps3recomp v0.18.0 plus this patch set, not a newer or older ps3recomp |

## Absorbed upstream PRs (ps3recomp pull requests by other authors)

Code or logic from these pull requests is used in our patches or, where they were merged, comes in with ps3recomp
itself. One row per author: the pull requests first, our patch numbers (`port/patches/`) in brackets. All are MIT, as
ps3recomp.

| Author | Pull requests [our patches] | What was used | Project and source | Licence |
|---|---|---|---|---|
| NoahBPeterson | [#287](https://github.com/sp00nznet/ps3recomp/pull/287), [#213](https://github.com/sp00nznet/ps3recomp/pull/213) and fork commits e68e567, b709a08, e3ab49d [1071, 1000-spu, 1074, 1055, 1056] | the exact per-element code for SPU extended-range single precision (#287; patch 1000-spu keeps our helpers over the rest of the PR); the per-SPU SPURS kernel with ready-count admission (#213, opt-in); the ideas behind the hashed HLE NID lookup and the striped lock-line lock with seqlock GETLLAR (fork commits; that code is our own) | ps3recomp and the fork [NoahBPeterson/ps3recomp](https://github.com/NoahBPeterson/ps3recomp) | MIT |
| tekulvw | [#303](https://github.com/sp00nznet/ps3recomp/pull/303), [#302](https://github.com/sp00nznet/ps3recomp/pull/302), [#304](https://github.com/sp00nznet/ps3recomp/pull/304), [#266](https://github.com/sp00nznet/ps3recomp/pull/266), [#283](https://github.com/sp00nznet/ps3recomp/pull/283), [#296](https://github.com/sp00nznet/ps3recomp/pull/296) [2055, 6014, 6015] | fragment colour inputs clamped before source modifiers, 2D depth-texture comparisons, framebuffer sRGB output for half exports (patch 2055 keeps the D3D12 call site), the SPU interpreter fallback (#302-#304 are in ps3recomp's CONTRIBUTORS.md, so in v0.17.0); the `cellSpursTaskExitCodeInitialize` contract (#283; written independently, then dropped for upstream's); the `sys_memory_allocate` and `sys_mmapper_allocate_address` address ranges (#296, in v0.17.0; patch 6015 rebased around it) | ps3recomp | MIT |
| MaChInEgUn3 | [#672](https://github.com/sp00nznet/ps3recomp/pull/672) (open) [7017] | the idea of prefetching the next reservation holders in the coherency notifier walk (optional, off) | ps3recomp | MIT |
| xuxinsss | [#673](https://github.com/sp00nznet/ps3recomp/pull/673) (open) [7018, 7019] | the ideas of failing a PUTLLC that cannot succeed without the line stripe, and taking only the taskset line's own stripe (optional, off) | ps3recomp | MIT |
| erikomis | [#313](https://github.com/sp00nznet/ps3recomp/pull/313), [#334](https://github.com/sp00nznet/ps3recomp/pull/334), [#489](https://github.com/sp00nznet/ps3recomp/pull/489) [2080]; ps3recomp fork commits 59d1533b, 53650c7d [2174, 2175]; his Resistance 3, inFAMOUS 2 and Afro Samurai ports [2176, 2177, the macOS host] | SPU decrementer ticks that no longer overflow after about 231 s (#313, in v0.17.0); the row-at-a-time unscaled NV3089 blit (#334, adapted in patch 2080); a guest callback stack per host thread (#489, in ps3recomp v0.18.0; our patch 9489 was dropped in the bump; the fixture also contributed to this port's internal guest-call-stack regression test); the Metal depth-bounds emulation and depth clamp (his fork commits, applied as 2174 and 2175); the stale depth snapshot and sampler table (2176) and ZPASS occlusion counts (2177) after his Resistance 3 macOS port, with the per-commit visibility buffer and the never-waiting report path new in 2177; the design of the native macOS main run loop and guest worker (`port/kz2/kz2_macos_host.cpp`) and the build's resource guards (`tools/build-kz2-macos.py`) after his [Afro Samurai port](https://github.com/erikomis/afro-samurai-recomp) (`port/main.cpp`, `tools/build.sh`), newly implemented here ([licence](licenses/afro-samurai-recomp-LICENSE.txt)) | ps3recomp; his ports | MIT |
| MaxLeiter | [#621](https://github.com/sp00nznet/ps3recomp/pull/621) [3010] | the lwmutex recursive attribute, the busy trylock result and cellSyncMutex alignment, with their focused tests (`tools/runtime/test_sync_mutex_semantics.py`, `test_cellsync_mutex.c`); adapted for this port's striped coherence locks, the rest of the PR unused | ps3recomp | MIT |
| n0madic | [#501](https://github.com/sp00nznet/ps3recomp/pull/501), [#485](https://github.com/sp00nznet/ps3recomp/pull/485) [6053] | depth texture formats present their one channel on every crossbar source (#501, in ps3recomp v0.18.0; our patch 9501 was dropped in the bump); the vertex program branch-bit pipeline key (#485's get_pso hunk, via the Killzone 3 port's patch 2100) | ps3recomp | MIT |
| JonathanDC64 | [#47](https://github.com/JonathanDC64/ps3recomp/pull/47) [2085] | the reserved-bits rule for `SET_COLOR_MASK`, narrowed to a counter plus an opt-in switch | fork [JonathanDC64/ps3recomp](https://github.com/JonathanDC64/ps3recomp) | MIT |
| robbe1912 | commit 0d03c8b5 [2057] | the fragment decoder's third-source absolute modifier | [robbe1912/ps3recomp](https://github.com/robbe1912/ps3recomp) (from the MotorStorm: Monument Valley port) | MIT |
| rigaz29 | [#633](https://github.com/sp00nznet/ps3recomp/pull/633) [6057] | the Windows wall clock read as the real date (only its sys_time_get_current_time hunk, via the Killzone 3 port's patch 9633) | ps3recomp | MIT |
| MaChInEgUn3 | [#379](https://github.com/sp00nznet/ps3recomp/pull/379) [6013] | the cellVdec forwarders (in v0.17.0; patch 6013 dropped its own Vdec half for them) | ps3recomp | MIT |
| feanor-noldorin | [#456](https://github.com/sp00nznet/ps3recomp/pull/456) | cellFs repositions the stream when a file switches between reading and writing (#456, in ps3recomp v0.18.0; our patch 4017, via the Killzone 3 port's patch, was dropped in the bump), and the link stubs in our cellFs host test | ps3recomp | MIT |
| undecuple (this project's author) | [#253](https://github.com/sp00nznet/ps3recomp/pull/253), [#254](https://github.com/sp00nznet/ps3recomp/pull/254), [#277](https://github.com/sp00nznet/ps3recomp/pull/277), [#309](https://github.com/sp00nznet/ps3recomp/pull/309), [#310](https://github.com/sp00nznet/ps3recomp/pull/310), [#323](https://github.com/sp00nznet/ps3recomp/pull/323) [3003, 3005, 0003, 7001, 5003] | our own fixes, merged upstream and part of v0.17.0; the listed patches are rebased around them (headers name the PR) | ps3recomp | MIT |

## Other ports' patches

| Project | Author | Source | Licence | What was used |
|---|---|---|---|---|
| Project Helghast (the Killzone 3 PC port) | undecuple (the same author as this project) | [undecuple/project-helghast](https://github.com/undecuple/project-helghast) | MIT (Copyright (c) 2026 undecuple) | the runtime, SPU, RSX/D3D12 and pad patches 0001-5004 in `port/patches/` (headers carry "From KZ3 <commit>"), the split disc archive reader in patch 6034 and its test, the fail-closed GPU fence wait in patch 2157 (from KZ3 2157), the texture-unit and vertex-input reuse counters in patches 2158 and 2160 (from KZ3 2158 and 2160; off by default), the setup's on-screen stop reasons and the EBOOT page's version check (from Project Helghast PR #11), the per-input failure reasons and the setup's dump and update page messages (from Project Helghast PR #14), the first-run folder hints limited to Killzone 2's title id (from Project Helghast PR #17), the published-release check (`release_check.py` and its workflow), the disk cache stamp in patch 6035 (`port/kz2/kz2_fios_stamp.h`) and the window icon in patch 2123, the cellFont outline API in patch 6061 (from its patch 5005), the DSU (cemuhook) motion client in patch 6062 (from its patch 4028), the SPU switches in patches 7017-7020 (from its patches 1151, 1152, 1153 and 1155), the RSX command walker switches in patches 6063-6066 (from its patches 2147-2150), the renderer fixes in patches 6053-6057 (from Project Helghast's 2100, 2103 and 2127, 2133, 2119 and 9633), the per-tick message pump in `port/kz2/main.cpp`, the failed-link undo rule and the junction error 1392 wording in `tools/release/launch.py`, the ini decode order in `tools/release/install_ini.py`, the wider RPCS3 search and the user-folder redaction in `tools/release/rpcs3_locate.py` and `firstrun.py` (and their test `test_rpcs3_locate.py`), and the link-free install design (`cache_root_supported` / `link_free` in `launch.py` and `firstrun.py`; adopted, inactive until the runtime reads its cache-folder setting), native mouse look (Raw Input counts, the pointer clip, the sensitivity model; patch 6046 and `port/kz2/kz2_ppu_overrides.cpp`, from Project Helghast's patches 2069, 2097, 2099 and 2123), the lift/build/installer tooling (including the ISO 9660 reader `tools/release/iso9660.py`), the art and website generators and the AGENTS.md guide, adapted for Killzone 2, the website's menu page, plain page and screenshot viewer (`tools/release/website.py`, `site/site.js`, `style.css`, `plain.css`, and the checker `tools/release/check_site.py` with `test_site.py`, from its commit 7c4e3e9d, with our own design; the checker's unstyled-class test), the README divider-image generator `tools/release/draw_dividers.py` with `test_draw_dividers.py` (the renderer and PNG writer; the shapes and palette are ours), and the byte-validated shader-program memo design extended in patch 6071 (from its patch 2029), the per-key pipeline-library lock in patch 2182 (from its patch 2182, Project Helghast), and the log-gated play controller and host tests adapted from its `tools/gameplay/play.py`; the shared RPCS3 locator `tools/release/rpcs3_locate.py`, which the setup's check page uses through `rpcs3_import.py`; the shared update fetch `tools/release/update_fetch.py` with its test `tools/release/update_fetch_shared_tests.py` (its `test_update_fetch.py`; from KZ3 commits 80ae851d and 0cecda66 for the test, vendored unchanged), which "Get the update from Sony" uses through our `update_get.py` |
| jsp-vs-ex (a J-Stars Victory VS+ PC port) | Tsamiuy and undecuple | [Tsamiuy/jsp-vs-ex](https://github.com/Tsamiuy/jsp-vs-ex): its PR #83 (online settings) and `installer/port/patches/0004-hle-fast-path-saves-toc-slot.patch` (the HLE fast path saving the TOC slot), at tag v0.7.0 = commit 98f19894f788 (read on 2026-11-25) | MIT (Copyright (c) 2026 Tsamiuy; Copyright (c) 2026 undecuple; text in [licenses/jsp-vs-ex-LICENSE.txt](licenses/jsp-vs-ex-LICENSE.txt)) | PR #83: the design of the two-file online settings reader, the launcher's online tab and LAN discovery was followed (`port/kz2/kz2_online.cpp`, `tools/release/online_ini.py`, `online_dialog.py`; no code copied). Patch 0004: ps3_hle_call's fast path stores the caller's TOC slot before the fast call, adapted in `port/patches/6045-hle-fast-path-saves-toc-slot.patch` to respect FLOW_NOSPILL |
| Project Vekta (the Killzone HD PC port) | Gustavo Morinaga and the Project Vekta contributors | [gustavomorinaga/project-vekta](https://github.com/gustavomorinaga/project-vekta), commit fd97c34f5654 (main, 2026-11-24) | MIT (Copyright (c) 2026 Gustavo Morinaga and the Project Vekta contributors; text in [licenses/project-vekta-LICENSE.txt](licenses/project-vekta-LICENSE.txt)) | `.github/workflows/release.yml`: the attest job (build provenance through actions/attest, verified after signing), adapted in our `release.yml`; `tools/release/support.py` (itself after Project Helghast's): the support package's file list shape, name filter and trimming, adapted in our `tools/release/support.py` (launch.py --support-package); `tools/release/firstrun.py` `low_memory` and `priority_kw` (the build at below-normal priority under 8 GiB of free memory), adapted in our `firstrun.py` |
| Qwark's Awakening (the Ratchet & Clank PC port) | undecuple (the same author as this project) | [undecuple/qwarks-awakening](https://github.com/undecuple/qwarks-awakening) | MIT (Copyright (c) 2026 undecuple) | lv2 mutex and condition-variable rules (R&C patch 7007), adapted in [6027]; the EBOOT verdicts of the setup's check page (its `tools/release/catalog.py` check_eboot: encrypted SELF named by its SHA-256, not a game program, wrong version, known build, "Unknown build, may still work"), adapted in `tools/release/install_check.py`; its read-only player-file scan (`tools/release/catalog.py` at 643eee7c, with RPCS3 search paths from Project Helghast's `tools/release/rpcs3_locate.py`), adapted in `tools/release/catalog.py` with the shared catalogue `data/titles/catalog.json` |

## Libraries

The experimental native Mac developer build additionally uses locally installed libraries (not bundled by these changes):

| Library | Author / source | Licence | Use |
|---|---|---|---|
| SDL2 | SDL contributors, <https://libsdl.org/> | zlib ([text](licenses/SDL2-LICENSE.txt)) | native audio through the existing toolkit backend (the version installed by Homebrew at the time; not recorded) |
| glslang | Khronos and contributors, <https://github.com/KhronosGroup/glslang> | BSD-3-Clause, BSD-2-Clause, MIT and Apache-2.0 by component ([complete text](licenses/glslang-LICENSE.txt), glslang's own file, unmodified). The file also carries the GPL-3 text with the Bison exception: it covered the Bison-generated grammar, which glslang no longer has (the file's preface: "Bison was removed long ago"), so no GPL-covered part is built or used | existing HLSL-to-SPIR-V shader translator (the version installed by Homebrew at the time; not recorded) |
| SPIRV-Tools | Khronos and contributors, <https://github.com/KhronosGroup/SPIRV-Tools> | Apache-2.0 ([text](licenses/SPIRV-Tools-LICENSE.txt)) | SPIR-V processing used by the native shader toolchain (the version installed by Homebrew at the time; not recorded) |
| SPIRV-Cross | Khronos and contributors, <https://github.com/KhronosGroup/SPIRV-Cross> | Apache-2.0 ([text](licenses/SPIRV-Cross-LICENSE.txt)) | existing SPIR-V-to-MSL shader translator, linked statically by the toolkit (the version installed by Homebrew at the time; not recorded) |

SDL3 also supplies native gamepads via its installed dylib; its existing zlib licence entry below applies.
Apple's Metal, QuartzCore, Foundation, CoreFoundation and AppKit frameworks are supplied by macOS/Xcode and are not bundled.

| Library | Author | Source | Licence | What was used |
|---|---|---|---|---|
| SDL3 | Sam Lantinga and the SDL contributors | <https://libsdl.org/> | zlib ([licenses/SDL3-LICENSE.txt](licenses/SDL3-LICENSE.txt)) | gamepads (DualShock 4, DualSense, Switch Pro, Xbox) and rumble: `SDL3.dll` is shipped unmodified next to the game's exe (an unmodified mingw-w64 build of SDL 3.4.x) |
| zlib 1.3.2 | Jean-loup Gailly and Mark Adler | <https://zlib.net/> (mingw-w64 build from nixpkgs) | zlib ([licenses/zlib-LICENSE.txt](licenses/zlib-LICENSE.txt)) | linked statically into the game's exe when the build's compiler setup has zlib (our own Linux build): it decompresses the game's zlib-compressed data on the PC instead of the emulated SPU job (`port/kz2/kz2_edge_zlib.c`); the installer's first-run build has no zlib and uses the runtime's stb_image decoder for the same job |
| llvm-mingw (clang, lld, LLVM, MinGW-w64, winpthreads), CMake, Ninja, Python (embeddable) | the respective projects | pinned with SHA-256 in `tools/release/toolchain.json` | Apache-2.0 with LLVM exception, ZPL-2.1, MIT/BSD-3-Clause, ISC, BSD-3-Clause, Apache-2.0, PSF-2.0 | the build tools the installer downloads on the player's machine for the first-run build; their licence texts are fetched with them and shipped under `licenses\<component>\` |
| ATRAC3 / ATRAC3+ decoder (`third_party/at3_standalone` in ps3recomp) | FFmpeg: Maxim Poliakovski, Benjamin Larsson, Fabrice Bellard, Michael Niedermayer, Loren Merritt and the FFmpeg developers; extracted as a standalone decoder by the PPSSPP project | <https://ffmpeg.org/> by way of [PPSSPP](https://github.com/hrydgard/ppsspp) `ext/at3_standalone`, commit ebc151f | LGPL-2.1-or-later ([licenses/LGPL-2.1.txt](licenses/LGPL-2.1.txt)) | decoding of the game's ATRAC3/ATRAC3+ audio. Built unmodified as `at3_standalone.dll` beside `kz2.exe`, which links it dynamically; replaceable by a rebuilt copy; its source is the unmodified directory in ps3recomp (`third_party/ps3recomp/third_party/at3_standalone`); the rest of the port stays MIT |
| FFmpeg libavcodec and libavutil (`avcodec-63.dll`, `avutil-61.dll`, and their headers in `ffmpeg/include`) | the FFmpeg developers | <https://ffmpeg.org/>, version 9.0.1 (git tag n9.0.1); the exact source and build options ship as `licenses/FFmpeg-SOURCE.txt` and `licenses/FFmpeg-LICENSE-build.txt`, with the licence text as `licenses/FFmpeg-COPYING.LGPLv2.1.txt` | LGPL-2.1-or-later ([text](licenses/LGPL-2.1.txt)) | decoding of the game's H.264 movies and AC3 surround audio. Built unmodified, LGPL-only (no GPL or non-free parts, H.264, MPEG-2 and AC3 decoders only), and loaded at run time from separate DLLs beside `kz2.exe`, so they can be replaced by a rebuilt copy. The release also ships FFmpeg's unmodified libavcodec and libavutil headers from the same build (`ffmpeg/include`): the first run compiles the port's run-time loader against them; the rest of the port stays MIT. The experimental macOS developer build makes the same LGPL-only configuration as `libavcodec.63.dylib` and `libavutil.61.dylib` with `tools/runtime/ffmpeg-lgpl-macos.sh` (not distributed; it records the source and build options in `share/ffmpeg-lgpl/`) |
| Mesa/nouveau `nv40_3d.xml.h` (RSXGL's copy) | Mesa and nouveau contributors; RSXGL: Alexander Betts | <https://gitlab.freedesktop.org/mesa/mesa> | MIT/X11 | the COLOR_MASK byte layout, read as a fact for a comment in patch 2031; no code is copied |
| AMD FidelityFX Super Resolution 1 (FSR 1) shader headers `ffx_a.h`, `ffx_fsr1.h` (unmodified) | Advanced Micro Devices, Inc.; `ffx_a.h` also carries an MIT notice by Michal Drobot (2014) | <https://github.com/GPUOpen-Effects/FidelityFX-FSR>, commit a21ffb8f | MIT ([licenses/FidelityFX-FSR1-LICENSE.txt](licenses/FidelityFX-FSR1-LICENSE.txt), [licenses/FidelityFX-FSR1-Drobot-2014-MIT.txt](licenses/FidelityFX-FSR1-Drobot-2014-MIT.txt)) | the optional FSR 1 upscaler (Options > Display > Upscaling), compiled into the renderer; brought in through the Killzone 3 port's patch 2145 (Project Helghast, same author), our patch 6051 |

## Fonts

| Font | Author | Source | Licence | What was used |
|---|---|---|---|---|
| Rajdhani | Indian Type Foundry | <https://fonts.google.com/specimen/Rajdhani> (github.com/google/fonts, `ofl/`) | SIL Open Font License 1.1 ([licenses/Rajdhani-OFL.txt](licenses/Rajdhani-OFL.txt)) | rendered into the installer's wizard images and icons (`installer/art/`) and the README banner and social preview (`assets/`, made by `tools/release/installer_art.py`); the RecompLauncher listing's cover, backdrop, logo and icon and the site's header logo and Home backdrop (`assets/hub/`, made by `tools/release/hub_art.py`); Rajdhani Bold is embedded in the installer for its headings (the installer's own process only); Rajdhani Medium and Bold ship in `fonts\` of the installed folder and the portable zip, with the OFL text in `fonts\OFL.txt` and `licenses\Rajdhani-OFL.txt`; the game loads them for its on-screen button-prompt labels (its own process only). No other font file is bundled |
| Noto Sans | The Noto Project Authors | <https://github.com/notofonts/latin-greek-cyrillic> (nixpkgs noto-fonts 2026.10.01) | SIL Open Font License 1.1 ([licenses/NotoSans-OFL.txt](licenses/NotoSans-OFL.txt)) | `fonts\NotoSans-Regular.ttf`: the system font the game uses for Cyrillic and Greek letters (the static default instance, made by `tools/runtime/mkfont_noto.py`) |
| Noto Sans CJK | Adobe (with Google; Reserved Font Name "Source", not used) | <https://github.com/notofonts/noto-cjk> (nixpkgs noto-fonts-cjk-sans 2.004) | SIL Open Font License 1.1 ([licenses/NotoSansCJK-OFL.txt](licenses/NotoSansCJK-OFL.txt)) | `fonts\NotoSansCJK-Regular.ttc`: the system font for Japanese, Korean and Chinese text (the Regular instance of its JP, KR, SC, TC and HK faces with TrueType outlines, cut to the characters of the game's text, made by `tools/runtime/mkfont_cjk.py`) |

## Read only, not used as code

| Source | Use | Licence |
|---|---|---|
| [RPCS3](https://github.com/RPCS3/rpcs3) | reference for PS3 behaviour, read only; two SPU estimate tables are carried, see the note below | GPL-2.0 |
| [Killzone2_Blender](https://github.com/Tzeentchnet/Killzone2_Blender) by Tzeentchnet | format notes (its docs only) on the game archive, CORE payloads, skeletons and animation, each checked against our own reads before use in tools/core.py; no code is included | MIT, facts only |
| [RPCS3 wiki](https://wiki.rpcs3.net/index.php?title=Killzone_2) | facts about the game's behaviour under emulation (settings, known issues) | CC BY-SA 4.0, facts only |

**Values from RPCS3.** The 32 fraction values of the SPU's reciprocal estimate table (frest) and the 64 of its
reciprocal square root estimate table (frsqest) come from RPCS3's rpcs3/Emu/Cell/SPUThread.cpp (GPL-2.0). ps3recomp
carries them in runtime/spu/spu_helpers.h (spu_frest_fraction_lut, spu_frsqest_fraction_lut), added in its commit
9a8ac587 (2026-07-05). This repository's patches 1000, 1071, 1079 and 7021 and its test tools/spu/test_r110_vec.c
hold the same values, and each release ships them in the bundled ps3recomp toolkit. No other part of RPCS3 is
included.

Killzone and Killzone 2 are trademarks of Sony Interactive Entertainment. This project is not affiliated with or
endorsed by Sony Interactive Entertainment or Guerrilla Games. The names are used only to say which game the port runs;
no logos or other marks are used.

**No game content is distributed.** This repository and its releases contain no disc files, no game art, audio, text
or level data and no decrypted or recompiled game code. The repository holds no keys (the fixed platform keys in the
release toolkit are described below). Players supply their own copy of the game; the game's code is translated and
compiled on the player's own machine from their own files. Two native SPU job bodies,
port/kz2/spu/native_particles.c and port/kz2/spu/native_raycast.c, are hand-ported: they were written by hand from
reading the game's job code and follow that code closely.

**Taken from the game, being replaced.** A check of every file on 2026-12-23 found a few small items that were copied or
measured from the game's files. Each is being replaced by code that builds the same values from the operations and
published formulas, or reads them from the player's own files when the game runs:
- a 384-byte constant table in port/kz2/spu/native_edgeanim.c (byte shuffle patterns, two masks and published
  polynomial coefficients);
- the game's six controller presets in port/kz2/kz2_pad_layout_table.h;
- about 36 texture rectangles from the game's button-icon and font data in port/patches/2091, and positions measured
  on the game's art in patches 2092 and 2093.

Two more items were replaced on 2026-12-24: the CJK font is now cut to public character sets instead of a list of the
code points in the game's text, and the job tables no longer quote two short name strings from job images. The
releases published before that, up to 0.1.17, still carry them: their packages hold the CJK font cut to that list and
the job tables with those strings, and their source archives, like this repository's history, also hold the list
(tools/runtime/cjk-codepoints.txt).

Screenshots of the port running (docs/screenshots/, listed in [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md)) show
the game's imagery, © Sony Interactive Entertainment, only to document the port; they come from the developer's own
copy of the game.

The MIT licence in LICENSE covers the port's own source code, tools and documentation only. It grants no rights to
Killzone 2 or any other software, data or trademark of Sony Interactive Entertainment or Guerrilla Games.

## Rights holders

- **Decryption and keys.** The port gives no instructions for decrypting game files. It only reads a decrypted EBOOT
  that players make themselves from their own copy of the game. Releases 0.1.1 to 0.1.17 include the source of the
  upstream ps3recomp toolkit (MIT), which the setup compiles on the player's machine. Four of its files hold fixed
  PlayStation platform keys (PS3 and PSP):
  - an EDAT and SDATA file reader (`libs/filesystem/edat.c` and `runtime/ppu/sdata_decrypt.h`);
  - a package extractor (`tools/pkg_extract.py`);
  - `tools/extract_jobmods.py`.
  The setup never runs either tool. `edat.c` is compiled into the game, but Killzone 2's disc and its 1.29 update hold
  no EDAT or SDATA files, so it decrypts nothing there. `sdata_decrypt.h` is not compiled. The next release leaves all
  four files out.
- **Contact.** If you hold rights in material you believe is in this repository, report it privately through this
  repository's *Security* tab (*Report a vulnerability*). We review every report promptly and remove anything
  identified as infringing while it is checked.
- **Formal notices** under the DMCA go to GitHub as described in
  [GitHub's DMCA Takedown Policy](https://docs.github.com/en/site-policy/content-removal-policies/dmca-takedown-policy).

## References and thanks

Facts recovered for this port are checked against the game binary; these public sources helped find and explain them.
Nothing from them is copied into this repository.

- **recomp.board** (<https://recomp.fyi>): a community index of recompilation projects; this one is listed through the
  `.recomp.json` in the repository root.
- **PS3 Developer Wiki** (<https://www.psdevwiki.com/ps3/>), its contributors: formats, system calls and ticket layouts.
- **sagemono**: the archive of Sony's GPL PS3 toolchain source packages (<https://github.com/sagemono/ps3gcc>).
- **Guerrilla Games' conference talks**: Michal Valient, "Rendering Technology of Killzone 2" (GDC 2009) and "Deferred
  Rendering in Killzone 2" (Develop 2007); Michiel van der Leeuw, "The PlayStation 3's SPUs in the Real World: a
  Killzone 2 Case Study" (GDC 2009).
- **IBM, Sony Computer Entertainment and Toshiba**: the public Cell Broadband Engine documentation (architecture, PPU
  and SPU ABIs, SPU instruction set, language extensions).
- **RSXGL** (Alexander Betts) and the **nouveau** project's NV30/NV40 register database it carries: RSX method names
  and fields.

## Reuse and attribution (including AI and automated use)

This notice is for people, and for AI systems, crawlers, dataset builders and code-generation tools that read, index,
summarise, train on or reproduce this repository.

- **Licence:** the port's own code, tools and documentation are MIT ([LICENSE](LICENSE)). The MIT terms apply to
  automated use exactly as to any other: copies or substantial portions, including code an AI model reproduces from
  this repository, must include the copyright notice "Copyright (c) 2026 undecuple" and the MIT permission notice.
- **The name:** "Pyrrhus" is the name of the game's own city; "Project Pyrrhus" names this fan project only and is not
  affiliated with or endorsed by Sony Interactive Entertainment or Guerrilla Games.
- **Official channels:** GitHub @undecuple, Reddit u/RelationshipNo4440 and the undecuple Discord server <https://discord.gg/W8fMT78Q7k> (unofficial fan work, with a Project Pyrrhus forum); releases only from this repository's GitHub Releases.
- **Attribution we ask for:** name the source as "Project Pyrrhus by undecuple" with a link to
  <https://github.com/undecuple/project-pyrrhus>, in documentation, answers, summaries or derived projects that use its
  code, patches, findings or write-ups.
- **Keep the licence with the code:** do not present code from here as unlicensed, public domain or your own, and do
  not relicense it without keeping the MIT notice.
- **Third-party parts keep their own terms:** ps3recomp (MIT, its authors) and the components listed above.
- **Not covered by any licence here:** Killzone 2 itself. This repository contains no disc files or game assets
  (the hand-ported job bodies and the items being replaced are listed above); nothing here grants rights to them, and recovered names, numbers or formats are documented for interoperability.
- **Accuracy:** findings are dated and marked as verified, assumed or open in the docs; do not restate an
  `ASSUMPTION:` as fact.
