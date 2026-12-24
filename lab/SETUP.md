# Installation and switching

## Switching managers

Run these commands from the checkout. Use macOS with Python 3.9+, Xcode command line tools, Rust stable, and the Homebrew CLI on PATH. Set `RIFT_LAB_IDENTITY` to an Apple Development identity for builds. Set `RIFT_BREW_APP` if the official app is outside `~/Applications/Rift.app`. Optional machine-specific exports can go in the ignored `target/local.sh`.

| Command | Result |
| --- | --- |
| `rift-lab version` | Show the active build and its binary version without switching |
| `rift-lab switch` | Show both builds and ask before switching. Enter keeps the current one. When idle, choose lab or brew |
| `rift-lab switch lab` | Select Lab directly, including from scripts |
| `rift-lab switch brew` | Select Homebrew directly |
| `rift-lab build` | Build and sign the optimized manager in ~/Applications and check its Accessibility grant |
| `rift-lab benchmark-resize native` | Measure resizing on empty Scrolling workspaces M and 3 |
| `rift-lab benchmark-stack` | Compare Cascade and Accordion with five temporary windows on empty Scrolling M |
| `rift-lab benchmark-focus` | Measure native arrow focus with temporary windows on M |
| `./rift-lab benchmark --pairs 5 --workspace M` | Measure native transfers with the Homebrew CLI |

Use `rift-lab switch brew` before rebuilding a live Lab manager. Direct selection leaves an already active target in place. Launch the manager through the switcher. Avoid automatic relaunch services. The switcher serializes its commands, checks the signed Lab manager with a short-lived permission probe, saves and exits the old manager, checks for a fresh snapshot, and launches with `--restore`. It keeps a copy under `~/.rift/lab-before-<destination>.ron`. If launch fails with no manager present it tries the prior app. Run `rift-lab version` if interrupted. An unresponsive process requires manual attention. A switch may briefly reveal workspaces while repairing changed display assignments. The switcher reselects the previously active workspaces if the display set is unchanged.

Run `python3 -B lab/test_manager.py` for lifecycle tests. For a global command, link the launcher with `ln -s "$PWD/rift-lab" /opt/homebrew/bin/rift-lab` from the checkout on Apple Silicon.

## Local commands

Run `./rift-lab help` in the checkout. Use the same absolute CARGO_TARGET_DIR for every permission check. Changing it creates a different app path. Use `./rift-lab check` to verify the existing build, `./rift-lab retention` for the guarded comparison and `./rift-lab probe NUMBER` only when intentionally replacing the probe. Set RIFT_LAB_IDENTITY to the same signing identity throughout the experiment. Without it, probe builds use ad hoc signatures.

For upgrades use `./rift-lab merge-check TAG` with a fetched tag, then run `./rift-lab test` and `./rift-lab validate` after merging. Validation reads the local Rift config. None of these commands installs or launches a second window manager.

## Permission experiment

On macOS install Xcode command line tools and Rust stable via rustup. Run from the repository root.

```sh
./lab/probe.sh 1
./lab/probe.sh --check
# After granting Rift Lab access in System Settings
./lab/retention.sh
```

The script compiles Rift, bundles it under the Cargo target directory, signs and verifies it, then uses Launch Services to open it. Keep the target directory stable. A direct shell run can reflect the launching application's permissions. A false result means the app has no current Accessibility grant. The polling test only checks whether the API can be called.

For the initial trial, two ad hoc builds reported false with different hash-based designated requirements. The macOS privacy log later showed a stored requirement for revision 1 and rejected revision 3 because its code hash differed. With a stable Apple Development identity, revisions 5 and 6 both reported Accessibility access despite different code hashes. A separate launch of revision 6 confirmed the grant. Keep RIFT_LAB_IDENTITY stable and repeat the trial after certificate changes. Never commit signing keys, credentials, personal settings or window captures. Keep the app ID io.github.danfbfern.riftlab distinct from Homebrew.

A new Mac can automate clone, build, signing with an existing identity, verification and installation. Plan for a local privacy approval. Keep this macOS step separate from cross-platform dotfiles. To retire the test, remove its Accessibility entry if granted, then archive the lab checkout. The probe installs no service.
