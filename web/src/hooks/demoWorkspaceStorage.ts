const ACTIVE_CASE_STORAGE_KEY = 'arcBridge.activeCaseId';

export function activeCaseIdFromStorage() {
  if (typeof window === 'undefined') return undefined;
  return window.localStorage.getItem(ACTIVE_CASE_STORAGE_KEY) ?? undefined;
}

export function persistActiveCaseId(caseId: string) {
  if (typeof window === 'undefined') return;
  window.localStorage.setItem(ACTIVE_CASE_STORAGE_KEY, caseId);
}

export function clearActiveCaseIdFromStorage() {
  if (typeof window === 'undefined') return;
  window.localStorage.removeItem(ACTIVE_CASE_STORAGE_KEY);
}
