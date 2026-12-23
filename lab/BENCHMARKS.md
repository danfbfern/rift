# Rift Lab performance history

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
