# Animation baseline for #21

General animation adds fullscreen motion. First response was similar with either setting. Keep scrolling animation enabled for panning and reordering. Scrolling grow and shrink use [immediate placement](../src/actor/reactor/events/command.rs) so adjacent tiles stay aligned.

## Measurements

Lab `eddc52c`, 180 ms spring, scrolling animation enabled throughout. Each cell compares general animation **off / on** in milliseconds. First response and settling times are medians unless marked p95. The small samples make most p95 values the slowest trial.

| Action | Trials per setting | First response | Within 10 pt | Last change | p95 last change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Enter fullscreen | 8 | 30 / 26 | 36 / 187 | 36 / 206 | 146 / 320 |
| Exit fullscreen | 8 | 29 / 30 | 29 / 522 | 29 / 806 | 37 / 928 |
| Reorder | 16 | 25 / 27 | 563 / 598 | 879 / 911 | 912 / 946 |
| Grow or shrink | 16 | 30 / 29 | 37 / 36 | 37 / 37 | 59 / 55 |
| Grow then shrink | 8 | 31 / 28 | 107 / 105 | 107 / 105 | 182 / 113 |
| Open a fourth app | 8 | 443 / 437 | 959 / 1011 | 1278 / 1334 | 1336 / 1450 |
| To MacBook | 8 | 16 / 35 | 88 / 86 | 104 / 105 | 194 / 138 |
| To ultrawide | 8 | 66 / 85 | 85 / 99 | 85 / 99 | 102 / 134 |
| Focus with pan | 12 | 51 / 52 | 251 / 249 | 382 / 386 | 404 / 406 |
| Focus in view | 24 | 41 / 38 | — | — | — |

During fullscreen exit the capture returned a median of 2 / 56 display samples through the last geometry change. These counts include repeated content and do not measure unique frames per second.

## Method and limits

- Run four blocks (off, on, on, off) on a 3440 pt ultrawide with three temporary AppKit windows. Focus the middle tile, toggle fullscreen within gaps, reorder left and back, grow and shrink, then reverse a grow after 65 ms. Open a fourth process, close it and transfer the workspace to the 1800 pt display and back. Opening includes launch time and measures the original three tiles.
- For focus, traverse four columns in both directions. Time the target rising to the front, then verify Rift’s focus. Only moves to an offscreen column require a pan.
- Time from CLI invocation to the first and last observed WindowServer frame changes. The 10 pt column excludes small final adjustments. A filtered display capture sampled the original three windows on the ultrawide. These timings describe geometry, not completion of app redraws or input blocking.
- The spring duration tunes motion. It does not impose a deadline. See [spring sampling](../src/actor/reactor/animation/transition.rs) and [fullscreen presentation](../src/actor/reactor/managers.rs).

## Shorter profiles with both animation settings enabled

Same build, three rounds per profile in varying order. Times in ms. The 90% mark is when the largest remaining coordinate or size error stays within 10% of its initial value.

| Profile | Fullscreen entry, first / 90% / last | Exit, first / 90% / last | Reorder 90% | Stack focus last |
| --- | ---: | ---: | ---: | ---: |
| Spring 180 | 24 / 115 / 331 | 26 / 210 / 844 | 286 | 170 |
| Spring 120 | 24 / 110 / 258 | 28 / 206 / 846 | 278 | 132 |
| Spring 90 | 28 / 94 / 235 | 23 / 170 / 800 | 276 | 108 |
| Ease-out cubic 150 | 28 / 120 / 260 | 27 / 181 / 806 | 282 | 149 |
| Ease-out cubic 120 | 31 / 90 / 221 | 31 / 183 / 819 | 291 | 118 |

Medians include six reorders and two stack focus changes per profile. Scrolling has a [separate horizontal spring](../src/actor/reactor/animation/viewport.rs). All 15 fullscreen reversals issued after about 90 ms returned to their starting frames. In one Spring 120 trial the width returned only after about 899 ms.

On two-window transfers back to the ultrawide, unequal tile heights appeared briefly in 3/8 runs with general animation on and 0/8 off. All reached the target geometry within 36 ms of the first short sample. Earlier three-window trials showed transient unequal heights with both settings. No persistent mismatch was reproduced.

## Visible motion on the ultrawide

Captured three AppKit windows at 30% resolution. Across eight entries per profile, the middle window first moved at 41 ms with Spring 90 and 43 ms with ease-out cubic 150. It reached 90% at 93 vs 127 ms. Cubic had a smaller largest step (40% vs 51% of net edge travel). Both exits reached 90% around 284 ms.

A local 75 ms cubic resize prototype failed to keep neighbours together. Across 36 single resizes per build, median first movement stayed around 35 ms, but the last geometry change rose from 29 to 547 ms and Rift CPU time from 1.8 to 19.2 ms.

## Resize decision

Use 150 ms ease-out cubic for general animation and keep direct grow/shrink. On the ultrawide, sharing a 75 ms viewport clock cut median settling to 63 ms, but exposed gaps in 11/24 single resizes versus 5/24 with direct resize.

On the MacBook, we also tried sending the covering window first. Each run used three AppKit windows, 15 grows, 15 shrinks and 15 reversals after 45 ms. Times are medians for single resizes. A gap means more than three background pixels between tiles in a half-scale capture.

| MacBook run | First visible change | Last geometry change | Rift CPU | Gaps, single | Gaps, reversal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Direct, initial | 41 ms | 28 ms | 1.4 ms | 5/30 | 0/15 |
| Shared viewport | 52 ms | 40 ms | 5.3 ms | 7/30 | 2/15 |
| Ordered viewport | 53 ms | 50 ms | 6.7 ms | 5/30 | 5/15 |
| Direct, repeat | 52 ms | 32 ms | 2.2 ms | 4/30 | 2/15 |

The first two runs overlapped compilation. All 60 reversals restored the starting frames. Ordering showed no consistent gap reduction and used more CPU. The resize prototypes remain local.
