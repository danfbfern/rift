# Historical comparisons

### Focus results on Lab ff7a2d2

Two complete runs yielded 120 timed transitions per path. Median shortcut-to-focus latency fell from 30.70 ms through riftx to 20.99 ms natively. The corresponding p95 values were 38.25 and 24.64 ms. Tile-to-tile, tile-to-panel in either direction and panel-to-panel each contributed 40 observations per path. Both runs passed non-wrapping edge checks, return to each joined row and the fullscreen guard.

## Transfer baseline

Use two displays of different widths and an empty Scrolling workspace. Leave focus alone during measurement. The test creates three temporary resizable windows and focuses the middle one before each move. It samples WindowServer bounds together for at least 650 ms, reports the last observed geometry change, transient and final overlap, missed samples and focus retention. It closes the test windows and reselects the previous active workspaces. Save stdout outside the repo to compare runs. The small default sample gives a rough median and a p95 equal to the slowest sample. Current runs include CLI startup and sampling overhead. The historical results below used the companion. They do not measure rendered content or physical hotplug.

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

## Transfer observations on the official 0.9.4 build

With the companion active, move three temporary windows in Scrolling with the middle window focused. Time from invoking the move to the last observed frame change, five transfers each way. Earlier 0.9.2 runs settled at medians of 55 ms to the ultrawide and 113 ms to the laptop. The 0.9.4 trial measured 60 and 132 ms respectively. The companion and preview settings changed in between, so avoid attributing the difference to Rift alone.

A second 0.9.4 run sampled all frames together. Three of five returns to the laptop briefly showed two windows at the same x position. All ten transfers retained focus. This measures window geometry. Reproduce in stock Rift without the companion before opening an issue. Physical monitor removal with a hidden workspace remains a separate test.
