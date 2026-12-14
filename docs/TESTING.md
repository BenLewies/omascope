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

## Pause/resume — 0.1.2

All 37 unit tests pass, including a real local Unix-socket exchange for the recorder's documented `set-paused` protocol, pause/resume transitions, rejected commands, stale process identity, elapsed-time accounting and stop/discard while paused. The package requires GPU Screen Recorder 6.1.0 or later for this IPC interface. The recorder acknowledges the request before Omascope updates its displayed state; a failed request leaves that state unchanged.

The keybinding is Super + Alt + P; the hover sheet and bar panel include it. Start a new recording after upgrading to create its control socket. The webcam preview remains visible while paused. Live encoded audio/video continuity across pauses remains a desktop validation item; the container results below apply to 0.1.1.

## Clean container installation — 22 October 2026

Omascope 0.1.1 passed a Docker clean-install test using the official Arch Linux base image (`sha256:52dfbd5afb23a220d5ee92dafcb4c788d96c026ed04179890c23adef4c897fa0`), Arch repositories and the signed Omarchy stable repository. Installed versions were Omarchy 4.0.6-1, Hyprland 0.56.2-4, Quickshell 0.3.2-1, uv 0.13.5-1 and system Python 3.14.8-1.

The test reproduced a 0.1.0 bug: the setup CLI returned success without executing setup because its entry-point call was missing. Version 0.1.1 fixes this and adds a subprocess regression test.

Passed checks:

- Resolve and install real dependencies, with package signature checks enabled.
- Build as an ordinary user with normal dependency checks; all 28 unit tests pass.
- Install the built package with pacman; package integrity reports zero altered files.
- Confirm package installation leaves existing user configuration untouched.
- Seed a fresh user with the installed Omarchy configuration templates, then invoke the actual `omascope setup --no-reload` CLI.
- Download Python 3.12, install hash-pinned NumPy/OpenCV in the user runtime, and execute the bundled YuNet detector on a blank frame.
- Repeat setup without configuration drift; verify bar integration and a single Hyprland include.
- Preserve later user edits by refusing partial rollback, then restore the original configuration byte-for-byte.
- Configure a recordings directory containing spaces.
- Compile the pointer bridge against the container's installed Hyprland headers.
- Uninstall the package while retaining the user's runtime and recordings directory.

Run it again from an Omarchy host with Docker available:

```sh
./scripts/test-container
```

The script mounts the checkout and public Omarchy package-signing keyring read-only, creates an unprivileged test user, and removes the container on exit. It neither mounts your home directory nor accesses your desktop, camera or GPU. Set `OMASCOPE_TEST_KEYRING` to another directory containing the trusted public `omarchy.gpg`, `omarchy-trusted` and `omarchy-revoked` files if needed. `OMASCOPE_TEST_IMAGE` overrides the pinned base image. Package repositories are rolling, so subsequent dependency versions can differ.

The Arch base image normally excludes documentation; the fixture enables documentation extraction to permit complete package integrity checks. Omarchy's Limine/initramfs hooks report missing boot partitions in an unbooted container; system-service reloads are skipped. These are container limitations, not a boot test. No package signature or dependency checks are bypassed.

## Remaining desktop validation

This is an installation and headless runtime test, not a complete Omarchy desktop session. Setup uses `--no-reload`: Hyprland configuration loading, shell QML rendering, pointer bridge loading, webcam capture, audio, encoding, click animations and notification actions still need a real desktop test. Blank-frame inference checks model compatibility, not tracking accuracy.

Before a public release, test a clean booted Omarchy installation, upgraded installations with custom shell plugins, different monitor scales/layouts, other webcams, and both recording modes. ARM, non-Omarchy desktops, system OpenCV 5, and arbitrary older/newer Hyprland or Quickshell versions are not validated.

The package has not been installed over the developer's working live configuration. Stop recordings before installation, updates, or rollback.

## 0.1.10 bar-panel redesign

- All 66 unit tests pass using the existing Python 3.12 / NumPy 2.2.6 webcam environment.
- Package builds and runs its check phase successfully. Local builds used `--nodeps` because NumPy is supplied by that environment rather than the system `python-numpy` package; runtime dependencies were already present.
- Plugin manifest validation and QML syntax checks pass. Isolated desktop previews of home, webcam, settings and paused states render without QML warnings or errors; the installed bar widget also renders successfully.
- This change retains the recorder backend. A new end-to-end screen/audio/webcam recording was not performed for this UI release.

## Plugin Library review regressions

The current source suite includes isolated fake recorder processes to verify that
normal stop and the forced timeout fallback leave a second recorder running.
It also checks stale/PID-reused/previous-boot ownership, identity revalidation
after opening a Linux pidfd, and discard timeouts that preserve the recording.
No real desktop recording is started by these tests.

Setup tests inject failed atomic replacements and failed desktop reloads, and
terminate a child setup process after its first configuration replacement. They
verify automatic recovery on subsequent setup/disable, restoration of the prior
installation journal and permissions, preservation of newer user edits, and
rollback of new files and symlinks. The test suite requires local subprocesses
and Unix sockets; a sandbox that denies them cannot run the full suite.

The concurrent-setup regression tests cover shared-file edits after planning,
during runtime preparation, between commit steps, in the check-to-rename gap,
and during rollback. They also cover newly created/deleted destinations, changed
symlink targets, and process death immediately after exchanging a concurrently
saved file. Recovery must preserve the concurrent content and must never report
a successful stale setup.

Late-save coverage holds an actual writable file descriptor open across setup's
atomic exchange. It finishes the write during `reload_shell()` and, separately,
after a successful commit, then verifies the same displaced inode remains
reachable and exportable without changing live settings. Additional tests cover
failed reload, a subsequent setup retaining earlier saves, refusal to overwrite
an export directory, and interruption after the durable completion record but
before pending-journal cleanup.
