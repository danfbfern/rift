# Rift Lab

Homebrew Rift is the fallback for the signed Lab manager. Both use the same local config, companion and layout snapshot. Use compatible versions and settings. The original permission experiment remains a separate probe-only build.

## Benchmark history

See [benchmark results and reproduction steps](BENCHMARKS.md). Preserve the stock and companion baselines. Append results after each migration and review final geometry alongside timings.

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
| `./rift-lab benchmark --pairs 5 --workspace M` | Measure the current manager with riftx |

Use `rift-lab switch brew` before rebuilding a live Lab manager. Direct selection leaves an already active target in place. Launch the manager through the switcher. Avoid automatic relaunch services. The switcher serializes its commands, checks the signed Lab manager with a short-lived permission probe, saves and exits the old manager, checks for a fresh snapshot, and launches with `--restore`. It keeps a copy under `~/.rift/lab-before-<destination>.ron`. If launch fails with no manager present it tries the prior app. Run `rift-lab version` if interrupted. An unresponsive process requires manual attention. A switch may briefly reveal workspaces while repairing changed display assignments. The switcher reselects the previously active workspaces if the display set is unchanged.

Run `python3 -B lab/test_manager.py` for lifecycle tests. For a global command, link the launcher with `ln -s "$PWD/rift-lab" /opt/homebrew/bin/rift-lab` from the checkout on Apple Silicon.

## Native arrow navigation

The contribution branch adds two optional settings under `[settings.layout]`. Both default to false. With `focus_include_floating = true`, Right moves past the last tile into a stable list of managed panels in this workspace. Left reverses direction. With `focus_wrap = false` movement stops at both ends. Wrapping only applies to this mixed navigation or to panels alone. Up and Down retain native row navigation. The separate Lab setting `focus_lock_fullscreen` guards Scrolling until fullscreen ends, unless exit-on-focus is enabled.

Both managers use native move_focus bindings in config.toml. Lab optionally reads lab.toml from the same directory on startup and reload. Put only differences there. TOML sections merge recursively and arrays and inline values replace the corresponding base values. Settings and config saves edit the base only. Overrides win until removed. Alternative filenames passed with --config are standalone.

The native focus benchmark requires an empty Scrolling workspace M and permission to post keyboard events. It uses two resizable and two fixed-size temporary windows, checks each edge, joined rows and fullscreen, and times keyboard events to foreground application changes. The historical companion comparison below predates its retirement.

### Focus results on Lab ff7a2d2

Two complete runs yielded 120 timed transitions per path. Median shortcut-to-focus latency fell from 30.70 ms through riftx to 20.99 ms natively. The corresponding p95 values were 38.25 and 24.64 ms. Tile-to-tile, tile-to-panel in either direction and panel-to-panel each contributed 40 observations per path. Both runs passed non-wrapping edge checks, return to each joined row and the fullscreen guard.

## Transfer baseline

Use two displays of different widths and an empty Scrolling workspace. Leave focus alone during measurement. The test creates three temporary resizable windows and focuses the middle one before each move. It samples WindowServer bounds together for at least 650 ms, reports the last observed geometry change, transient and final overlap, missed samples and focus retention. It closes the test windows and reselects the previous active workspaces. Save stdout outside the repo to compare runs. The small default sample gives a rough median and a p95 equal to the slowest sample. These measurements include the companion and sampling overhead. They do not measure rendered content or physical hotplug.

### First paired 0.9.4 baseline

Five round trips per build after compilation finished. Both ran the same companion and config. Values are milliseconds to the last observed geometry change. Overlap counts include transient samples.

| Manager | Destination width | Median | p95 | Trials with overlap |
| --- | ---: | ---: | ---: | ---: |
| Homebrew | 3440 | 70.4 | 86.7 | 0/5 |
| Lab | 3440 | 58.8 | 69.7 | 1/5 |
| Homebrew | 1800 | 137.6 | 174.8 | 4/5 |
| Lab | 1800 | 156.9 | 169.7 | 4/5 |

All 20 transfers retained focus and ended without overlap. Homebrew ran first. Repeat with alternating order and more trials before drawing performance conclusions. Next isolate the native path from companion corrections. Treat a display unplug as a separate scenario.

### Larger 0.9.4 comparison

Four blocks of ten round trips, ordered Lab, Homebrew, Homebrew, Lab. Both used the same companion and three temporary columns with the middle one focused. Each row covers 20 transfers. The p95 is the second slowest observation.

| Manager | Destination width | Median ms | p95 ms | Brief overlap |
| --- | ---: | ---: | ---: | ---: |
| Homebrew | 3440 | 60.0 | 66.9 | 1/20 |
| Lab | 3440 | 62.0 | 67.8 | 2/20 |
| Homebrew | 1800 | 155.85 | 209.0 | 9/20 |
| Lab | 1800 | 141.55 | 183.8 | 13/20 |

