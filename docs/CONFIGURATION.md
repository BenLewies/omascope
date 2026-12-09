# Omascope configuration

- Preferences: `~/.config/omarchy/omascope.json` (capture, audio, webcam, recording destination).
- Desktop integration: `~/.config/hypr/omascope.lua`, required after personal bindings.
- Bar plugins: `~/.config/omarchy/plugins/omascope.{controls,menu}`.
- Webcam geometry: `~/.local/state/omascope-webcam/geometry.json`.
- Setup journal/backups: `${XDG_STATE_HOME:-~/.local/state}/omascope/`.
- Webcam runtime: `${XDG_DATA_HOME:-~/.local/share}/omascope/venv`.
- Compiled pointer bridge: `${XDG_CACHE_HOME:-~/.cache}/omascope/pointer/<Hyprland commit>/`.

The existing Omarchy recorder marker and region files remain compatible with Omarchy's recording indicator. These upstream interoperability identifiers are intentionally not renamed.

The installer honors XDG config/state/data directories. Some inherited Omarchy components expect the standard `~/.config/omarchy` location; nonstandard XDG layouts need further integration testing.

Setup preserves unrelated JSON configuration values and menu entries, but rewrites JSONC without its comments. Original files are backed up first. A later setup refresh backs up intervening edits before refreshing managed content.

`omascope disable` only restores a file when its current hash matches the managed version. If you edited it afterward, disable leaves the entire integration in place and reports its path to avoid broken references. Restore the relevant portions manually from the backup, including the `require("hypr.omascope")` line and bar plugin entries. Review that no remaining config references a plugin before removing the package.

The original personal customization's `recording-settings.json` and `circular-webcam/geometry.json` are migrated only when Omascope's corresponding settings do not already exist. The original files are not deleted.

No package hooks automatically edit user configuration, download webcam runtimes, or start recording.

Notifications are owned by Toasty. Omascope installs only its recording action provider under `~/.config/toasty/`.
