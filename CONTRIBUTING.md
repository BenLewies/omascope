# Contributing to Omascope

Use small, focused changes and preserve the Omascope naming convention for commands, plugin IDs, window titles, and keybinding descriptions. Keep upstream API names where compatibility requires them.

Run `make test` and build a package with `./scripts/build-package`. Test full-screen capture, stop/save, discard confirmation, webcam toggles, geometry persistence, hidden cursors, and notification actions on a real Omarchy desktop before claiming full compatibility.

Never commit recordings, personal configuration, tokens, cache files, virtual environments, or downloaded third-party wheels. Include license provenance for any new copied code or model. Contributions are submitted under the project's MIT license unless explicitly discussed otherwise.

The AUR recipe is staged in `packaging/`; do not publish it or change repository visibility as part of an ordinary contribution.
