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
# Personal colour edits per theme: [<theme>.color] / [<theme>.status] tables, written by `ui-theme set-color` (the settings app).
OVERRIDES_FILE = os.path.expanduser("~/.config/ui/theme-overrides.toml")


def list_themes():
    names = sorted(f[:-5] for f in os.listdir(THEMES_DIR) if f.endswith(".toml"))
    return [DEFAULT_THEME] + names


def active_theme():
    name = os.environ.get("UI_THEME")
    if not name and os.path.exists(THEME_FILE):
        name = open(THEME_FILE).read().strip()
    return name if name in list_themes() else DEFAULT_THEME


# Colours a person may edit: id -> (label, group). `color.*` and `status.*` are the sections of tokens.toml.
EDITABLE = {
    "color.desktop": ("Window background", "Surfaces"),
    "color.bar": ("Bar and menus", "Surfaces"),
    "color.surface": ("Window surface", "Surfaces"),
    "color.surface_dim": ("Dimmed surface", "Surfaces"),
    "color.hover": ("Hover", "Surfaces"),
    "color.pressed": ("Pressed", "Surfaces"),
    "color.selection": ("Selection", "Surfaces"),
    "color.border": ("Borders", "Lines"),
    "color.focus": ("Focus border", "Lines"),
    "color.handle": ("Resize handle", "Lines"),
    "color.text": ("Text", "Text"),
    "color.text_muted": ("Muted text", "Text"),
    "color.text_dim": ("Dim text", "Text"),
    "color.brand": ("Accent", "Accent"),
    "color.brand_text": ("Text on accent", "Accent"),
    "status.good": ("Good", "Status"),
    "status.warn": ("Warning", "Status"),
    "status.bad": ("Bad", "Status"),
    "status.info": ("Info", "Status"),
}


def load_overrides(theme=None):
    """Personal edits for one theme (None = the active one): {"color.surface": "#112233", ...}."""
    theme = theme or active_theme()
    try:
        with open(OVERRIDES_FILE, "rb") as f:
            data = tomllib.load(f).get(theme, {})
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        return {}
    return {f"{sec}.{k}": v for sec, vals in data.items() for k, v in vals.items() if f"{sec}.{k}" in EDITABLE}


