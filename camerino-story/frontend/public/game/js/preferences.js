// Some embedded browsers and private sessions block access to local storage.
// Keep using the live page state even if the preference cannot be saved.
export function readPreference(key) {
  try { return localStorage.getItem(key); }
  catch { return null; }
}

export function savePreference(key, value) {
  try { localStorage.setItem(key, value); }
  catch { /* Optional, the experience works without storage. */ }
}
