# Rift Lab performance history

Build IDs below refer to the original measured binaries before history consolidation.

See the [animation comparison](ANIMATIONS.md) for action timings with general animation off and on.

## Native display transfers

On 6bf0614, temporary shortcuts alternated between the companion and native next-display command. Three test windows, middle focused, 10 transfers per cell. WindowServer geometry sampled roughly every 4 ms for 650 ms. Times in ms, companion → native.

| Destination | Median first change | Median last change | p95 last change |
| --- | --- | --- | --- |
| Built-in | 74.5 → 52.5 | 95.0 → 75.8 | 113.5 → 94.7 |
| Ultrawide | 77.6 → 68.5 | 82.7 → 70.4 | 92.3 → 81.1 |

All 40 finished with correct 2/4 pt gaps and focus. One transient native overlap sample on the built-in panel. Geometry cannot confirm visible frames. With 10 samples p95 is the maximum.

Separate CLI checks include process startup and showed similar three-column timings. Two, four and five columns also passed final visible overlap checks. Earlier runs with an empty workspace opposite were interrupted on both paths when command focus changed. Those runs are excluded and the cause remains open.

## Fullscreen and workspace arrivals

Use two temporary AppKit windows on an 1800-point display and three on a 3440-point display. Focus the last window and alternate fullscreen and restore 12 times. Sample WindowServer bounds from command launch for 670 ms per action. Compare the last change with the initial tiled rectangles. Keep scrolling animation enabled and general animation disabled. After the cycles, enter fullscreen again and move a tile from a different workspace with follow enabled.

| Display | Command | Median enter ms | Median exit ms | Exact restores |
| --- | --- | ---: | ---: | ---: |
| Built-in | Companion edge to edge | 510.9 | 40.5 | 12/12 |
| Built-in | Native within gaps | 28.3 | 25.0 | 12/12 |
| Ultrawide | Companion edge to edge | 517.5 | 32.7 | 0/12 |
| Ultrawide | Native within gaps | 34.7 | 27.3 | 12/12 |

The original fullscreen tile still covered the workspace after arrival on both displays. The preview restored ordinary columns in both cases. Both local previews included the half-width, grouping and accordion changes.

Controls on the ultrawide isolated two effects. Before the fix, direct native fullscreen within gaps restored 4/4 times but still overlapped after a move. Its median enter and exit were 233.5 and 235.3 ms. After the fix, native edge-to-edge settled in 26.4 and 28.1 ms but still lost 8 points above and below on all six exits. Keeping gaps avoids the height issue. Faster settling includes skipping animation and does not measure rendered smoothness or keyboard latency.

## How to compare builds

Use an optimized signed build and one manager at a time. Leave M empty on the 1800-point built-in screen and 3 empty on the 3440-point display. Keep both in Scrolling and leave focus alone. Run after compilation finishes. Use the same gaps, presets, display arrangement and apps for the two implementations being compared. Record any differences and keep older results.

Run these from the Lab checkout. The resize benchmark uses disposable windows, two on M and three on 3. It tests the second window. The transfer test moves a workspace containing three test windows with the middle one focused.

```sh
rift-lab version
rift-lab benchmark-resize native --rounds 10 > target/resize.log
rift-lab benchmark --pairs 10 > target/transfers.log
rift-lab benchmark-focus
python3 lab/summarize.py target/resize.log target/transfers.log
```

For stock measurements start Homebrew without the companion startup command or existing subscriptions. Select `stock` for resize and add `--stock` for direct transfers. For the historical resize path use `companion` on Lab 4edf2d9 with the helper from dotfiles 1638a2a. For adaptive transfer comparisons use the existing width study below. Never switch managers while sampling. Confirm the original workspaces and focus after interruption.

For every migration append a row or section with both revisions. Rerun affected commands, the transfer and focus checks, and compare geometry, delays, temporary overlap, final overlap and focus. Track representative tasks separately. An overall improvement needs an explicit workload mix. Avoid adding percentages from different tasks.

## Measurement boundaries

Timing starts before spawning rift-cli or riftx and ends at the last observed WindowServer geometry change. These measurements include process launch, IPC and sampling overhead. They exclude app content rendering. Native keyboard bindings skip the CLI launch. Overlap means a sampled intersection greater than one point and can be shorter than a screen refresh. No change has no measured latency. A fast command with different final geometry cannot substitute for a successful operation.

Stock Homebrew 0.9.4 used the shared 50% default, 25/50/75 presets and 8-point gaps without the helper. Lab had the helper's 4-point built-in gaps, 8-point external gaps and adaptive widths. Stock uses independent columns, including three half-width columns on the ultrawide. Stock Balance left preset widths unchanged. Stock grow and shrink have ten observations each per display. Only one stock preset and balance were tested per display, at the end, because balance cannot restore the starting state.

