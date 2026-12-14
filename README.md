<p align="center"><img src="docs/assets/omascope.svg" alt="Omascope — Show the work. Present with impact." width="100%"></p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-ffb000"></a>
  <img alt="Built for Omarchy 4" src="https://img.shields.io/badge/built_for-Omarchy_4-ffb000">
  <img alt="Local face tracking" src="https://img.shields.io/badge/face_tracking-on_device-ffb000">
</p>

**Show the work. Present with impact.**

Omascope brings screen capture, a face-tracked webcam bubble, visible mouse actions, and a desktop-bar control panel into one workflow for **Omarchy 4**. Record a walkthrough, show a bug, teach a shortcut, or explain your latest build. Your files stay where you choose.

> **Early release · v0.1.11.** An Arch package recipe is included; Omascope is **not yet published to the AUR**. The underlying workflow was exercised on Omarchy 4.0.4, Hyprland 0.56.2, and Quickshell 0.3.1. Packaging is new; see [validation and limitations](docs/TESTING.md).

[Demo](#watch-the-demo) · [Screenshots](#recording-controls) · [Features](#what-you-get) · [Install](#install) · [Shortcuts](#your-shortcut-sheet) · [Storage](#your-recordings-your-folder) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Support development](#buy-me-a-coffee)

## Watch the demo

[![Omascope recording a desktop with its webcam bubble, pointer halo, and recording controls](docs/assets/screenshots/demo-preview.jpg)](https://github.com/BenLewies/omascope/releases/download/v0.1.11/omascope-demo-2026-12-14.mp4)

**[Watch or download the demo · 3:38](https://github.com/BenLewies/omascope/releases/download/v0.1.11/omascope-demo-2026-12-14.mp4)** · [Original recording · 3440 × 1440, AV1](https://github.com/BenLewies/omascope/releases/download/v0.1.11/omascope-2026-12-14_10-49-24.mp4) · [Release downloads](https://github.com/BenLewies/omascope/releases/tag/v0.1.11)

Recorded with Omascope on **14 December 2026**. The playback copy uses H.264/AAC at 1720 × 720 and retains the full recording and audio. The screenshots below are frames from the same recording, cropped to show the controls and webcam clearly.

| Time | In the demo |
|---|---|
| 0:00 | Webcam overlay and pointer halo on the desktop |
| 1:49 | Recording controls, elapsed time, pause, and stop/save |
| 2:09 | Webcam appearance and outline selection |
| 2:29 | Creator filter controls and live camera effects |
| 3:20 | Flame outline and pointer halo |

> The demo shows the latest local desktop build, including automatic saving of appearance settings. The published **v0.1.11 package still uses Apply/Save buttons**. Attaching this demo to its downloads does not change that package.

## What you get

| Feature | What it does for your recording |
|---|---|
| **Omascope Controls** | Start, stop/save, confirmed discard, audio choices, capture mode, and folder settings from the bar. The recording button shows elapsed time. |
| **Creator filters** | Clean, Stylized, Retro, and Chaos collections, with four strength presets and an Original reset. |
| **Animated outlines** | 27 expressive styles plus five Basic choices, with signature, theme, or custom colors. |
| **Video quality** | Quality and frame-rate controls, advanced codec selection, and an optional 15-second recording test. |
| **Omascope Webcam** | A circular, mirrored camera feed with local YuNet face tracking and head-and-shoulders framing. |
| **A moment to get ready** | Giant flashing 3, 2, 1 centered over the selected recording area. Your webcam appears first, so you can position it before capture begins. |
| **A layout that stays put** | Webcam position and size survive toggles and new recordings. Resize around its center, or snap to nine screen positions. |
| **Follow the pointer** | A translucent yellow halo follows the visible cursor. Clicks pulse, double-clicks get paired rings, and right-clicks get an orange ring marked **R**. |
| **Shortcuts within reach** | Hover over the webcam for its shortcut sheet. Omascope bindings also appear in **Super + K**. |
| **A useful finish** | Saved-recording notifications offer **Open**, **Open folder**, and **Copy file**. |
| **Order without effort** | Configurable storage with sortable monthly subfolders and timestamped filenames. |

Face tracking is local. There is no Omascope account, upload service, or analytics service. Setup downloads dependencies; storing recordings in a synced folder lets *your existing sync client* upload them.

## Recording controls

Choose a screen or region, then switch **Audio**, **Mic**, and **Camera** on or off before recording. Selected inputs have an amber highlight and status dot. During capture, the bar and panel show elapsed time; **Pause/Resume** and **Stop & save** stay within reach. **Discard** asks for confirmation.

The bottom toolbar opens **Recordings**, **Webcam**, and **Settings**. Webcam settings combine a positioning grid, size controls, and appearance choices. Settings contains quality, frame rate, storage, and advanced codec/test options.

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/assets/screenshots/recording-controls.png" alt="Omascope recording panel with elapsed time, Audio, Mic, Camera, Stop and save, and Pause controls" width="360"><br><strong>Record:</strong> inputs, elapsed time, and capture controls.</td>
    <td width="50%" valign="top"><img src="docs/assets/screenshots/webcam-controls.png" alt="Webcam panel showing size controls and the Elemental collection with Aurora outline selected" width="360"><br><strong>Webcam:</strong> placement, size, and appearance in one panel.</td>
  </tr>
</table>

### Webcam framing and appearance

The circular, mirrored webcam uses **local YuNet face tracking** to keep your face framed. Move it freely, snap it to one of nine positions, or resize it around its center. Position and size persist between recordings.

**Creator filters** are grouped into Clean, Stylized, Retro, and Chaos collections. Keep a natural look, use Mono or Cinema, or try Comic Book, Pixel Arcade, VHS Meltdown, Neon Ghost, and Deep-Fried. Strength presets are **25%, 50%, 75%, and 100%**; **Original** restores the unfiltered camera. Processing stays on your machine, and animated effects respect reduced-motion settings. Thermal is a visual effect, not a temperature measurement.

**Outlines** range from None, Static, Pulse, Orbit, and Flow to 27 styles in the Elemental, Cosmic, Arcane, and Crafted collections. Inferno, Phoenix, Ghostfire, Aurora, and other designs surround the camera without changing its framing. Choose signature palettes, live theme colors, or custom colors, plus thickness and cycle speed. Reduced motion freezes animated outlines into static designs.

<p align="center"><img src="docs/assets/screenshots/animated-outline.png" alt="Omascope webcam with a bright flame outline and yellow pointer halo below it" width="460"></p>

In the **demo build**, changing an outline, palette, filter, strength, or video-quality selection saves automatically. Webcam appearance updates on the next renderer refresh, within about one second; there is no Apply button. Complete custom colors save when they form a valid `#RRGGBB` value, and folder edits save when you leave the field or press Enter. These autosave changes are not yet included in the v0.1.11 release package.

### Video quality and quick tests

Pick High, Maximum, or Smaller files quality and **30 or 60 fps**. Under **Advanced options**, choose Auto, H.264, HEVC, or AV1. Auto tries supported hardware encoders before falling back to software H.264. Availability depends on your hardware and installed recorder.

The optional **15-second test** uses your selected capture, audio, and webcam settings. Play the sample to judge motion and image quality, then inspect its size and encoder details. Samples remain in your recordings folder. Encoding changes affect the next recording.

## Install

You need an existing **Omarchy 4 desktop on x86_64**. Omascope builds on Omarchy's shell and recording tools; it is not a standalone desktop recorder for arbitrary Linux environments.

### Manual setup

Omascope is a desktop-bar plugin with a packaged recording backend. **Installing the bar plugin alone is not sufficient.** It needs the helpers in `/usr/lib/omascope`, the native pointer bridge, and an isolated Python webcam runtime. The Plugin Library submission requests **manual-setup**; it does not claim verification or approval.

The root manifest exposes `omascope.controls`. The nested controls and menu folders are bundled package components, not separate library submissions.

### Build and install from source

```bash
gh repo clone BenLewies/omascope
cd omascope
./scripts/build-package --syncdeps
sudo pacman -U dist/omascope-0.1.11-1-x86_64.pkg.tar.zst
omascope setup
```

Review the package recipe before building. `--syncdeps` allows `makepkg` to install missing build/runtime dependencies through pacman; the package build itself runs as your normal user.

**Package installation and desktop setup are separate.** Pacman installs shared files under `/usr`. Running `omascope setup` explicitly enables the integration described below; review these changes before running it. Setup, run as your normal user:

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

Current source includes the Plugin Library review fixes: recorder shutdown is bound to the instance Omascope started, and desktop setup binds changes to the settings it read, detects concurrent saves, and uses atomic writes with recoverable rollback. Displaced settings files remain available for late saves; use `omascope recover-settings` to inspect them and `--export NEW_DIRECTORY` to recover copies. Existing **v0.1.11 release downloads predate these fixes**; build from current source to use them. See [recovery details](docs/CONFIGURATION.md#interrupted-setup-and-recovery).

Build and install the new package, then run `omascope setup` again to refresh the per-user plugin copies. Setup keeps the original restoration records and backs up later edits too. See [configuration and rollback](docs/CONFIGURATION.md). If the bar still shows the old UI after setup, run `omarchy restart shell` to clear cached QML. Stop active recordings before upgrading.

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

The default for a new installation is `~/Videos/Screen Recordings`. Existing settings are migrated where available. In the bar panel, open **Settings** and edit the recordings folder while idle. In v0.1.11, click **Save**; in the demo build, leave the field or press Enter to save automatically. New folders are created and checked for writability before the setting changes.

```text
Screen Recordings/
└── 2026-12 (December 2026)/
    ├── omascope-2026-12-11_13-23-21.mp4
    └── omascope-2026-12-14_10-49-24.mp4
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

Recording notifications integrate with the independent **Toasty** project through an optional adapter for Open, Open folder, and Copy file. Omascope does not ship or replace a notification daemon. Install Toasty before migrating an existing `omascope.notifications` service; other notification services are left alone.

See [branding assets and palette](docs/BRANDING.md), [architecture](docs/ARCHITECTURE.md), [troubleshooting](docs/TROUBLESHOOTING.md), and [third-party notices](THIRD_PARTY_NOTICES.md).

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
