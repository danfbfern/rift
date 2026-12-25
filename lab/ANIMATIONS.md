# Animation baseline for #21

Keep general animation off and scrolling animation on for now. Enabling general animation added substantial fullscreen motion without improving keyboard response consistently. Reordering already animates in both modes. Its slow final approach is worth testing separately.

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
