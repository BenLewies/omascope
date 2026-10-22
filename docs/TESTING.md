# Omascope validation

The original personal workflow was exercised on Omarchy 4.0.4, Hyprland 0.56.2, Quickshell 0.3.1, and a Logitech Brio 500 webcam. Omascope v0.1.0 packages that workflow with portable paths, consistent names, isolated runtime setup, and reversible integration.

Automated checks cover:

- Countdown sequencing, webcam preview before recording, and cancellation.
- Confirmed discard of only the matching active recording.
- Face-framing bounds, smoothing, detection loss, and multiple faces.
- Geometry persistence and fallback after display changes.
- Hover detection within the visible circular webcam area.
- Settings persistence, validation, and output-folder creation.
- Setup refresh, migration, unrelated setting preservation, and rollback safeguards.
- Model checksum and plugin manifest integrity.
- Python/Bash/Lua syntax and compilation of the pointer bridge against installed headers.

The initial package build passed 27 tests and completed with `makepkg`. The build host has uv installed outside pacman, so its build used `--nodeps` after checking the other declared dependencies; installation on a clean machine still requires the declared `uv` package.

An Arch package is built with `makepkg`, and its file list is checked for user data, cache files, bundled virtual environments, and unintended files. These are not substitutes for a clean desktop installation test.

Before a public release, test a clean Omarchy installation, upgraded installations with custom shell plugins, different monitor scales/layouts, other webcams, and both recording modes. ARM, non-Omarchy desktops, system OpenCV 5, and arbitrary older/newer Hyprland or Quickshell versions are not validated.

The package is deliberately not installed over the developer's working live configuration during preparation. Use the documented setup flow when ready, and stop recordings before installation, updates, or rollback.
