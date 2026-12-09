#!/usr/bin/env python3
"""cursors/build.py — our cursor themes "plain-dark" / "plain-light": flat, filled, simple (same family as icons/).

    python3 cursors/build.py [--install]     (needs: magick, hyprcursor-util, xcursorgen — nix-shell -p …)

Draws every cursor as SVG (32-unit grid; dark fill with a thin light rim so it shows on any background),
then builds two themes from them:
  - hyprcursor (Hyprland draws it; SVG, sharp at any size; the busy cursors animate)
  - XCursor (PNG at 24/32/48/64, for apps that draw their own cursor: XWayland, some GTK/Electron)
--install copies them into ~/.local/share/icons/plain-{dark,light}. ui-build picks one per theme.
"""
import math, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# two variants: dark-filled (for light themes) and light-filled (for dark themes); ui-build picks one by theme
VARIANTS = {"plain-dark": ("#18181b", "#fafafa"), "plain-light": ("#fafafa", "#18181b")}
RIMW = 1.6
SIZES = [24, 32, 48, 64]

def svg(body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="32" height="32">'
            f'<defs>{defs}</defs><g fill="__FILL__" stroke="__RIM__" stroke-width="{RIMW}" stroke-linejoin="round" '
            f'paint-order="stroke">{body}</g></svg>')

# ---- shapes ----
ARROW = '<path d="M5 4L26.5 13.6 16 16.2 12.8 27z"/>'            # the arrowhead: no tail. tip = hotspot
def arrow_small(dx=0, dy=0, s=0.78):
    return f'<g transform="translate({dx} {dy}) scale({s})">{ARROW}</g>'

