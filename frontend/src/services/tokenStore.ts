// Token storage for the API client. sessionStorage keeps tokens out of
// localStorage (reduces XSS persistence) while surviving reloads in a tab.

const ACCESS_KEY = "agrismart.access";
const REFRESH_KEY = "agrismart.refresh";

function safeStorage(): Pick<Storage, "getItem" | "setItem" | "removeItem"> {
  try {
    if (typeof sessionStorage !== "undefined") {
      return sessionStorage;
    }
  } catch {
    // Storage unavailable (blocked or SSR test environment): no-op store.
  }
  const noop = () => undefined;
  return {
    getItem: () => null,
    setItem: noop,
    removeItem: noop,
  };
}

export const tokenStore = {
  get access(): string | null {
    return safeStorage().getItem(ACCESS_KEY);
  },
  get refresh(): string | null {
    return safeStorage().getItem(REFRESH_KEY);
  },
  set(access: string, refresh: string): void {
    safeStorage().setItem(ACCESS_KEY, access);
    safeStorage().setItem(REFRESH_KEY, refresh);
  },
  clear(): void {
    safeStorage().removeItem(ACCESS_KEY);
    safeStorage().removeItem(REFRESH_KEY);
  },
};
