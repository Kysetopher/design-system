# Icons

Our own icon set: **flat, filled, simple** (no outlines), 24 × 24 grid, `currentColor`.
Dimmed parts (inactive levels) use `--ico-dim` opacity; cut-outs are SVG masks.

## Bar icons (`bar/`)
One SVG per icon; its status is the `data-state` attribute on the `<svg>`, and `bar/icons.css` animates
between states (transitions) and within them (loops). Inline the SVG (not `<img>`) so CSS reaches it; give
mask/clip ids a unique suffix per copy.

| Icon | States |
|---|---|
| start | closed · open |
| claude | idle · thinking · waiting |
| mic | idle · recording · transcribing |
| terminal | idle · busy |
| sidebar | open · hidden · none |
| volume | muted · on · max — level as CSS var `--lvl` (0…1): the fan fills outward; at max a wave pulses through it (+ class `playing`) |
| bluetooth | off · on · scanning · connected |
| wifi | offline · s0 · s1 · s2 · s3 · s4 · connecting |
| wired | down · up |
| record | idle · starting · recording · paused — disc → stop square, a ring ripples out while recording (OBS) |
| pause | recording · paused — pause bars ⇄ play triangle (only shown while recording) |
| power | idle (hover: the stem presses) |

## Menu icons (`menu/`)
Row icons for our drop-down menus (`ui-menu` flag `svg=NAME`; the menu app inlines `menu/NAME.svg` and `menu/icons.css`).
Same family as the bar icons (a solid disc with the symbol cut out, `currentColor`). No states: each plays a short
animation while its row is highlighted (`.row.hot`, pointer or keyboard), showing what the row will do.

| Icon | Highlighted |
|---|---|
| logout | the arrow steps out of the door and back |
| restart | the circular arrow turns once |
| poweroff | the stem presses in (as the bar's power icon on hover) |

Preview: `python3 icons/preview.py [theme]` → `icons/preview.html` (every state + a live column cycling them).
Reduced motion is honoured (`prefers-reduced-motion`).
