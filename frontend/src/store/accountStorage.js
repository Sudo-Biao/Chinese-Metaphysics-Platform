// Legacy unscoped caches are retained on disk, never attributed to another account.
export function accountOwner(user) {
  return user?.token && (user.id != null || user.username)
    ? `${user.id ?? ''}:${user.username || ''}` : null
}

export function accountStorageKey(prefix, user) {
  const owner = accountOwner(user)
  return owner ? `${prefix}:${encodeURIComponent(owner)}` : null
}

export function readAccountCache(prefix, user, fallback) {
  const key = accountStorageKey(prefix, user)
  if (!key) return fallback
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback } catch { return fallback }
}

export function writeAccountCache(prefix, user, value) {
  const key = accountStorageKey(prefix, user)
  if (!key) return
  try {
    if (value == null) localStorage.removeItem(key)
    else localStorage.setItem(key, JSON.stringify(value))
  } catch { /* Server data remains authoritative if local storage is unavailable. */ }
}
