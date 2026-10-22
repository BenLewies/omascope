# Omascope troubleshooting

## The bar control is missing or stale

Run `omascope setup` after installing/updating the package. Setup refreshes the per-user plugin copies and restarts the shell to avoid stale QML component caches. Run `hyprctl configerrors` for configuration errors. If custom menu/notification clones are active, review the conflict and opt in with `--replace-shell-plugins` if appropriate.

## The camera won't open

Close applications holding the webcam, confirm the camera is connected, and run `omascope setup-runtime`. The pinned Python 3.12 / OpenCV 4.12 runtime is deliberate: system OpenCV 5 has a different detector backend/model contract.

Inspect `~/.local/state/omascope-webcam/tracker.log`. The camera must provide a V4L2 capture device supported by OpenCV. Hardware beyond the original Logitech Brio 500 setup needs testing.

## The pointer halo is absent

Inspect `~/.local/state/omascope-pointer/highlight.log`. Confirm installed Hyprland headers match the running compositor. A package update without logging into the updated compositor can create a mismatch; log out/in at a convenient time, then retry. The bridge is version-checked and rebuilt per compositor commit in the user cache. Do not load a binary compiled for a different Hyprland version.

Hidden cursors deliberately have no halo. The effects only run during capture; they are desktop overlays, so a window-only capture may exclude them. Full-monitor and region capture are the primary supported paths.

## Audio is missing

Enable Computer audio and/or Microphone in Omascope before starting. It uses the current default audio devices. Changing audio settings during recording is not supported in v0.1.

## The save path fails

Choose an existing writable destination or a new path whose parent can be created. Removable/network storage must remain mounted during recording. A folder setting changes future captures only. Don't unplug the output drive during a take.

## Copy file doesn't paste into an application

The clipboard contains a `text/uri-list` file reference, not the video bytes or a public sharing URL. Paste into an app that accepts files, or use Open folder and attach the video manually.

## Webcam framing isn't perfect

YuNet is a detector, not an identity recognizer. Low light, occlusion, a face very close to the camera, or multiple people can reduce framing quality. The crop smooths movement and widens after losing a face; it cannot keep body parts in frame if the original camera image never captured them.
