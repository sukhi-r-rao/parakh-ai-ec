import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { HelmetProvider } from "react-helmet-async";
import { MemoryRouter, Route, Routes } from "react-router";
import { expect, it, vi } from "vitest";
import Layout from "./Layout";

it("survives page changes when scrollTo returns a Promise", () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => new Promise(() => {})),
  );
  vi.stubGlobal(
    "scrollTo",
    vi.fn(() => Promise.resolve()),
  );
  render(
    <HelmetProvider>
      <QueryClientProvider client={new QueryClient()}>
        <MemoryRouter>
          <Routes>
            <Route element={<Layout />}>
              <Route path="/" element={<p>Home page</p>} />
              <Route path="*" element={<p>Another page</p>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>,
  );
  fireEvent.click(screen.getAllByRole("link", { name: "Analyse" })[0]);
  expect(screen.getByText("Another page")).toBeTruthy();
});
