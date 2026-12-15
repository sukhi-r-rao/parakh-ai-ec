import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { HelmetProvider } from "react-helmet-async";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

function renderAt(path: string, health: Response) {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(health));
  const client = new QueryClient({ defaultOptions: { queries: { retryDelay: 0 } } });
  render(
    <HelmetProvider>
      <QueryClientProvider client={client}>
        <MemoryRouter initialEntries={[path]}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>,
  );
}

const healthy = () => Response.json({ status: "ok", components: {} });

describe("app shell", () => {
  it("shows the landing page with a way into the checker", async () => {
    renderAt("/", healthy());
    const heading = await screen.findByRole("heading", { level: 1 }, { timeout: 8000 });
    expect(heading.textContent).toBe("Know before you trust.");
    const links = screen.getAllByRole("link", { name: /Check a file/ });
    expect(links.length).toBeGreaterThan(1);
    expect(links[0].getAttribute("href")).toBe("/analyse");
  });

  it("names the three honest answers on the landing page", async () => {
    renderAt("/", healthy());
    expect(
      (await screen.findAllByText("Inconclusive", {}, { timeout: 8000 })).length,
    ).toBeGreaterThan(0);
    expect(screen.getAllByText("No strong indicators detected").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Indicators of AI generation detected").length).toBeGreaterThan(0);
  });

  it("shows a placeholder for a route that is not built yet", () => {
    renderAt("/history", healthy());
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("History");
  });

  it("reports that services are running", async () => {
    renderAt("/", healthy());
    expect(await screen.findByText("App online")).toBeTruthy();
  });

  it("reports when the service is unavailable", async () => {
    renderAt("/", new Response(null, { status: 503 }));
    expect(await screen.findByText("App offline")).toBeTruthy();
  });
});
