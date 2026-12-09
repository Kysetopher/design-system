# Cursors

Our cursor themes, same family as `icons/`: flat, filled, simple. The default is just an arrowhead (no tail).
Two variants, picked per theme by `ui-build` (`~/system/home/config/ui/build.py`, `cursor_theme()`):
**plain-light** (light fill, dark rim) on dark themes, **plain-dark** on light themes.

23 cursors (+ all the CSS / X11 alias names): default, pointer (arrow + dot), text, vertical-text, crosshair,
cell, move, grab, grabbing, not-allowed, copy, alias, help, zoom-in, zoom-out, ew/ns/nwse/nesw-resize,
col/row-resize, wait (spinning C, 8 frames), progress (arrow + small spinner).

Build + install (hyprcursor SVG theme for Hyprland, XCursor PNGs for apps that draw their own):

    nix-shell -p hyprcursor xorg.xcursorgen imagemagick --run "python3 cursors/build.py --install"

→ `~/.local/share/icons/plain-{dark,light}`. Live switch: `hyprctl setcursor plain-light 24`.
Edit shapes in `build.py` (32-unit grid; hotspot per cursor).