All 80 transfers ended with expected focus and no overlap. Two Homebrew focus interruptions were logged during resizing in the second block. The check verifies final focus and overlap, not exact final widths. The earlier smaller sample ranked the managers differently on both displays. Prioritize transient overlap on the narrower display and record width errors and interruptions per trial in future runs.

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

## Fork workflow

Push topic branches to the fork and open PRs against lab. Leave review and merging to the owner. For dotfiles, push directly to main in a small number of cohesive commits. Keep local experiments and unrelated changes out of both histories.

1. Keep `main` aligned with upstream. Use `lab` for the daily build. Start fork-only work on a topic branch from `lab`. For general fixes, keep a clean branch based on the upstream snapshot and cherry-pick the general changes onto a Lab integration branch.
2. Open the integration PR explicitly against **danfbfern/rift**, base **lab**. Check the destination before submitting. Include the problem, reproduction, tests, benchmark comparison where relevant, and any rollback or configuration notes.
3. Squash merge one independently reversible change per PR. Include its tests, documentation and benchmark results. Keep unrelated fixes separate. Use a descriptive conventional commit title. Revert the squash commit to roll back that feature.
4. Keep published history stable. Use the clean feature branch for potential upstream contributions. Obtain explicit owner approval before interacting with upstream, including fetching updates, opening issues or submitting PRs. The upstream commands below are for approved work only.

Historical benchmark IDs identify the actual builds tested before history consolidation. The original Lab history is retained locally under `refs/backups/before-squash/lab`.

## Development conventions

- Keep upstream defaults. Stack uses Cascade unless explicitly configured. Set `style = "accordion"` in `[settings.layout.stack]` to expose only the immediate neighbours. Each strip uses `stack_offset` points, reduced when necessary to accommodate minimum sizes. This applies to Stack and embedded stacks. Joined scrolling rows retain their split.
- Group related work into one squash commit per feature, pair it with regression tests and keep unrelated formatting separate. Require measurements for performance refactors.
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

The v0.9.4 trial passed 839 library tests with two native image tests ignored. The live TOML validated. Physical display transitions and frame timings still need a separate trial. Never run two managers simultaneously. Keep the official version available for comparisons.

### Design and review for every change

- Start from the behaviour and its owner. Trace a command to the code that decides the result, inspect nearby tests and follow that subsystem’s conventions. Ask where the code would live if this fork disappeared tomorrow.
- Prefer an edit at the existing decision point for a small policy change. Extract a module when it owns a coherent algorithm with a clear interface and independent tests. Use Git branches and commits to separate changes. A lower chance of a merge conflict alone is insufficient reason for another abstraction.
- Keep current defaults, document opt-in behaviour and test both paths. For bug fixes, demonstrate the failing case on an unmodified build first. Check the smallest affected test suite, the library suite, formatting of touched code, and the final diff. Include measurements for performance claims.
- For example, directional focus belongs in the layout engine’s existing `move_focus_internal` flow. Reuse its focus commit path, fullscreen checks and workspace filtering. Test both ends, mixed windows, panels alone, joined rows, stacked containers, other displays and the unchanged default. Keep workspace cycling and Mission Control independent. A new accordion geometry algorithm could justify its own module.
- Keep local scripts in `lab/` and personal preferences in dotfiles. Avoid unconditional user-specific rules in the engine. Apply the same tests and review to changes that will only live on Lab.

### Selecting commits for upstream

For an intended contribution, start a clean worktree from a freshly fetched `upstream/main` and develop the general change there. For example, run `git fetch upstream main` then `git worktree add -b pr/focus ../rift-pr-focus upstream/main`. Test with the relevant companion override disabled. Cherry-pick the tested commit onto Lab to try it alongside local customizations. Keep local wiring in a separate commit. Review the clean branch against upstream before proposing a PR.

For an experiment already on Lab, re-evaluate the implementation against the current upstream tree. If the design depends on Lab code or puts logic in the wrong subsystem, port the regression test and reimplement the fix in its natural location. A clean cherry-pick only establishes that Git could apply the patch. Everything pushed to the fork is public.

Run `./rift-lab prepare-pr TOPIC COMMIT` from the Lab checkout to fetch upstream main and cherry-pick one selected Lab commit into a sibling worktree at `../rift-pr-TOPIC` on branch `pr/TOPIC`. Use a short lowercase topic such as `viewport-fix`. The command leaves the Lab checkout in place and publishes nothing. If a cherry-pick conflicts, resolve it or run `git cherry-pick --abort` inside the new worktree. Review `git diff upstream/main...HEAD` there and run the relevant tests before pushing.