def badge(inner, cx=23.5, cy=23.5, r=6.2):
    # a solid disc at bottom-right with a knocked-out mark (mask), on top of the arrow
    mid = f"m{cx}{cy}".replace(".", "_")
    defs = (f'<mask id="{mid}" maskUnits="userSpaceOnUse"><rect width="32" height="32" fill="#fff"/>{inner}</mask>')
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" mask="url(#{mid})"/>', defs

def plus_mark(cx, cy, l=3.4, t=1.5):
    return (f'<rect x="{cx-l}" y="{cy-t/2}" width="{2*l}" height="{t}" rx="{t/2}" fill="#000" stroke="none"/>'
            f'<rect x="{cx-t/2}" y="{cy-l}" width="{t}" height="{2*l}" rx="{t/2}" fill="#000" stroke="none"/>')

def ring_c(cx, cy, r1, r2, start, sweep):
    # filled annular arc (the busy spinner)
    p = lambda r, a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    a0, a1 = start, start + sweep
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = p(r2, a0), p(r2, a1), p(r1, a1), p(r1, a0)
    large = 1 if sweep > 180 else 0
    return (f'<path d="M{x1:.2f} {y1:.2f}A{r2} {r2} 0 {large} 1 {x2:.2f} {y2:.2f}L{x3:.2f} {y3:.2f}'
            f'A{r1} {r1} 0 {large} 0 {x4:.2f} {y4:.2f}Z"/>')

def tri(cx, cy, ang, s=4.6):
    # small solid triangle pointing at `ang` degrees, centred at (cx, cy)
    pts = []
    for a in (0, 140, 220):
        t = math.radians(ang + a)
        pts.append(f"{cx + s * math.cos(t):.2f} {cy + s * math.sin(t):.2f}")
    return f'<path d="M{pts[0]}L{pts[1]} {pts[2]}z"/>'

def double_arrow(ang, bar=True):
    # resize: two triangles facing out + a bar between them, rotated to `ang`
    body = tri(16 + 9, 16, 0) + tri(16 - 9, 16, 180)
    if bar:
        body += '<rect x="10.5" y="14.6" width="11" height="2.8" rx="1.4"/>'
    return f'<g transform="rotate({ang} 16 16)">{body}</g>'

def split_resize(ang):
    # col/row resize: double arrow with a splitter (two thin bars) in the middle
    body = tri(16 + 10, 16, 0, 4.2) + tri(16 - 10, 16, 180, 4.2)
    body += '<rect x="13.3" y="8" width="2.2" height="16" rx="1.1"/><rect x="16.5" y="8" width="2.2" height="16" rx="1.1"/>'
    return f'<g transform="rotate({ang} 16 16)">{body}</g>'

CURSORS = {}   # name: (frames [(svg, ms)], hotspot (x, y) in the 32 grid, aliases)
def add(name, body, hot, aliases=(), defs="", frames=None):
    CURSORS[name] = (frames or [(svg(body, defs), 0)], hot, list(aliases))

add("default", ARROW, (5, 4), ["left_ptr", "arrow", "top_left_arrow", "context-menu", "dnd-none", "default"])
add("pointer", ARROW + '<circle cx="23" cy="24" r="3.6"/>', (5, 4),
    ["hand", "hand1", "hand2", "pointing_hand", "pointer"])
add("text", '<rect x="14.6" y="7" width="2.8" height="18" rx="1.2"/><rect x="11" y="5.5" width="10" height="2.8" rx="1.4"/>'
    '<rect x="11" y="23.7" width="10" height="2.8" rx="1.4"/>', (16, 16), ["xterm", "ibeam", "text"])
add("vertical-text", '<g transform="rotate(90 16 16)"><rect x="14.6" y="7" width="2.8" height="18" rx="1.2"/>'
    '<rect x="11" y="5.5" width="10" height="2.8" rx="1.4"/><rect x="11" y="23.7" width="10" height="2.8" rx="1.4"/></g>',
    (16, 16), ["vertical-text"])
add("crosshair", '<rect x="14.7" y="3" width="2.6" height="9" rx="1.3"/><rect x="14.7" y="20" width="2.6" height="9" rx="1.3"/>'
    '<rect x="3" y="14.7" width="9" height="2.6" rx="1.3"/><rect x="20" y="14.7" width="9" height="2.6" rx="1.3"/>',
    (16, 16), ["cross", "crosshair", "tcross", "cross_reverse", "diamond_cross"])
add("cell", '<rect x="13.5" y="5" width="5" height="22" rx="1.5"/><rect x="5" y="13.5" width="22" height="5" rx="1.5"/>',
    (16, 16), ["plus", "cell"])
add("move", tri(16, 6, -90) + tri(16, 26, 90) + tri(6, 16, 180) + tri(26, 16, 0) + '<circle cx="16" cy="16" r="3.2"/>',
    (16, 16), ["fleur", "all-scroll", "move", "size_all", "dnd-move"])
add("grab", '<circle cx="16" cy="18.5" r="7"/><circle cx="10.5" cy="9.5" r="2.4"/><circle cx="16" cy="7.6" r="2.4"/>'
    '<circle cx="21.5" cy="9.5" r="2.4"/>', (16, 16), ["openhand", "grab", "hand_open"])
add("grabbing", '<ellipse cx="16" cy="16.5" rx="8" ry="6.5"/>', (16, 16), ["closedhand", "grabbing", "dnd-none-grab"])
nd_mask = ('<mask id="nd" maskUnits="userSpaceOnUse"><rect width="32" height="32" fill="#fff"/>'
           '<circle cx="16" cy="16" r="6.2" fill="#000"/>'
           '<rect x="6" y="14.6" width="20" height="2.8" fill="#fff" transform="rotate(45 16 16)"/></mask>')
add("not-allowed", '<circle cx="16" cy="16" r="10.5" mask="url(#nd)"/>', (16, 16),
    ["crossed_circle", "not-allowed", "no-drop", "circle", "forbidden", "X_cursor", "pirate", "dnd-no-drop"], defs=nd_mask)

for name, mark, aliases in (
    ("copy", plus_mark(23.5, 23.5), ["copy", "dnd-copy"]),
    ("alias", '<path d="M20.4 25.8c0-3.3 1.7-4.9 5-4.9" fill="none" stroke="#000" stroke-width="1.6" stroke-linecap="round"/>'
              '<path d="M23.6 18.8l3 2.1-2.4 2.7" fill="none" stroke="#000" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>',
     ["alias", "link", "dnd-link"]),
    ("help", '<path d="M21.6 21.6a2 2 0 1 1 2.6 1.9c-.5.2-.7.5-.7 1v.5" fill="none" stroke="#000" stroke-width="1.6" stroke-linecap="round"/>'
             '<circle cx="23.5" cy="27" r=".95" fill="#000" stroke="none"/>', ["question_arrow", "help", "whats_this", "left_ptr_help"]),
):
    b, d = badge(mark)
    add(name, arrow_small() + b, (4, 3), aliases, defs=d)

for name, mark, aliases in (("zoom-in", plus_mark(14, 14, 3.6, 1.8), ["zoom-in", "zoom_in"]),
                            ("zoom-out", '<rect x="10.4" y="13.1" width="7.2" height="1.8" rx=".9" fill="#000" stroke="none"/>',
                             ["zoom-out", "zoom_out"])):
    mid = name.replace("-", "")
    defs = f'<mask id="{mid}" maskUnits="userSpaceOnUse"><rect width="32" height="32" fill="#fff"/>{mark}</mask>'
    add(name, f'<rect x="19" y="17.5" width="4" height="10" rx="2" transform="rotate(-45 21 22.5)"/>'
              f'<circle cx="14" cy="14" r="8.5" mask="url(#{mid})"/>', (14, 14), aliases, defs=defs)

RESIZE = {
    "ew-resize": (0, ["sb_h_double_arrow", "h_double_arrow", "size_hor", "ew-resize", "e-resize", "w-resize",
                      "left_side", "right_side", "size-hor"]),
    "ns-resize": (90, ["sb_v_double_arrow", "v_double_arrow", "size_ver", "ns-resize", "n-resize", "s-resize",
                       "top_side", "bottom_side", "size-ver"]),
    "nwse-resize": (45, ["size_fdiag", "nwse-resize", "nw-resize", "se-resize", "top_left_corner", "bottom_right_corner",
                         "fd_double_arrow"]),
    "nesw-resize": (-45, ["size_bdiag", "nesw-resize", "ne-resize", "sw-resize", "top_right_corner", "bottom_left_corner",
                          "bd_double_arrow"]),
}
for name, (ang, aliases) in RESIZE.items():
    add(name, double_arrow(ang), (16, 16), aliases)
add("col-resize", split_resize(0), (16, 16), ["col-resize", "split_h", "sb_h_double_arrow_split"])
add("row-resize", split_resize(90), (16, 16), ["row-resize", "split_v"])

# busy: a thick "C" turning (8 frames); progress: the arrow with a small one
spin = [(svg(ring_c(16, 16, 6.2, 10.2, i * 45, 270)), 70) for i in range(8)]
add("wait", "", (16, 16), ["watch", "wait", "clock"], frames=spin)
prog = [(svg(arrow_small() + ring_c(23.5, 23.5, 3.1, 6.2, i * 45, 270)), 70) for i in range(8)]
add("progress", "", (4, 3), ["left_ptr_watch", "progress", "half-busy", "08e8e1c95fe2fc01f976f1e063a24ccd",
                             "3ecb610c1bf2410f44200f48c40d3599"], frames=prog)


def run(*c, **k):
    subprocess.run(c, check=True, **k)


def build(variant):
    fill, rim = VARIANTS[variant]
    OUT = os.path.join(HERE, "build", variant)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    src = tempfile.mkdtemp(prefix="cursors-")
    # hyprcursor source tree
    hsrc = os.path.join(src, "hypr")
    os.makedirs(os.path.join(hsrc, "hyprcursors"))
    open(os.path.join(hsrc, "manifest.hl"), "w").write(
        f"name = {variant}\ndescription = flat, filled, simple (design-system/cursors)\nversion = 1\ncursors_directory = hyprcursors\n")
    xdir = os.path.join(OUT, "cursors")
    os.makedirs(xdir)
    for name, (frames, (hx, hy), aliases) in CURSORS.items():
        d = os.path.join(hsrc, "hyprcursors", name)
        os.makedirs(d)
        meta = [f"resize_algorithm = bilinear", f"hotspot_x = {hx / 32:.4f}", f"hotspot_y = {hy / 32:.4f}", "nominal_size = 1.0"]
        overrides = [a for a in aliases if a != name]
        if overrides:
            meta.append("define_override = " + ";".join(overrides))
        xcfg = []
        for i, (s, ms) in enumerate(frames):
            f = f"{name}-{i}.svg" if len(frames) > 1 else f"{name}.svg"
            open(os.path.join(d, f), "w").write(s.replace("__FILL__", fill).replace("__RIM__", rim))
            meta.append(f"define_size = 0, {f}" + (f", {ms}" if ms else ""))
            for px in SIZES:
                png = os.path.join(src, f"{name}-{i}-{px}.png")
                run("magick", "-background", "none", "-density", str(int(96 * px / 32 * 2)), os.path.join(d, f),
                    "-resize", f"{px}x{px}", png)
                xcfg.append(f"{px} {round(hx * px / 32)} {round(hy * px / 32)} {png}" + (f" {ms}" if ms else ""))
        open(os.path.join(d, "meta.hl"), "w").write("\n".join(meta) + "\n")
        cfg = os.path.join(src, f"{name}.xcfg")
        open(cfg, "w").write("\n".join(xcfg) + "\n")
        run("xcursorgen", cfg, os.path.join(xdir, name))
        for a in aliases:
            if a != name and not os.path.exists(os.path.join(xdir, a)):
                os.symlink(name, os.path.join(xdir, a))
    run("hyprcursor-util", "--create", hsrc, "--output", src, stdout=subprocess.DEVNULL)
    built = next(p for p in os.listdir(src) if p.startswith("theme_"))
    shutil.copytree(os.path.join(src, built, "hyprcursors"), os.path.join(OUT, "hyprcursors"))
    shutil.copy(os.path.join(src, built, "manifest.hl"), os.path.join(OUT, "manifest.hl"))
    open(os.path.join(OUT, "index.theme"), "w").write(f"[Icon Theme]\nName={variant}\nComment=flat, filled, simple\n")
    shutil.copytree(hsrc, os.path.join(HERE, "build", "svg-" + variant), dirs_exist_ok=True)  # the SVGs, for previews
    shutil.rmtree(src)
    print(f"built {len(CURSORS)} cursors → {OUT}")
    return OUT


if __name__ == "__main__":
    for v in VARIANTS:
        out = build(v)
        if "--install" in sys.argv:
            dest = os.path.expanduser(f"~/.local/share/icons/{v}")
            if os.path.exists(dest):
                shutil.rmtree(dest)
            shutil.copytree(out, dest, symlinks=True)
            print(f"installed → {dest}")
