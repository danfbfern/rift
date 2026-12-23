# Rift Lab

Keep the Homebrew app and companion as the daily setup. The original baseline was v0.9.2. The current lab baseline is v0.9.4. The lab executable only checks Accessibility and exits before parsing configuration, starting IPC or managing any windows. No window manager switch is needed for this test.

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

## Development conventions

- Keep upstream defaults. For example, an optional Stack style could default to cascade and opt into accordion. Keep the existing cascade path intact. Add a small dispatch at the current layout call site and put the new geometry and tests in a separate module. These are proposed settings only.
- Make one change per commit, pair it with regression tests and keep unrelated formatting separate. Require measurements for performance refactors.
- Use the public fork as origin. Keep main aligned with upstream/main and the Lab tools on lab. Configure upstream as https://github.com/acsandmann/rift.git and disable pushes to it. On a fresh clone repeat the local Git settings below. Keep release workflows disabled on the fork.
- Fetch tags and test selected updates on a disposable integration branch. Review reused resolutions before staging. A clean merge still needs tests. Offer general fixes upstream separately after approval.

```sh
git config rerere.enabled true
git config rerere.autoupdate false
git config remote.pushDefault origin
git remote set-url --push upstream DISABLED
git fetch upstream --tags
git merge-tree --write-tree HEAD v0.9.4
```

## Release and contribution workflow

Before updating, fetch upstream tags, dry-run the merge, then use an integration branch. Run the following from the checkout with a stable absolute CARGO_TARGET_DIR. Neither check needs a running lab window manager.

```sh
cargo +stable test --locked --lib
cargo +stable run --locked --example lab_validate -- "$HOME/.config/rift/config.toml"
```

The v0.9.4 trial passed 839 library tests with two native image tests ignored. The live TOML validated. Physical display transitions and frame timings still need a separate trial. Never run two managers simultaneously. Keep the official version as the daily driver until a measured issue justifies changing it.

Use the lab branch for experiments. Everything pushed here is public. Reproduce each proposed bug on a clean upstream revision with the companion disabled, add a failing test, and keep the fix in one independent commit. Isolate personal sizing policies in the companion or opt-in settings. For an approved public contribution, branch off upstream/main in a separate worktree and cherry-pick only the reviewed fix and test onto that branch. Push the topic branch to origin and compare against upstream/main. Inspect the complete diff before submitting a PR. Never use lab as the PR source. Drop duplicate patches after merging a release that includes them.

Run `./rift-lab prepare-pr TOPIC COMMIT` from the Lab checkout to fetch upstream main and cherry-pick one selected Lab commit into a sibling worktree at `../rift-pr-TOPIC` on branch `pr/TOPIC`. Use a short lowercase topic such as `viewport-fix`. The command leaves the Lab checkout in place and publishes nothing. If a cherry-pick conflicts, resolve it or run `git cherry-pick --abort` inside the new worktree. Review `git diff upstream/main...HEAD` there and run the relevant tests before pushing.

The permission test uses the app in the selected Cargo target directory under lab/Rift Lab.app. With --check, the script verifies the signature and checks access without rebuilding. The retention script requires a positive baseline, rebuilds once and checks for a changed code hash. Exit 2 means no baseline grant. Exit 3 means the rebuilt app lacks access. Keep the same signing method throughout a pair of trials.

## Priorities and evidence

1. Compare stock v0.9.2 and v0.9.4 before adding fixes. Measure first reveal of hidden workspaces after display changes. Calculate final geometry before presentation.
2. Adapt scrolling column widths per display. Preserve manual widths, groups, focus and a 2% overflow preview.
3. Add opt-in accordion with immediate neighbours visible, including edge focus, fixed-size windows and both orientations.
4. Batch resizing and balancing in one layout update.
5. Explore accordion inside scrolling columns.
6. Test fullscreen focus behaviour.
7. Keep menu bar exceptions narrow. Gitify is the known case.

For each change compare identical optimized builds with the feature off and on. Only run one window manager at a time. Isolate settings and state before any live trial. Repeat monitor attach and detach with P hidden and visible, two through five columns, and alternating focus. Track first correct rendered frame, final geometry, median and p95 delay, overlaps, snap-backs and focus errors. Check app redraw separately from requested frames. Record failed trials. Test animations separately. Keep the companion available for rollback and disable only the part under comparison.


## Transfer observations on the official 0.9.4 build

With the companion active, move three temporary windows in Scrolling with the middle window focused. Time from invoking the move to the last observed frame change, five transfers each way. Earlier 0.9.2 runs settled at medians of 55 ms to the ultrawide and 113 ms to the laptop. The 0.9.4 trial measured 60 and 132 ms respectively. The companion and preview settings changed in between, so avoid attributing the difference to Rift alone.

A second 0.9.4 run sampled all frames together. Three of five returns to the laptop briefly showed two windows at the same x position. All ten transfers retained focus. This measures window geometry. Reproduce in stock Rift without the companion before opening an issue. Physical monitor removal with a hidden workspace remains a separate test.
