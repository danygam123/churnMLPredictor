import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import AnalystWorkspace from "./AnalystWorkspace";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("chat-first workspace", () => {
  it("welcomes the user and opens the attributed sample library", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ industries: [] }), { status: 200 })));
    const user = userEvent.setup();
    render(<AnalystWorkspace/>);
    expect(screen.getByRole("heading", { name: /What would you like to understand/ })).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Ask C.R.A.M." })).toBeInTheDocument();
    await user.click(screen.getAllByRole("button", { name: "Explore samples" })[0]);
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("UCI Iranian Churn");
    expect(dialog).toHaveTextContent("UCI Bank Marketing");
    expect(dialog).toHaveTextContent("UCI Online Retail");
    expect(dialog).toHaveTextContent("CC BY 4.0");
    await user.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });
});
