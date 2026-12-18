/**
 * AuthContext: session-boot and gating tests.
 *
 * We mock the auth API module at module level so the mock is applied before
 * the context module loads its dependency.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, waitFor, cleanup } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { tokenStore } from "../../services/tokenStore";

// Module-level mock – this MUST come before any imports that reference auth.
vi.mock("../../services/auth", () => ({
  authApi: {
    me: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    updateMe: vi.fn(),
  },
  farmApi: {},
  plotApi: {},
  sensorApi: {},
  readingApi: {},
  alertApi: {},
}));

import * as authService from "../../services/auth";
import { AuthProvider, useAuth } from "../../contexts/AuthContext";
import { ProtectedRoute } from "../auth/ProtectedRoute";

function TestUser() {
  const { user, booting } = useAuth();
  if (booting) return <span>booting</span>;
  return <span data-testid="state">{user ? user.email : "no-user"}</span>;
}

beforeEach(() => {
  sessionStorage.clear();
  vi.mocked(authService.authApi.me).mockReset();
});

afterEach(() => {
  cleanup();
});

it("resolves to no-user when no stored token", async () => {
  render(
    <MemoryRouter>
      <AuthProvider>
        <TestUser />
      </AuthProvider>
    </MemoryRouter>,
  );
  await waitFor(() => expect(screen.queryByText("booting")).toBeNull());
  expect(screen.getByTestId("state").textContent).toBe("no-user");
});

it("resolves to the stored user when a valid access token is present", async () => {
  tokenStore.set("valid-access", "valid-refresh");
  vi.mocked(authService.authApi.me).mockResolvedValue({
    id: "u1",
    email: "farmer@example.org",
    full_name: null,
    role: "farmer",
    preferred_language: "en",
  });

  render(
    <MemoryRouter>
      <AuthProvider>
        <TestUser />
      </AuthProvider>
    </MemoryRouter>,
  );
  await waitFor(() => expect(screen.queryByText("booting")).toBeNull());
  expect(screen.getByTestId("state").textContent).toBe("farmer@example.org");
});

it("clears tokens and shows no-user when the stored token is rejected", async () => {
  tokenStore.set("stale-access", "stale-refresh");
  vi.mocked(authService.authApi.me).mockRejectedValue(new Error("401"));

  render(
    <MemoryRouter>
      <AuthProvider>
        <TestUser />
      </AuthProvider>
    </MemoryRouter>,
  );
  await waitFor(() => expect(screen.queryByText("booting")).toBeNull());
  expect(screen.getByTestId("state").textContent).toBe("no-user");
  expect(tokenStore.access).toBeNull();
});

describe("ProtectedRoute", () => {
  it("redirects unauthenticated users to /login", async () => {
    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<span>secure-content</span>} />
            </Route>
            <Route path="/login" element={<span>login-page</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.queryByText("booting")).toBeNull());
    expect(screen.getByText("login-page")).toBeTruthy();
    expect(screen.queryByText("secure-content")).toBeNull();
  });

  it("renders the outlet when the user is authenticated", async () => {
    tokenStore.set("valid-access", "valid-refresh");
    vi.mocked(authService.authApi.me).mockResolvedValue({
      id: "u2",
      email: "logged-in@example.org",
      full_name: null,
      role: "farmer",
      preferred_language: "en",
    });

    render(
      <MemoryRouter initialEntries={["/dashboard"]}>
        <AuthProvider>
          <Routes>
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<span>secure-content</span>} />
            </Route>
            <Route path="/login" element={<span>login-page</span>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );
    await waitFor(() =>
      expect(screen.getByText("secure-content")).toBeTruthy(),
    );
    expect(screen.queryByText("login-page")).toBeNull();
  });
});
