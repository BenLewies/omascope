# Omascope third-party notices

Omascope's original code is MIT licensed. Upstream ownership and terms are retained.

| Material | Source and version | License / notice |
|---|---|---|
| Adapted recording/resizing scripts, shell menu plugin, window rules | [Omarchy](https://github.com/basecamp/omarchy), installed 4.0.4 sources | Copyright David Heinemeier Hansson; MIT, `LICENSES/Omarchy-MIT.txt` |
| YuNet model `face_detection_yunet_2023mar.onnx` | OpenCV Zoo commit `f12e12798e8314f7c074a6656816c048dcc95b7a`; exact URL and hash in `lib/webcam/MODEL-SOURCE.json` | Copyright 2020 Shiqi Yu; MIT, `LICENSES/YuNet-MIT.txt` |
| Toolbar and icon components | Yogurt Bar by Ben Lewies, adapted from the installed `bjl.yogurt` plugin | Copyright 2026 Ben Lewies; MIT, `plugins/omascope.controls/LICENSE` |
| Hyprland interfaces used to compile the pointer bridge | [Hyprland](https://github.com/hyprwm/Hyprland), tested 0.56.2 | BSD-3-Clause; `LICENSES/Hyprland-BSD-3-Clause.txt` |

The recorder implementation, UI, model, and bridge are separate components. Installing runtime dependencies does not relicense those dependencies under Omascope's MIT license.

Runtime dependencies are obtained separately, not redistributed as bundled executables or Python wheels:

- GPU Screen Recorder: GPL-3.0-only.
- mpv and FFmpeg: applicable GPL/LGPL terms depend on their builds.
- Quickshell: LGPL-3.0-only; Qt has its own module-specific licenses.
- OpenCV 4.12: Apache-2.0; `opencv-python-headless` wheels include additional third-party notices.
- NumPy 2.2.6: BSD and bundled-library notices.
- uv and its downloaded Python runtime retain their respective upstream licenses.

The isolated runtime preserves the license files supplied by installed wheels. If distributing a prebuilt runtime later, audit and supply its third-party notices and any required corresponding source separately. Do not copy an existing virtual environment into a release.

Omascope is an independent project, not an official Omarchy, Hyprland, OpenCV, PayPal, or Loom product. Compatibility names do not imply endorsement. Upstream service/IPC identifiers remain where required for Omarchy integration.
