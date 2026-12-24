# Layout controls

Lab overlays sibling `lab.toml` on `config.toml`. Tables merge recursively. Arrays and individual values replace the base. Settings saves target the base. Other config filenames load alone.

## Focus and stacks

In `[settings.layout]`, enable `focus_include_floating` to reach panels after tiles. Leave `focus_wrap` off to stop at the ends. Up and Down keep row navigation. `focus_lock_fullscreen` guards Scrolling until fullscreen ends.

In `[settings.layout.stack]`, set `style = "accordion"` to preview immediate neighbours. Cascade remains the default. Use `toggle_column_accordion` in a joined scrolling column to alternate between split rows and previews.

## Scrolling widths

The display rule sets the initial and balanced widths. Grow, Shrink and preset widths act on the focused column, including all its joined rows. Grow can push adjacent columns off screen even when only two columns are open. Shrink first reveals more of the strip. If the strip would become narrower than the usable display, the other columns expand proportionally within their limits. The selected column keeps any space they cannot take. A single expanded column stays full width.

For example, start with three equal columns on an ultrawide and set the first two to 50% each. The third retains its width and can be reached by scrolling or focusing it. When another column would overflow, two half presets share the configured preview. With a 2% preview, each half occupies 49% including its share of gaps. In Niri focus mode, returning to this preset reveals the nearest matching pair. Two columns by themselves and an exact 25/50/25 split keep the full 50%. Use Balance to restore the display defaults and their configured overflow preview.