## Focus and automatic widths

The original keyboard-to-foreground focus study on ff7a2d2 measured 120 transitions per path. Median latency fell from 30.70 ms to 20.99 ms and p95 from 38.25 to 24.64 ms. Stock does not traverse the same mixed set of panels and tiles. Keep this study separate from geometry timings.

The automatic width study compared ten transfers per direction before and after 4edf2d9. Stock was measured later in a separate session. A first stock run stopped after nine completed pairs when the workspace changed (59.7 ms built-in, 53.8 ms external). The complete ten-pair repeat below ran during a release compilation, so treat its timings as approximate. Its ultrawide frames measured 1708, 1708 and 923 points instead of three equal 1136-point columns. The stock figures are context only.

| Transfer destination | Stock direct | Companion widths | Native widths | Native widths and resizing |
| --- | ---: | ---: | ---: | ---: |
| MacBook | 52.6 | 190.0 | 69.7 | 55.9 |
| Ultrawide | 48.5 | 63.8 | 55.3 | 50.8 |

## Native resize migration

Lab 4edf2d9 used the companion for manual resizing. On b899ff5 the first native version animated Balance, giving medians of 394.3 and 347.2 ms. Commit 3224cb9 moved scrolling Balance onto the resize presentation path. The final test used 7541dfa. Each Lab cell below covers ten observations in milliseconds. Use the exact same sequence on future runs.

| Screen | Operation | Stock median | Companion median | Native median | Native p95 | Brief overlap, companion → native |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MacBook | grow | 22.9 | 81.2 | 28.6 | 37.5 | 8 → 7 |
| MacBook | shrink | 25.9 | 79.1 | 29.9 | 34.2 | 2 → 6 |
| MacBook | preset | Single sample | 78.9 | 29.6 | 33.4 | 7 → 4 |
| MacBook | balance | No change | 81.7 | 28.2 | 34.3 | 2 → 7 |
| Ultrawide | grow | 27.1 | 115.3 | 31.9 | 41.8 | 10 → 8 |
| Ultrawide | shrink | 25.3 | 115.1 | 30.7 | 40.8 | 10 → 9 |
| Ultrawide | preset | Single sample | 117.2 | 32.4 | 39.5 | 9 → 7 |
| Ultrawide | balance | No change | 116.7 | 31.5 | 38.9 | 10 → 8 |

All 80 final actions matched the companion widths and retained focus. No final overlap was observed. Stock preset took 36.7 ms on the MacBook and 21.2 ms on the ultrawide in single trials.

Across the same 80-command workload the median fell from 101.1 to 30.25 ms. Transient intersections occurred in 58 companion and 56 native trials. MacBook samples increased from 19 to 24 and ultrawide samples fell from 39 to 32. The measurements support lower latency. They do not establish smoother rendering. For grow and shrink alone, the stock, companion and native medians were 25.6, 101.1 and 30.2 ms across 40 trials per path.

The final build's transfers had two transient intersections on the MacBook and zero on the ultrawide. All 20 retained focus with equal column widths and no final overlap. Stock had nine and eight transient intersections respectively. Transfer times can vary independently of the resize implementation. The focus check passed 60 transitions with 20.75 ms median and 24.43 ms p95, including separate checks for joined rows and fullscreen.

## Stack style comparison

Run `rift-lab benchmark-stack` with Lab running, an empty Scrolling M, 20 pt stack offset and permission to post keyboard events. The test restores the runtime style, workspace layout and active workspaces. It uses five independent resizable windows and four round trips per case. Each shortcut is timed from event posting to the target app becoming frontmost. WindowServer bounds are checked separately after settling. Neither measurement times rendered pixels.

| Axis | Style | Transitions | Median ms | p95 ms | Focused span, pt |
|---|---|---:|---:|---:|---:|
| Horizontal | Cascade | 32 | 23.65 | 29.93 | 1712 |
| Horizontal | Accordion | 32 | 25.68 | 31.91 | 1752 middle, 1772 edge |
| Vertical | Cascade | 32 | 21.42 | 29.63 | 1041 |
| Vertical | Accordion | 32 | 24.68 | 32.17 | 1081 middle, 1101 edge |

Lab fadafe6 on the built-in display passed all 128 checks. Cascade showed all four offsets. Accordion exposed only the immediate neighbours. The extra space came with slightly higher measured focus latency in this run.

A second run with explicit modifier release on key-up passed another 128 checks. Horizontal Cascade and Accordion medians were 21.32 and 23.60 ms. Vertical medians were 20.97 and 24.33 ms. The benchmark temporarily comments out the standard Accordion override in ~/.config/rift/lab.toml because it takes precedence over runtime edits. It restores the original file on exit. Avoid concurrent edits during the run.

## Resize ordering experiment after Accordion

