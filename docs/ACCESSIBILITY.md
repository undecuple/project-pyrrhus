# Accessibility

What the port offers today to adjust how the game is played, seen and read. Facts only: where something is missing,
this page says so. Last checked 2026-11-02; see also [KNOWN_ISSUES.md](KNOWN_ISSUES.md). The installer and portable zip are
early, experimental releases; the installer and Start menu entries below belong to the installer.

## Controls

- **Pad layouts.** Two layouts: Original (the game's own buttons, the default) and Modern, which changes the pad
  buttons only. Pick one in the installer, in the portable zip's first run, or later with the Start menu entry
  "Controls".
- **Pads.** PlayStation and Xbox pads through SDL3, with XInput as the fallback without it. A DualShock 4 was played by
  hand; Xbox and DualSense pads have not been tried by hand yet.
- **Keyboard.** The main menu has a Keyboard page that saves key choices to `keybinds.ini` (checked in scripted runs
  so far, not yet by hand). Mouse look is in, with its own sensitivity, zoomed sensitivity and inverted Y
  (`gameplay.ini`, `[mouse]`); not yet tried by hand. In development builds after v0.1.14, the mouse wheel can be bound like a key: `WheelUp` and
  `WheelDown` in `keybinds.ini` (for example `triangle = Q, WheelDown` for next weapon), or scroll on the Keyboard
  page while it waits for a key; each notch is one press. Not yet tried in the game.
- **Stereo sound.** v0.1.15 added a stereo mix: the game is told the output is stereo and makes its own stereo mix
  instead of a 5.1 mix folded down to two channels, which keeps the rear reverb out of the dialogue. In development
  builds after v0.1.15 it is on by default; `stereo = 0` under `[audio]` in `gameplay.ini` (or `KZ2_AUDIO_STEREO=0`)
  brings back the folded 5.1 mix. Not yet tried in the game by us.
- **Crouch, cover and aim assist.** The port can make crouch and take cover toggles (tap to start, tap again to stop)
  instead of hold, and can switch the aim assist off. All three are off or original by default; set them in
  `gameplay.ini` next to `keybinds.ini` (`crouch_toggle = 1`, `cover_toggle = 1`, `aim_assist = off`; see BUILDING.md for
  the `KZ2_*` variables). The file is created with its defaults and a comment on every key at the first start and is never overwritten. There is no in-game page for them yet.
- **Motion controls are optional.** `motion = off` in `gameplay.ini` replaces every tilt (valves, charges) with the right stick; hold L1 and R1 as the game asks. `auto` (the default) uses the controller's tilt only when it has a working accelerometer. A pad that reaches the game without its motion sensor (for example over XInput) can still tilt through a DSU (cemuhook) server on the same computer: `dsu_port = on` in `gameplay.ini` (off by default).
- **Not yet:** remapping single pad buttons, and the game's own controls menu (sensitivity, invert Y).

## Button prompts

The button pictures the game shows can follow the pad in use (Auto) or be fixed to one set: PS3, PS4/PS5, Xbox or
Keyboard. Pick it in the installer, in the portable zip's first run, with the Start menu entry "Button prompts", or
in `keybinds.ini` under `[prompts]`. An earlier font issue made the PS4/PS5 START and SELECT labels show as boxes. The correction was checked in scripted runs.

## Display

- **Skip intro.** Options > Display has a **Skip intro (next start)** choice. It is off by default and saves to
  `[display] skip_intro = off | on` in `display.ini`. `KZ2_SKIP_INTRO=0|1` overrides it for one run. This skips
  the opening movie page; it leaves later cutscenes unchanged.
- **Window modes.** Borderless window (the default for a new install), windowed or fullscreen: pick one in the
  installer, in the portable zip's first run or with the Start menu entry "Display". Alt+Enter switches between
  borderless and a window while playing; a `display.ini` you already have keeps its mode.
- **Field of view** can be widened in Options > Display (45-75; 45 is the original), which can help with motion
  sickness. It changes first-person play only; cutscenes keep their framing.
- **Motion blur** is off by default (it looks doubled below 30 frames per second); a switch turns it back on.
- **Upscaling and sharpness.** Options > Display has Off and FSR 1 choices and a sharpness setting.
- **Gamma.** The game's gamma screen is available at first boot.

## Subtitles and text

- **Subtitles.** The game's own subtitles show in cutscenes (seen in the first level's briefing). The game's options
  menu, where the PS3 version turns them on or off, is not in the port yet, so they cannot be turned off for now.
- **Languages.** The game's language screen loads; only English has been tried.

## Installer and launcher

- The installer uses standard Windows controls and the Windows interface font for its text (the headings use the
  project's font). A Windows high-contrast theme turns off the installer's dark style, so the high-contrast colours
  apply.
- The launcher's questions and errors are standard Windows message boxes, which screen readers read.
- The installer's progress page shows the step and the elapsed time as text, not only as a bar.
