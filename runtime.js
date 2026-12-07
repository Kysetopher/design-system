// Runtime for web apps: follow the system-wide theme (chosen with `ui-theme` on the desktop).
// theme.css holds every theme as :root[data-theme="<name>"]; this only sets that attribute.
const KEY = "ui-theme";

/** Apply a theme by name ("mono" is the default and needs no overrides). */
export const applyTheme = (name) => {
  const theme = name || "mono";
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem(KEY, theme); } catch { /* storage unavailable */ }
};

/**
 * Apply the last-known theme immediately (no flash), then keep following `getName()` — an async
 * function returning the active theme name — on start, on window focus, and every `intervalMs`.
 * Returns a function that stops following.
 */
export const followSystemTheme = (getName, intervalMs = 3000) => {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved) document.documentElement.dataset.theme = saved;
  } catch { /* storage unavailable */ }
  const sync = async () => {
    try { applyTheme(await getName()); } catch { /* backend not up yet: keep the last theme */ }
  };
  sync();
  window.addEventListener("focus", sync);
  const id = setInterval(sync, intervalMs);
  return () => { window.removeEventListener("focus", sync); clearInterval(id); };
};
