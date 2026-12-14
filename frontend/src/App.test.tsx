import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

function renderAt(path: string, health: Response) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(health));
  const client = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const healthy = () => Response.json({ status: "ok", components: {} });

describe("app shell", () => {
  it("shows the landing page with a link to Analyse", () => {
    renderAt("/", healthy());
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Know before you trust.");
    const link = screen.getByRole("link", { name: "Analyse a file" });
    expect(link.getAttribute("href")).toBe("/analyse");
  });

  it("shows a placeholder for a route that is not built yet", () => {
    renderAt("/history", healthy());
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("History");
  });

  it("reports that services are running", async () => {
    renderAt("/", healthy());
    expect(await screen.findByText("All services running")).toBeTruthy();
  });

  it("reports when the service is unavailable", async () => {
    renderAt("/", new Response(null, { status: 503 }));
    expect(await screen.findByText("Service unavailable")).toBeTruthy();
  });
});
