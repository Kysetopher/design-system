// Runtime for web apps: follow the system-wide theme (chosen with `ui-theme` on the desktop).
// theme.css holds every theme as :root[data-theme="<name>"]; this only sets that attribute.
const KEY = "ui-theme";

/** Apply a theme by name ("mono" is the default and needs no overrides). */
export const applyTheme = (name) => {
  const theme = name || "mono";
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem(KEY, theme); } catch { /* storage unavailable */ }
};

let applied = [];
/**
 * Apply the person's own colour edits on top of the theme: `{ "surface": "#112233", "good": "#0f0" }`
 * (css names without --color-). Aliases such as --color-secondary follow, because theme.css defines them with var().
 * Pass {} (or nothing) to drop all edits.
 */
export const applyOverrides = (map) => {
  const root = document.documentElement.style;
  const next = Object.keys(map || {});
  for (const k of applied) if (!next.includes(k)) root.removeProperty(`--color-${k}`);
  for (const k of next) root.setProperty(`--color-${k}`, map[k]);
  applied = next;
};

/**
 * Apply the last-known theme immediately (no flash), then keep following `getName()` — an async
 * function returning the active theme name — on start, on window focus, and every `intervalMs`.
 * `getOverrides` (optional) returns the person's colour edits, as for applyOverrides. Returns a function that stops following.
 */
export const followSystemTheme = (getName, intervalMs = 3000, getOverrides) => {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) document.documentElement.dataset.theme = saved;
  } catch { /* storage unavailable */ }
  const sync = async () => {
    try { applyTheme(await getName()); } catch { /* backend not up yet: keep the last theme */ }
    if (getOverrides) try { applyOverrides(await getOverrides()); } catch { /* keep the last edits */ }
  };
  sync();
  window.addEventListener("focus", sync);
  const id = setInterval(sync, intervalMs);
  return () => { window.removeEventListener("focus", sync); clearInterval(id); };
};