Compared the signed fadafe6 build with the same engine plus a local change to dispatch shrink-only batches ahead of batches containing growth, and shrink before growth inside an app. Both ran `rift-lab benchmark-resize native --rounds 10`. Each display had 40 actions split evenly between grow, shrink, preset and balance.

| Display and build | Median ms | p95 ms | Intersections | Mean peak overlap pt | Extra gaps >1 pt |
|---|---:|---:|---:|---:|---:|
| MacBook control | 28.9 | 35.3 | 20 | 105.8 | 2 |
| MacBook shrink first | 29.6 | 36.1 | 25 | 170.4 | 1 |
| Ultrawide control | 31.05 | 37.5 | 37 | 167.2 | 24 |
| Ultrawide shrink first | 31.35 | 39.0 | 26 | 110.7 | 20 |

The mean includes zero for trials with no overlap. Extra gaps are relative to the initial spacing. All 160 actions retained focus and had no final intersection. All balance operations restored the initial widths. Across both displays the median rose from 29.3 to 30.5 ms. The change was discarded because the MacBook regressed. Dispatch order cannot ensure completion order across applications. These are sampled WindowServer bounds and do not measure displayed frames. A future trial should measure time spent overlapping and compare rendered frames before introducing any waits.

## Independent scrolling widths

Compared signed release builds 2300157 (same tree as deef433) and 93e8482. Used the native resize benchmark with empty workspace N on the 1800-point laptop and 3 on the 3440-point ultrawide. Run the following from the Lab checkout once per build after compilation finishes.

```sh
PYTHONPATH=lab python3 -B -c 'from resize_benchmark import measure; measure("native","N",2,10); measure("native","3",3,10)'
```

Ten cycles of Grow, Shrink, next preset and Balance per screen, targeting the second column. Timings in milliseconds run from dispatch to last sampled WindowServer bounds change. The two versions intentionally produce different widths. The older build ran first. Small differences can reflect scheduling and sampling noise.

| Workload | Previous median | Independent median | Previous p95 | Independent p95 |
| --- | ---: | ---: | ---: | ---: |
| Laptop, two columns | 27.95 | 27.55 | 32.6 | 33.5 |
| Ultrawide, three columns | 30.25 | 28.55 | 37.7 | 33.9 |
| Grow | 29.55 | 29.70 | 33.5 | 33.5 |
| Shrink | 29.35 | 25.55 | 34.7 | 33.4 |
| Preset | 28.30 | 27.80 | 33.9 | 31.5 |
| Balance | 28.55 | 27.85 | 35.4 | 33.9 |
| All 80 actions | 29.20 | 27.80 | 35.4 | 33.9 |

Both runs retained focus, ended with zero overlaps and restored default widths on all 20 Balance commands. Temporary intersections occurred in 48 versus 25 actions. Temporary excess gaps above one point occurred in 24 actions on each build. These samples do not establish which intermediate frames appeared on screen.

On the ultrawide, W changed three 1136-point columns to 1136, 1708 and 1136 points. The previous build shrank both peers to 850 points. On the laptop, Grow preserved the first column at 894 points while expanding the second to 984.

## Half-width preview

Compared 93e8482 and 0e1db83 on the 1800-point built-in screen using temporary windows and the same WindowServer sampling method. With three columns, start with the first on the half preset and the second on the quarter preset. Cycle the second column through half, three quarters and one quarter six times. With two balanced windows, cycle the second through three quarters, one quarter and half three times.

| Columns | Actions per build | Median ms before → after | Slowest ms before → after | Actions with transient overlap before → after |
| --- | ---: | ---: | ---: | ---: |
| 3 | 18 | 28.9 → 28.0 | 39.3 → 47.3 | 6 → 9 |
| 2 | 9 | 26.7 → 31.2 | 43.5 → 39.5 | 2 → 4 |

All six returns to half showed two 876-point windows and a 36-point preview. With two columns the half preset stayed at 894 points. Both builds retained focus and had zero final overlaps. The sample is small and returning to half now also realigns the viewport. Test the ultrawide physically when connected. Automated layout tests covered 3440 points.

## Display focus and layout toggle

Alternating keyboard shortcuts on the same release build with temporary windows on both displays. Median ms for successful actions, companion → native.

| Action | Samples | Median |
| --- | --- | --- |
| Display focus, foreground app change | 20 → 20 | 32.9 → 22.5 |
| Enter Stack, last geometry change | 12 → 13 | 52.0 → 40.0 |
| Enter Scrolling, last geometry change | 9 → 13 | 441.4 → 434.9 |

Four companion toggle attempts produced no layout change across four runs, including one after swapping key assignments. Three runs stopped early. No native misses observed. Small samples and different sampling windows (550–800 ms) limit conclusions, especially for Scrolling. Empty-display transfer focus is a separate open investigation.
