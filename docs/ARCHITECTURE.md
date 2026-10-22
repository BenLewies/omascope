# Omascope architecture

`bin/omascope` is the public CLI. `lib/control.py` supplies the bar UI adapter and preferences. `lib/bin/omascope-controls` owns countdown and confirmed-discard state, and launches `omascope-record`, an adapted Omarchy recording script.

`lib/webcam/tracker.py` reads V4L2, runs YuNet locally, smooths the crop with `framing.py`, mirrors it, applies a circular alpha mask, and feeds mpv. Hyprland rules match the `Omascope Webcam` title and `Omascope-Webcam-*` classes. Geometry is captured before closing and restored before capture.

`lib/pointer/bridge.cpp` registers a version-checked, read-only Hyprland query and mouse-button listener. `state.py` polls that query while the recording process identity matches. `shell.qml` renders a click-through halo and transient click rings. The helper exits with the recorder; the bridge remains loaded and stops collecting events once polling stops. It does not register keyboard listeners.

`plugins/omascope.controls` is the bar panel. The menu and notification plugins are adapted Omarchy sources, distributed as full plugin templates to preserve upstream plugin loading contracts. Keeping those copies compatible with future Omarchy shell APIs is a maintenance responsibility.

`lib/setup.py` installs per-user integrations from system-owned templates and journals original files. Packaging never installs anything directly under a user's home directory.

Face tracking never uploads frames. The recorder writes media to the user's selected filesystem destination. Third-party sync software may independently upload that directory.
