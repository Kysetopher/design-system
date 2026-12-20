# design-system

`tokens.toml` is the single source of truth for the look of the desktop and its apps.

    python3 tokens.py        # writes dist/theme.css (Tailwind v4 @theme)

- **React/Tailwind apps:** `@import "tailwindcss"; @import "<path>/dist/theme.css";` then use `bg-surface`, `text-text-muted`, `rounded-menu`, …
- **Desktop (waybar, kitty, fuzzel, mako, Hyprland):** `~/system` runs `ui-build`, which imports `tokens.load_vars()` from here.

Edit `tokens.toml`, then run `ui-build` (desktop) and `python3 tokens.py` (apps). Commit `dist/theme.css`.

## Text greys: which to use
- `text` / `foreground`: the main text.
- `text_muted` / `muted-foreground`: **secondary text**: labels, hints, metadata (sizes, dates, counts), idle icons.
  Apps use the shadcn name, `text-muted-foreground`.
- `text_dim`: **inactive or unavailable**: inactive tabs and workspaces, a toggle that is off, a disabled option,
  a placeholder, an unchanged value next to changed ones; and de-emphasised code (comments, `null`).
  Never for ordinary secondary text.

## Hover, pressed, selection: how strong
Measured as contrast against `surface` (WCAG ratio), in every theme:
- `hover`: visible but quiet, **1.15–1.5**.
- `pressed`: a step beyond hover, **≥ hover + 0.1** (at most 2.0).
- `selection`: clearly stronger than hover, **≥ hover + 0.15**, with `text` on it at **≥ 4.5**.
A theme that misses one is shaded towards its own tint (or the text colour) until it fits.

## Terminal colours
The terminal's 16 ANSI colours (kitty `color0..15`; `ls`, `git diff`, htop, Claude Code's ANSI themes) come from
`tokens.py terminal_palette`: a theme's `[terminal]` table (`c0..c15`) if it has one (mono: greys with muted red,
green and yellow; dracula, nord, tokyo-night and catppuccin: their official palettes), otherwise derived from the
theme: red/green/yellow/blue are its status colours, magenta and cyan blends of them, the greys its text colours,
every hue nudged to 4.5:1 on `surface`. A `[terminal]` table is never inherited from mono.

## Themes (system-wide)
`themes/<name>.toml` override colours from `tokens.toml` (the default theme, `mono`). The active theme is one word in
`~/.config/ui/theme`, set with `ui-theme <name>` (in `~/system`), which regenerates the desktop. Web apps get every
theme in `dist/theme.css` (`:root[data-theme="nord"] {…}`) and follow the active one with
`followSystemTheme(getName)` from `@chris/tokens/runtime`.

## Updating the apps
The apps pin this repo **by commit**: `"@chris/tokens": "https://github.com/Kysetopher/design-system/archive/<commit>.tar.gz"`.
After pushing a change: put the new commit in each app's package.json, `npm install`, commit, then refresh the app's
Nix `npmDeps.hash` (`~/system/nixos/pkgs/<app>`; the failed build prints it) and `sudo nixos-rebuild switch`.
`npm update` does not move a pinned tarball. Keep this repo **public**: Nix fetches the tarball without credentials.

## Licence

MIT, see [LICENSE](LICENSE).
