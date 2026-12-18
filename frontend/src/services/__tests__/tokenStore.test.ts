import { describe, it, expect, beforeEach } from "vitest";
import { tokenStore } from "../tokenStore";

// jsdom provides sessionStorage
beforeEach(() => {
  sessionStorage.clear();
});

describe("tokenStore", () => {
  it("returns null when nothing stored", () => {
    expect(tokenStore.access).toBeNull();
    expect(tokenStore.refresh).toBeNull();
  });

  it("stores and retrieves both tokens", () => {
    tokenStore.set("access-123", "refresh-456");
    expect(tokenStore.access).toBe("access-123");
    expect(tokenStore.refresh).toBe("refresh-456");
  });

  it("clears both tokens", () => {
    tokenStore.set("a", "r");
    tokenStore.clear();
    expect(tokenStore.access).toBeNull();
    expect(tokenStore.refresh).toBeNull();
  });

  it("overwrites tokens on a second set", () => {
    tokenStore.set("a1", "r1");
    tokenStore.set("a2", "r2");
    expect(tokenStore.access).toBe("a2");
    expect(tokenStore.refresh).toBe("r2");
  });
});
