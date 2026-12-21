import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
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

  it("asks anonymous visitors to sign in to see their history", () => {
    renderAt("/history", healthy());
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe(
      "Sign in to see your history",
    );
  });

  it("has a sign-in form that checks the email before sending", async () => {
    renderAt("/login", healthy());
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Enter a valid email address.");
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