def save_overrides(theme, edits):
    """Replace one theme's personal edits; other themes' are kept."""
    try:
        with open(OVERRIDES_FILE, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        data = {}
    tables = {}
    for key, val in edits.items():
        sec, k = key.split(".", 1)
        tables.setdefault(sec, {})[k] = val
    if tables:
        data[theme] = tables
    else:
        data.pop(theme, None)
    lines = ["# Personal colour edits per theme. Written by `ui-theme set-color` / the settings app; safe to edit."]
    for name in sorted(data):
        for sec in sorted(data[name]):
            lines += ["", f"[{name}.{sec}]"] + [f'{k} = "{v}"' for k, v in sorted(data[name][sec].items())]
    with open(OVERRIDES_FILE, "w") as f:
        f.write("\n".join(lines) + "\n")


def load_tokens(theme=None):
    """tokens.toml, with the theme's overrides merged in (None = the active system theme, plus the person's own edits to it)."""
    personal = theme is None
    theme = theme or active_theme()
    with open(TOKENS, "rb") as f:
        tokens = tomllib.load(f)
    if theme != DEFAULT_THEME:
        with open(os.path.join(THEMES_DIR, f"{theme}.toml"), "rb") as f:
            theme_data = tomllib.load(f)
            for section, values in theme_data.items():
                tokens.setdefault(section, {}).update(values)
        # The terminal palette is all or nothing: a theme without its own [terminal] gets one derived from its colours
        # (terminal_palette), never mono's greys.
        tokens["terminal"] = theme_data.get("terminal", {})
    if personal:
        for key, val in load_overrides(theme).items():
            sec, k = key.split(".", 1)
            tokens.setdefault(sec, {})[k] = val
    return tokens


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _hex(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in c)


def _lum(h):
    c = [x / 255 for x in _rgb(h)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _mix(a, b, t):
    A, B = _rgb(a), _rgb(b)
    return _hex([A[i] + (B[i] - A[i]) * t for i in range(3)])


def _readable(c, bg, toward, target=4.5):
    """`c` moved towards `toward` (the text colour) just far enough to reach `target` contrast on `bg`."""
    for i in range(41):
        x = _mix(c, toward, i / 40)
        if _contrast(x, bg) >= target:
            return x
    return toward


def terminal_palette(t):
    """The 16 ANSI colours (color0..color15) for one theme (kitty; docs: README → Terminal colours).
    A theme's [terminal] table (c0..c15) wins; anything it leaves out is derived from the theme: red, green, yellow and
    blue are its status colours (bad, good, warn, info), magenta and cyan are blends of those, the greys come from its
    text colours, and every hue is nudged until it reads (4.5:1) on the terminal background (surface)."""
    c, st = t["color"], t["status"]
    bg, fg = c["surface"], c["text"]
    light = _lum(bg) > _lum(fg)
    hue = {
        1: st["bad"], 2: st["good"], 3: st["warn"], 4: st["info"],
        5: _mix(st["bad"], st["info"], 0.5), 6: _mix(st["good"], st["info"], 0.5),
    }
    pal = {}
    for i, h in hue.items():
        base = _readable(h, bg, fg)
        pal[i] = base
        # bright: lighter on dark terminals, a little deeper on light ones, still readable
        pal[i + 8] = _readable(_mix(base, fg if not light else c["text"], 0.25 if not light else 0.15), bg, fg)
    if light:
        pal.update({0: fg, 8: c["text_muted"], 7: c["pressed"], 15: c["desktop"]})
    else:
        pal.update({0: c["pressed"], 8: c["text_dim"], 7: c["text_muted"], 15: fg})
    for k, v in t.get("terminal", {}).items():  # a theme's own palette
        if k.startswith("c") and k[1:].isdigit() and 0 <= int(k[1:]) <= 15:
            pal[int(k[1:])] = v
    return [pal[i] for i in range(16)]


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
    for i, col in enumerate(terminal_palette(load_tokens(theme))):
        v[f"term_c{i}"] = col
    return v


def color_vars(t):
    """Every colour custom property for one theme: base, semantic aliases, status."""
    kebab = lambda s: s.replace("_", "-")
    out = [(f"--color-{kebab(k)}", val) for k, val in t["color"].items()]
    # Aliases reference the base colours (var()), so editing a base colour at runtime carries through to every alias.
    out += [(f"--color-{kebab(k)}", f"var(--color-{kebab(ref)})") for k, ref in t["semantic"].items() if kebab(k) != kebab(ref)]
    # A theme may bring its own accent: `brand` (+ `brand_text` on top of it) becomes --color-primary. Without it primary is the text colour (monochrome).
    c = t["color"]
    out += [("--color-brand", c.get("brand", "var(--color-text)")), ("--color-brand-text", c.get("brand_text", "var(--color-desktop)"))]
    out += [("--color-primary", "var(--color-brand)"), ("--color-primary-foreground", "var(--color-brand-text)")]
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
        f"  --shadow-popup: {lay.get('popup_shadow', 'none')};",
        f"  --radius-tab: {tabs['radius']}px;",
        f"  --spacing-bar: {lay['bar_height']}px;",
        f"  --spacing-tab: {lay['tab_height']}px;",
        f"  --border-width-window: {lay['border']}px;",
        "}",
    ]
    for name in list_themes()[1:]:
        lines += ["", f':root[data-theme="{name}"] {{']
        t = load_tokens(name)
        tag = str(t.get("meta", {}).get("scheme", "")).lower()  # a theme's own dark/light tag wins
        if tag == "light" or (tag != "dark" and is_light(t["color"]["desktop"])):
            lines.append("  color-scheme: light;")
        lines += [f"  {k}: {v};" for k, v in color_vars(load_tokens(name))]
        lines.append("}")
    # glass apps (data-glass on <html>): the lower layers of the elevation ladder become translucent. Last, so it wins
    # over the per-theme blocks (same specificity); the colours still follow each theme through var().
    base = {"background": "desktop", "muted": "bar", "card": "surface-dim", "secondary": "surface"}
    lines += ["", ":root[data-glass] {"]
    for name, alpha in load_tokens(DEFAULT_THEME).get("glass", {}).items():
        if name in base:
            lines.append(f"  --color-{name}: color-mix(in srgb, var(--color-{base[name]}) {round(float(alpha) * 100)}%, transparent);")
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
