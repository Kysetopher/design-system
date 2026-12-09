#!/usr/bin/env python3
"""design-system: shared design tokens.

tokens.toml is the single source of truth. This module:
  - load_vars()   -> flat dict for string.Template files ($color_surface, $hl_color_x, ...)
  - theme_css()   -> a Tailwind v4 @theme block (written to dist/theme.css by `python tokens.py`)
Consumers: the desktop (~/system `ui-build`) and the React/Tailwind apps.
"""
import os
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS = os.path.join(HERE, "tokens.toml")


DEFAULT_THEME = "mono"  # = tokens.toml as written
THEMES_DIR = os.path.join(HERE, "themes")
# The system-wide choice: one word, written by `ui-theme`. UI_THEME overrides it (testing).
THEME_FILE = os.path.expanduser("~/.config/ui/theme")


def list_themes():
    names = sorted(f[:-5] for f in os.listdir(THEMES_DIR) if f.endswith(".toml"))
    return [DEFAULT_THEME] + names


def active_theme():
    name = os.environ.get("UI_THEME")
    if not name and os.path.exists(THEME_FILE):
        name = open(THEME_FILE).read().strip()
    return name if name in list_themes() else DEFAULT_THEME


def load_tokens(theme=None):
    """tokens.toml, with the theme's overrides merged in (None = the active system theme)."""
    theme = theme or active_theme()
    with open(TOKENS, "rb") as f:
        tokens = tomllib.load(f)
    if theme != DEFAULT_THEME:
        with open(os.path.join(THEMES_DIR, f"{theme}.toml"), "rb") as f:
            for section, values in tomllib.load(f).items():
                tokens.setdefault(section, {}).update(values)
    return tokens


def load_vars(theme=None):
    v = {}
    for section, values in load_tokens(theme).items():
        for key, value in values.items():
            name = f"{section}_{key}"
            v[name] = str(value)
            if section == "color":
                hexv = value.lstrip("#").lower()
                if len(hexv) == 6:
                    hexv += "ff"
                v[f"hl_{name}"] = f"rgba({hexv})"
                v[f"fz_{name}"] = hexv
    v["layout_notify_icon"] = str(int(v["layout_notify_image_w"]) + int(v["layout_notify_gutter"]))
    return v


def color_vars(t):
    """Every colour custom property for one theme: base, semantic aliases, status."""
    kebab = lambda s: s.replace("_", "-")
    out = [(f"--color-{kebab(k)}", val) for k, val in t["color"].items()]
    out += [(f"--color-{kebab(k)}", t["color"][ref]) for k, ref in t["semantic"].items()]
    # A theme may bring its own accent: `brand` (+ `brand_text` on top of it) becomes --color-primary. Without it primary is the text colour (monochrome).
    c = t["color"]
    out += [("--color-primary", c.get("brand", c["text"])), ("--color-primary-foreground", c.get("brand_text", c["desktop"]))]
    out += [(f"--color-{kebab(k)}", val) for k, val in t["status"].items()]
    # Chart ramp: five steps from text towards the background, so charts stay monochrome in every theme.
    # A theme may give its own series hues with a [chart] table (c1..c5).
    ch = t.get("chart", {})
    out += [(f"--color-chart-{i}", ch.get(f"c{i}") or f"color-mix(in srgb, var(--color-text) {p}%, var(--color-desktop))") for i, p in enumerate((90, 68, 50, 36, 24), 1)]
    return list(dict(out).items())


def is_light(hexv):
    h = hexv.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0.299 * r + 0.587 * g + 0.114 * b) > 140


def theme_css():
    """Tailwind v4 theme: the default theme in @theme, plus one :root[data-theme=...] block per other theme."""
    t = load_tokens(DEFAULT_THEME)
    lines = ["@theme {"]
    lines += [f"  {k}: {v};" for k, v in color_vars(t)]
    f, lay, tabs = t["font"], t["layout"], t["tabs"]
    r = lay["control_radius"]
    for k, px in t["type"].items():
        lines += [f"  --text-{k}: {px}px;", f"  --text-{k}--line-height: 1.5;"]
    lines += [
        f"  --radius-sm: {r}px;",
        f"  --radius-md: {r}px;",
        f"  --radius-lg: {r}px;",
        f"  --radius-xl: {r}px;",
        f'  --font-sans: "{f["ui"]}", ui-sans-serif, system-ui, sans-serif;',
        f'  --font-mono: "{f["mono"]}", ui-monospace, monospace;',
        f'  --font-icons: "{f["icons"]}";',
        f"  --text-tab: {f['size_tab']}px;",
        f"  --text-menu: {f['size_menu']}px;",
        f"  --text-bar: {f['size_bar']}px;",
        f"  --spacing-icon: {t['icon']['size']}px;",
        f"  --spacing-icon-sm: {t['icon']['size_sm']}px;",
        f"  --icon-stroke: {t['icon']['stroke']};",
        f"  --radius-window: {lay['window_radius']}px;",
        f"  --radius-menu: {lay['menu_radius']}px;",
        f"  --radius-tab: {tabs['radius']}px;",
        f"  --spacing-bar: {lay['bar_height']}px;",
        f"  --spacing-tab: {lay['tab_height']}px;",
        f"  --border-width-window: {lay['border']}px;",
        "}",
    ]
    for name in list_themes()[1:]:
        lines += ["", f':root[data-theme="{name}"] {{']
        if is_light(load_tokens(name)["color"]["desktop"]):
            lines.append("  color-scheme: light;")
        lines += [f"  {k}: {v};" for k, v in color_vars(load_tokens(name))]
        lines.append("}")
    return "\n".join(lines) + "\n"


def scale_css():
    """Type scale, icon sizes and status colours only (no palette, radii or fonts): for apps that keep their own colour theme."""
    t = load_tokens(DEFAULT_THEME)
    lines = ["@theme {"]
    # status colours only (good/warn/bad/info): apps with their own palette have no names for these
    lines += [f"  --color-{k}: {t['status'][k]};" for k in ("good", "warn", "bad", "info")]
    for k, px in t["type"].items():
        lines += [f"  --text-{k}: {px}px;", f"  --text-{k}--line-height: 1.5;"]
    lines += [
        f"  --spacing-icon: {t['icon']['size']}px;",
        f"  --spacing-icon-sm: {t['icon']['size_sm']}px;",
        f"  --icon-stroke: {t['icon']['stroke']};",
        "}",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
    for name, css in (("theme.css", theme_css()), ("scale.css", scale_css())):
        out = os.path.join(HERE, "dist", name)
        with open(out, "w") as fh:
            fh.write("/* GENERATED by tokens.py from tokens.toml — do not edit */\n" + css)
        print(f"wrote {out}")
