export function applyTheme(name?: string | null): void;
export function applyOverrides(map?: Record<string, string> | null): void;
export function followSystemTheme(getName: () => Promise<string>, intervalMs?: number, getOverrides?: () => Promise<Record<string, string>>): () => void;
