<p align="center"><img src="docs/assets/omascope.svg" alt="Omascope — Show the work. Present with impact." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-ffb000"></a>
  <img alt="Built for Omarchy 4" src="https://img.shields.io/badge/built_for-Omarchy_4-ffb000">
  <img alt="Local face tracking" src="https://img.shields.io/badge/face_tracking-on_device-ffb000">
</p>

**A recording should capture your explanation—not your struggle with the recording tools.**

Omascope brings screen capture, a face-tracked webcam bubble, visible mouse actions, and a desktop-bar control panel into one workflow for **Omarchy 4**. Record a walkthrough, show a bug, teach a shortcut, or explain your latest build. Your files stay where you choose.

> **Early release · v0.1.11.** This repository is private during development. An Arch package recipe is included; Omascope is **not yet published to the AUR**. The underlying workflow was exercised on Omarchy 4.0.4, Hyprland 0.56.2, and Quickshell 0.3.1. Packaging is new; see [validation and limitations](docs/TESTING.md).

[Install](#install) · [Shortcuts](#your-shortcut-sheet) · [Storage](#your-recordings-your-folder) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Support development](#buy-me-a-coffee)

## What you get

| Feature | What it does for your recording |
|---|---|
| **Omascope Controls** | Start, stop/save, confirmed discard, audio choices, capture mode, and folder settings from the bar. The recording button shows elapsed time. |
| **Omascope Webcam** | A circular, mirrored camera feed with local YuNet face tracking and head-and-shoulders framing. |
| **A moment to get ready** | Giant flashing 3, 2, 1 centered over the selected recording area. Your webcam appears first, so you can position it before capture begins. |
| **A layout that stays put** | Webcam position and size survive toggles and new recordings. Resize around its center, or snap to nine screen positions. |
| **Follow the pointer** | A translucent yellow halo follows the visible cursor. Clicks pulse, double-clicks get paired rings, and right-clicks get an orange ring marked **R**. |
| **Shortcuts within reach** | Hover over the webcam for its shortcut sheet. Omascope bindings also appear in **Super + K**. |
| **A useful finish** | Saved-recording notifications offer **Open**, **Open folder**, and **Copy file**. |
| **Order without effort** | Configurable storage with sortable monthly subfolders and timestamped filenames. |

Face tracking is local. There is no Omascope account, upload service, or analytics service. Setup downloads dependencies; storing recordings in a synced folder lets *your existing sync client* upload them.

## Install

You need an existing **Omarchy 4 desktop on x86_64**. Omascope builds on Omarchy's shell and recording tools; it is not a standalone desktop recorder for arbitrary Linux environments.

### From this private repository

Sign in to GitHub with an account that can access the repository:

```bash
gh repo clone BenLewies/omascope
cd omascope
./scripts/build-package --syncdeps
sudo pacman -U dist/omascope-0.1.11-1-x86_64.pkg.tar.zst
omascope setup
```

Review the package recipe before building. `--syncdeps` allows `makepkg` to install missing build/runtime dependencies through pacman; the package build itself runs as your normal user.

**Package installation and desktop setup are separate.** Pacman installs shared files under `/usr`. `omascope setup`, run as your normal user:

1. Checks for conflicting custom menu plugins.
2. Creates an isolated Python 3.12 runtime with hash-pinned NumPy and OpenCV packages.
3. Backs up and merges your bar, menu, and Hyprland configuration.
4. Adds the Omascope bar control and keybindings.
5. Reloads Hyprland and the desktop shell.

Initial webcam setup requires internet access. It does not replace the system Python or OpenCV installation.

### Already using a custom menu plugin?

Setup stops before changing files and lists the conflicting plugins. To replace the active menu plugin with Omascope's menu:

```bash
omascope setup --replace-shell-plugins
```

Their files remain on disk, and configuration backups are retained. Other custom features in those plugins are not automatically merged. The original personal recording settings and webcam geometry are migrated when found.

### Updating

Build and install the new package, then run `omascope setup` again to refresh the per-user plugin copies. Setup keeps the original restoration records and backs up later edits too. See [configuration and rollback](docs/CONFIGURATION.md).

## Your first recording

1. Click the **Omascope** icon in the bar.
2. Choose **Full screen** or **Choose a screen or region**.
3. Enable computer audio, microphone audio, and webcam as needed.
4. Click **Start recording** and select the capture area if prompted. Adjust your webcam while the large 3, 2, 1 flashes in its center. The numbers disappear before capture starts.
5. Present normally. The pointer effects make your actions easier to follow.
6. Press **Alt + Print** to stop and save. Open or copy the file from the notification.

Need a break? **Super + Alt + P** pauses/resumes capture. The bar shows Paused and freezes the timer; your webcam preview stays available. Stop/save and discard also work while paused.

Need to abandon a take? **Super + Alt + X** asks before discarding the active recording. Existing recordings are not swept up or deleted.

## Your shortcut sheet

| Shortcut | Omascope action |
|---|---|
| **Alt + Print** | Open recording choices when idle; stop and save while recording |
| **Super + Alt + W** | Toggle the webcam during recording, retaining its layout |
| **Super + Alt + [ / ]** | Make the webcam smaller / larger around its center |
| **Super + Alt + 1–9 on the numpad** | Place the webcam using the grid below |
| **Super + mouse drag** | Move the webcam freely using Hyprland's normal window drag |
| **Super + Alt + P** | Pause or resume the current recording |
| **Super + Alt + X** | Cancel the countdown or confirm discarding the current take |
| **Super + K** | View the desktop's keybinding reference, including Omascope |

```text
                 Super + Alt + numpad

          7 Top left    8 Top center    9 Top right
          4 Mid left    5 Center        6 Mid right
          1 Bottom left 2 Bottom center 3 Bottom right
```

The numpad bindings use physical keycodes, so Num Lock does not change their meaning. Hover over the webcam for the on-screen reference. Like other desktop overlays, that sheet is visible in a full-screen recording when shown.

## Your recordings, your folder

The default for a new installation is `~/Videos/Screen Recordings`. Existing settings are migrated where available. In the bar panel, open **Settings**, edit **Save location**, and click **Save** while idle. New folders are created and checked for writability before the setting changes.

```text
Screen Recordings/
└── 2026-10 (October 2026)/
    ├── omascope-2026-10-22_14-08-03.mp4
    └── omascope-2026-10-22_14-21-17.mp4
```

The selected folder applies to new captures started through Omascope, including its Alt + Print menu. It does not move existing recordings or alter unrelated recording applications. **Copy file** places a file URI on the clipboard; the destination app must support pasting files.

## Commands for the keyboard crowd

```bash
omascope panel            # Open/close the bar panel
omascope start            # Start using saved panel preferences
omascope stop             # Stop and save, if recording
omascope discard          # Ask before discarding
omascope webcam           # Toggle webcam during a recording
omascope folder           # Open your configured destination
omascope status           # JSON status for scripts
omascope setup-runtime    # Rebuild/repair the isolated webcam runtime
```

The Alt + Print quick menu has explicit presets. Those presets are independent of the panel's saved audio/webcam choices.

## How it fits together

Omascope orchestrates **GPU Screen Recorder** for capture, **mpv** for the circular webcam surface, **OpenCV + YuNet** for local framing, and **Quickshell** for desktop controls and overlays.

A small, read-only **Omascope Pointer** Hyprland plugin exposes cursor position, actual visibility, and mouse-button presses. It does not consume clicks or monitor keyboard input. The bridge compiles into your cache for the running compositor version. A version mismatch is rejected; pointer effects may need rebuilding after Hyprland upgrades while ordinary recording remains available.

See [architecture](docs/ARCHITECTURE.md), [troubleshooting](docs/TROUBLESHOOTING.md), and [third-party notices](THIRD_PARTY_NOTICES.md).

## Remove or roll back

Stop active recordings first, then:

```bash
omascope disable
sudo pacman -R omascope
```

Disable restores managed files only when they still match Omascope's installed versions. If any managed file contains later edits, rollback leaves the integration in place and reports the conflicts for review. Recordings are never removed. Preferences, backups, downloaded runtime, and cache remain available for recovery or deliberate manual cleanup.

## Buy me a coffee

If Omascope makes your next demo smoother, a coffee is a lovely way to support its development. ☕

<!-- OMASCOPE_DONATION_START -->
**PayPal support is coming soon.** A verified donation link has not been configured yet.
<!-- OMASCOPE_DONATION_END -->

Omascope remains MIT licensed and fully usable without donating. [Maintainer: enable the PayPal button](docs/DONATIONS.md).

## Contribute

Reproducible bug reports, compatibility testing, and focused fixes are welcome. Include your Omarchy, Hyprland, and Quickshell versions and whether you're recording a full screen or a region. Remove private paths and content from logs before sharing them.

```bash
make test
# Full clean-install test in a disposable Arch Linux container:
./scripts/test-container
```

Tests cover countdown/discard behavior, geometry, face-framing math, settings, model integrity, and reversible setup. Hardware and compositor checks still need a real desktop. See [CONTRIBUTING](CONTRIBUTING.md).

## License and credits

**MIT** for Omascope's original code. Adapted Omarchy material and the YuNet model retain their MIT notices; Hyprland attribution is included. Runtime dependencies retain their own licenses. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES.md).

Built by **Ben Lewies**, on the work of the Omarchy, Hyprland, Quickshell, GPU Screen Recorder, mpv, OpenCV, and NumPy communities. Omascope is an independent add-on, not an official Omarchy product.

## Notification ownership

Toasty is the independent notification project. Omascope no longer ships or replaces a notification daemon. It owns only `integrations/toasty/`, which supplies recording-specific Open, Open folder, and Copy file actions. Setup installs that optional adapter and migrates an existing `omascope.notifications` service entry to `toasty.notifications`; install Toasty before migrating. Other notification services are left alone.

## Recording panel

The bar panel separates **Record**, **Webcam**, and **Settings**. Capture and audio choices live in Record; webcam placement and appearance live in Webcam; encoding, an optional 15-second quality test, and the recordings folder live in Settings. Start, pause, and stop/save remain visible while scrolling. Discard retains its confirmation dialog.

After upgrading, run `omascope setup --skip-runtime --no-reload` to refresh the user plugin copy, then `omarchy restart shell` if the old panel is still cached. Settings and recordings are preserved.

### Creator filters

Webcam → Appearance groups filters into Clean, Stylized, Retro, and Chaos. New presets include Comic Book, Neon Ghost, Pixel Arcade, VHS Meltdown, and Deep-Fried. Choose Subtle (25%), Balanced (50%), Strong (75%), or Full (100%) strength, then apply appearance. Original restores the unfiltered camera. All processing stays local. VHS and Neon Ghost respect reduced motion; neon retains only one frame of history, discarded on filter changes.

Filter tests require NumPy (`numpy==2.2.6`, already included in the webcam runtime). Run them with the Omascope virtual environment on PATH, or install NumPy in a development virtual environment.

Version 0.1.10 expands every collection: five Clean looks, five Stylized looks, five Retro looks, and six Chaos concepts (Funhouse has four separate distortions). Slit-Scan retains at most 12 uint8 frames, about 8.3 MB at 480×480; other temporal effects retain one frame. Switching effects, reducing strength to zero, changing resolution, or pausing frame delivery clears history. Reduced-motion mode uses static versions. Thermal is a brightness-based visual effect, not a temperature measurement.

Values saved by the previous strength slider are read as the nearest of the four presets; applying appearance saves that preset.

### Animated outlines

Version 0.1.10 adds 27 looping outline styles in Elemental, Cosmic, Arcane, and Crafted collections, alongside the five Basic choices. Signature palettes, live theme colors, and custom colors are available. The existing thickness and cycle controls remain; reduced-motion mode freezes each outline into a static design. No power-up functionality is included.

The renderer now outputs a 576×576 transparent canvas containing the original 480×480 camera image, with 48 pixels of room on each side for outward effects. The size control measures the entire frame, so the face appears slightly smaller at the same window size; use Larger to compensate. All styles keep the same framing when switching. Transparent edges require backdrop blur and decorations to be disabled for the webcam; fresh setup includes these window rules. Existing customized window rules are preserved by the release installer. Restart an already-open webcam after upgrading.

Version 0.1.10 strengthens Inferno, Phoenix, and Ghostfire with taller, fuller flames, brighter cores, and larger embers. Their existing colors and animation controls remain. The camera framing and transparent canvas dimensions are unchanged.

## Compact recording panel (0.1.10)

The bar panel uses a compact layout inspired by Yogurt Bar. Choose a screen or area, toggle **Audio**, **Mic**, and **Camera**, then select **Record**. Selected inputs have a highlighted background and status dot; hover for details. During capture, the panel shows elapsed time with **Pause/Resume** and **Stop & save** controls.

The icon toolbar opens **Recordings**, **Webcam**, and **Settings**. Webcam positioning uses a directional grid and size buttons. Settings keeps quality and motion visible, with codec choices and sample recording tests under **Advanced options**. Existing recorder behavior and saved preferences are retained.

## Pointer Halo branding (0.1.11)

Omascope now uses the Pointer Halo logo and **Show the work. Present with impact.** tagline. The bar button, panel header, README banner, and scalable app icon share the same mark. Amber accents and an ivory-on-charcoal header carry the identity through the recording controls, while recording and pause remain distinguishable. See [branding assets and palette](docs/BRANDING.md).

After upgrading, refresh the user plugin with `omascope setup --skip-runtime --no-reload`, then run `omarchy restart shell` to clear cached QML and display the new branding. Stop active recordings before upgrading.
