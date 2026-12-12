#!/usr/bin/env python3
"""icons/preview.py → icons/preview.html: every bar icon in every state + a live column cycling the states.
Colours from the current tokens (tokens.py). Open the HTML in a browser to see the animations."""
import html, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from tokens import load_vars  # noqa: E402

STATES = {
    "start": ["closed", "open"],
    "claude": ["idle", "thinking", "waiting"],
    "mic": ["idle", "recording", "transcribing"],
    "terminal": ["idle", "busy"],
    "sidebar": ["open", "hidden", "none"],
    "volume": ["muted", "on lvl=.1", "on lvl=.35", "on lvl=.6", "on lvl=.85", "max lvl=1", "on lvl=.6 playing"],
    "bluetooth": ["off", "on", "scanning", "connected"],
    "wifi": ["offline", "s0", "s1", "s2", "s3", "s4", "connecting"],
    "wired": ["down", "up"],
    "record": ["idle", "starting", "recording", "paused"],
    "pause": ["recording", "paused"],
    "power": ["idle"],
}

def icon(name, state, uid):
    svg = open(os.path.join(HERE, "bar", f"{name}.svg")).read()
    st, *extra = state.split()
    lvl = next((e[4:] for e in extra if e.startswith("lvl=")), None)
    extra = [e for e in extra if not e.startswith("lvl=")]
    svg = svg.replace(f'class="ico ico-{name}"', f'class="ico ico-{name} {" ".join(extra)}"', 1)
    if lvl:
        svg = re.sub(r'style="--lvl:[^"]*"', f'style="--lvl:{lvl}"', svg)
    svg = svg.replace('data-state="', f'data-state="{st}" data-x="', 1)
    # ids must be unique per inline copy
    for i in ("mic-cap", "term-cut", "bt-cut", "wired-cut", "vol-lit", "pw-cut"):
        svg = svg.replace(f'id="{i}"', f'id="{i}-{uid}"').replace(f"url(#{i})", f"url(#{i}-{uid})")
    return svg

v = load_vars(sys.argv[1] if len(sys.argv) > 1 else None)  # preview.py [theme]: default = the active theme
css = open(os.path.join(HERE, "bar", "icons.css")).read()
rows, uid = [], 0
for name, states in STATES.items():
    cells = []
    for s in states:
        uid += 1
        cells.append(f'<div class="cell ico-host"><div class="big">{icon(name, s, uid)}</div><div class="bar">{icon(name, s, uid + 1000)}</div><span>{html.escape(s.replace("lvl=", ""))}</span></div>')
    uid += 1
    live = f'<div class="cell live ico-host" data-states="{"|".join(states)}"><div class="big">{icon(name, states[0], uid)}</div><span>live</span></div>'
    rows.append(f'<section><h2>{name}</h2><div class="row">{"".join(cells)}{live}</div></section>')

page = f"""<!doctype html><meta charset="utf-8"><title>Bar icons</title>
<style>
{css}
body {{ background:{v['color_bar']}; color:{v['color_text']}; font-family:'{v['font_ui']}',sans-serif; margin:32px; }}
h1 {{ font-size:18px; font-weight:600; margin:0 0 4px }} p {{ color:{v['color_text_muted']}; margin:0 0 24px; font-size:13px }}
section {{ margin-bottom:22px }} h2 {{ font-size:12px; text-transform:uppercase; letter-spacing:.08em; color:{v['color_text_muted']}; margin:0 0 8px }}
.row {{ display:flex; gap:10px; flex-wrap:wrap }}
.cell {{ background:{v['color_surface']}; border:1px solid {v['color_border']}; width:104px; padding:14px 0 8px; display:flex; flex-direction:column; align-items:center; gap:8px }}
.big {{ font-size:48px; line-height:0 }} .bar {{ font-size:16px; line-height:0; color:{v['color_text_muted']} }}
.cell:hover {{ background:{v['color_hover']} }}
.cell span {{ font-size:11px; color:{v['color_text_dim']} }} .live {{ border-color:{v['color_text_muted']} }}
</style>
<h1>Bar icons</h1><p>Flat, filled, one SVG per icon; states set by data-state and animated by icons.css. Each cell: large + bar size (16 px). The live column cycles the states. <b>Hover any cell</b>: that's how the icon answers the pointer on the bar.</p>
{"".join(rows)}
<script>
for (const c of document.querySelectorAll('.live')) {{
  const states = c.dataset.states.split('|'); let i = 0; const svg = c.querySelector('svg');
  setInterval(() => {{ i = (i + 1) % states.length; const [s, ...x] = states[i].split(' ');
    svg.dataset.state = s; svg.classList.toggle('playing', x.includes('playing'));
    const l = x.find(e => e.startsWith('lvl=')); if (l) svg.style.setProperty('--lvl', l.slice(4)); }}, 1600);
}}
</script>"""
open(os.path.join(HERE, "preview.html"), "w").write(page)
print(os.path.join(HERE, "preview.html"))
