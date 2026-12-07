# design-system

`tokens.toml` is the single source of truth for the look of the desktop and its apps.

    python3 tokens.py        # writes dist/theme.css (Tailwind v4 @theme)

- **React/Tailwind apps:** `@import "tailwindcss"; @import "<path>/dist/theme.css";` then use `bg-surface`, `text-text-muted`, `rounded-menu`, …
- **Desktop (waybar, kitty, fuzzel, mako, Hyprland):** `~/system` runs `ui-build`, which imports `tokens.load_vars()` from here.

Edit `tokens.toml`, then run `ui-build` (desktop) and `python3 tokens.py` (apps). Commit `dist/theme.css`.
