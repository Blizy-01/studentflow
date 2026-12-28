import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ToastProvider } from "../components/ToastContext";
import { AuthProvider } from "../features/auth/AuthContext";
import { App } from "../App";
import { LoginPage } from "../pages/LoginPage";
import { TasksPage } from "../pages/TasksPage";

function renderWithProviders(ui: React.ReactElement, initialEntries = ["/"]) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={initialEntries}>
        <ToastProvider>
          <AuthProvider>{ui}</AuthProvider>
        </ToastProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("StudentFlow Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated user to /login", async () => {
    renderWithProviders(<App />, ["/tasks"]);
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /sign in to studentflow/i })).toBeInTheDocument();
    });
  });

  it("validates login form inputs before submitting", async () => {
    renderWithProviders(<LoginPage />, ["/login"]);

    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "not-an-email" } });
    fireEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText(/enter a valid email address/i)).toBeInTheDocument();
    expect(await screen.findByText(/password is required/i)).toBeInTheDocument();
  });

  it("renders tasks from API and handles API error state", async () => {
    localStorage.setItem("sf_access_token", "fake-token");
    localStorage.setItem("sf_refresh_token", "fake-refresh");

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/users/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "alex@example.com",
            full_name: "Alex Rivera",
            timezone: "UTC",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/tasks")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "t1",
                owner_id: "u1",
                title: "Write Unit Tests",
                description: null,
                priority: "high",
                status: "todo",
                category: "CS",
                due_date: null,
                created_at: "2026-01-01T00:00:00Z",
                updated_at: "2026-01-01T00:00:00Z",
                completed_at: null,
              },
            ],
            total: 1,
            page: 1,
            page_size: 50,
            total_pages: 1,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response("Not Found", { status: 404 });
    });

    renderWithProviders(<TasksPage />, ["/tasks"]);

    expect(await screen.findByText("Write Unit Tests")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalled();
  });

  it("displays error state when tasks API fails", async () => {
    localStorage.setItem("sf_access_token", "fake-token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/users/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "alex@example.com",
            full_name: "Alex Rivera",
            timezone: "UTC",
            is_active: true,
            created_at: "2026-01-01T00:00:00Z",
            updated_at: "2026-01-01T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({ error: { code: "SERVER_ERROR", message: "DB unavailable" } }),
        { status: 500, headers: { "Content-Type": "application/json" } }
      );
    });

    renderWithProviders(<TasksPage />, ["/tasks"]);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});