The permission test uses the app in the selected Cargo target directory under lab/Rift Lab.app. With --check, the script verifies the signature and checks access without rebuilding. The retention script requires a positive baseline, rebuilds once and checks for a changed code hash. Exit 2 means no baseline grant. Exit 3 means the rebuilt app lacks access. Keep the same signing method throughout a pair of trials.

## Priorities and evidence

P1 covers correctness and the next migration. P2 covers follow-up fixes and cleanup. P3 covers optional experiments. For each change, record the reproduction, expected outcome and evidence in the linked review or issue.

### P1 — Restore a single global workspace list

With several native macOS Spaces, save a session, remove a desktop or change displays, then relaunch with restore. Two unused copies of the nine configured workspaces previously surfaced as 27 entries. The offline replay now returns nine through a second save and restore. Repeat with physical disconnect and reconnect. Verify that custom workspaces, hidden live Spaces, pending windows and disconnected display placements survive.

### P1 — Move workspace transfers into Rift

After restore verification, move a workspace between laptop and ultrawide with two through five columns. Include joined rows, partial previews and fullscreen. Check the first reveal of hidden workspaces after reconnect. Calculate destination geometry before presentation. Compare first movement and settling time against the companion in both directions. Immediately resize or transfer again and check for snap-back, overlaps and lost focus.

### P2 — Restore padding after edge-to-edge fullscreen

Enter and exit fullscreen repeatedly on an ultrawide. The upper and lower gaps can remain missing. Compare against `toggle_fullscreen_within_gaps`, which currently restores consistent gaps. Verify incoming tiled windows exit fullscreen with either follow mode, floating panels stay exempt and unplugging preserves the correct foreground window.

### P2 — Retire remaining companion commands

Move display focus, Scrolling/Stack switching and per-display gaps into Rift. Verify each binding and gap on both screens. Before dropping startup subscriptions, decide whether stock Rift still needs the adaptive sizing fallback.

### P3 — Investigate accordion corners

Focus the last of three windows with different corner radii. A fully covered window can peek through the opposite corner. Try insetting only fully covered windows. Preserve both neighbour previews and skip the change if it introduces visible hitches or a meaningful regression in median or p95 focus latency.

### P3 — Explore smoother motion and centering

Measure rendered frames during opening, focus, reorder and interrupted movement separately. Preserve responsive input and independent scrolling animation. Separately test optional centering with adjacent 75% columns, clamping at the edges to avoid empty space.

### Implemented behaviour to preserve

- Adaptive widths, manual resizing, balancing, presets and a 2% overflow preview.
- Stack Accordion in both orientations, native joins and splits, and Accordion within a joined column. Preserve row order, widths and focus.
- Native fullscreen within gaps and tiled arrival handling. Keep menu bar exceptions narrow. Gitify is the known case.

### Adaptive Scrolling and manual resizing

The display rule sets the initial and balanced widths. Grow, Shrink and preset widths act on the focused column, including all its joined rows. Grow can push adjacent columns off screen even when only two columns are open. Shrink first reveals more of the strip. If the strip would become narrower than the usable display, the other columns expand proportionally within their limits. The selected column keeps any space they cannot take. A single expanded column stays full width.

For example, start with three equal columns on an ultrawide and set the first two to 50% each. The third retains its width and can be reached by scrolling or focusing it. When another column would overflow, two half presets share the configured preview. With a 2% preview, each half occupies 49% including its share of gaps. In Niri focus mode, returning to this preset reveals the nearest matching pair. Two columns by themselves and an exact 25/50/25 split keep the full 50%. Use Balance to restore the display defaults and their configured overflow preview.

For each change compare identical optimized builds with the feature off and on. Only run one window manager at a time. Isolate settings and state before any live trial. Repeat monitor attach and detach with P hidden and visible, two through five columns, and alternating focus. Track first correct rendered frame, final geometry, median and p95 delay, overlaps, snap-backs and focus errors. Check app redraw separately from requested frames. Record failed trials. Test animations separately. Keep the companion available for rollback and disable only the part under comparison.


## Transfer observations on the official 0.9.4 build

With the companion active, move three temporary windows in Scrolling with the middle window focused. Time from invoking the move to the last observed frame change, five transfers each way. Earlier 0.9.2 runs settled at medians of 55 ms to the ultrawide and 113 ms to the laptop. The 0.9.4 trial measured 60 and 132 ms respectively. The companion and preview settings changed in between, so avoid attributing the difference to Rift alone.

A second 0.9.4 run sampled all frames together. Three of five returns to the laptop briefly showed two windows at the same x position. All ten transfers retained focus. This measures window geometry. Reproduce in stock Rift without the companion before opening an issue. Physical monitor removal with a hidden workspace remains a separate test.
