import { describe, expect, it, vi, afterEach } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../app/App";
import fixture from "./report.fixture.json";

function serve(body: unknown, status = 200) {
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(body), { status })));
}
afterEach(() => vi.unstubAllGlobals());

describe("console", () => {
  it("shows a skeleton while loading", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => {})));
    render(<App />);
    expect(screen.getByRole("status", { name: "Loading the report" })).toBeInTheDocument();
  });

  it("explains an error and retries", async () => {
    serve({}, 500);
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("did not load");
    serve(fixture);
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Fair games keep players.");
  });

  it("says how to fill an empty console", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 404 })));
    render(<App />);
    expect(await screen.findByText("No results yet")).toBeInTheDocument();
  });

  it("re-sorts designs when the metric changes", async () => {
    serve(fixture);
    render(<App />);
    await screen.findByRole("heading", { level: 1 });
    const sec = document.getElementById("designs")!;
    for (const name of ["Today's setup", "Ratings + rules", "Platform"]) expect(within(sec).getByText(name)).toBeInTheDocument();
    await userEvent.click(within(sec).getByRole("radio", { name: "False bans per 10k" }));
    expect(within(sec).getByText("Lower is better.")).toBeInTheDocument();
  });

  it("shows serving latency for both endpoints", async () => {
    serve(fixture);
    render(<App />);
    await screen.findByRole("heading", { level: 1 });
    const sec = document.getElementById("serving")!;
    expect(within(sec).getAllByText("Lobby split").length).toBe(2);
  });

  it("lists every claim", async () => {
    serve(fixture);
    render(<App />);
    await screen.findByRole("heading", { level: 1 });
    const sec = document.getElementById("claims")!;
    expect(within(sec).getAllByRole("listitem").length).toBe((fixture as { claims: unknown[] }).claims.length);
  });
});
