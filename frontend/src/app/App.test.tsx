import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("App shell", () => {
  it("renders the synthetic-data banner and backend health status", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({
        status: "ok",
        service: "vyaparsetu-backend",
        version: "0.1.0",
        environment: "local",
        sqlite_version: "3.49.1",
        request_id: "req_test_001",
      }),
    } as Response);

    render(<App />);

    expect(screen.getByRole("heading", { name: "VyaparSetu" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(/Synthetic data prototype/i);

    await waitFor(() => {
      expect(screen.getByText("Backend Connected")).toBeInTheDocument();
    });
    expect(screen.getByText("req_test_001")).toBeInTheDocument();
  });
});
