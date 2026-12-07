# design-system

`tokens.toml` is the single source of truth for the look of the desktop and its apps.

    python3 tokens.py        # writes dist/theme.css (Tailwind v4 @theme)

- **React/Tailwind apps:** `@import "tailwindcss"; @import "<path>/dist/theme.css";` then use `bg-surface`, `text-text-muted`, `rounded-menu`, …
- **Desktop (waybar, kitty, fuzzel, mako, Hyprland):** `~/system` runs `ui-build`, which imports `tokens.load_vars()` from here.

Edit `tokens.toml`, then run `ui-build` (desktop) and `python3 tokens.py` (apps). Commit `dist/theme.css`.

## Themes (system-wide)
`themes/<name>.toml` override colours from `tokens.toml` (the default theme, `mono`). The active theme is one word in
`~/.config/ui/theme`, set with `ui-theme <name>` (in `~/system`), which regenerates the desktop. Web apps get every
theme in `dist/theme.css` (`:root[data-theme="nord"] {…}`) and follow the active one with
`followSystemTheme(getName)` from `@chris/tokens/runtime`.
