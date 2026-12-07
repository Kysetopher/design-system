export function applyTheme(name?: string | null): void;
export function followSystemTheme(getName: () => Promise<string>, intervalMs?: number): () => void;
