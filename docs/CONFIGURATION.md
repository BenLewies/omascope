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

## Interrupted setup and recovery

Current source uses atomic file replacement for setup and disable. Before changing
shared configuration, it saves the previous files and installation journal under
`~/.local/state/omascope/transactions/` and writes a durable `pending.json` recovery
record. Concurrent setup/disable runs are serialized with a lock.

A write or desktop reload failure restores the pre-operation files and journal.
If setup is killed before it can recover, the next `omascope setup` or
`omascope disable` recovers the pending operation before proceeding. A second
interruption during recovery is also recoverable. Newer user edits are preserved:
recovery stops and identifies the conflicting paths instead of overwriting them.
Keep `pending.json` and its referenced backups until recovery is complete.

These changes are in current source; the existing v0.1.11 release assets predate
them. Stop any active recording before upgrading.

### Concurrent desktop settings saves

Setup retains the exact bytes it read when planning shared shell, Hyprland, and
menu changes. It uses those same snapshots for backups and validates them again
before applying the transaction and before each replacement. A changed, deleted,
or newly created destination makes the stale plan fail; retry setup against the
current settings.

Existing files are replaced with Linux `renameat2(RENAME_EXCHANGE)`, so the exact
file displaced by the rename remains available for comparison and recovery. This
also detects a save made between the last check and the rename. New files use
`RENAME_NOREPLACE`. Recovery uses no-replace renames so it cannot overwrite a newer
save while restoring an earlier one. The pending journal records the staging and
recovery paths before any shared file changes. If concurrent writes prevent full
recovery, their contents and the recovery record are retained and the conflicting
paths are reported; do not delete those recovery files.

### Recover a save that completed during or after setup

Another settings app may already have the original file open when setup replaces
it. Its write can finish during reload, or even after setup has returned. Omascope
therefore **keeps the actual displaced files**, not just copies made before the
write. It never automatically expires these retained files after a completed
setup, disable, or rollback. They remain as hidden `.omascope-*` files beside the
original settings files, with durable mappings under
`~/.local/state/omascope/transactions/*/retained.json`.

Inspect retained files and whether their contents changed from the planned
snapshot:

```bash
omascope recover-settings
```

After the other settings app has finished saving, export changed retained files
to a new directory for review:

```bash
omascope recover-settings --export ~/omascope-recovered-settings
```

The command writes copies and a `manifest.json` mapping each copy to its original
settings path. It refuses an existing export directory and does not modify live
configuration. Compare or merge the recovered settings with the current files,
then reload the affected desktop component. Run another export to a different
new directory if a writer finishes later. Retained files can grow over repeated
setups; remove them manually only after closing all possible settings writers and
reviewing or exporting any saves you need. Do not delete files referenced by an
active `pending.json` recovery record.
