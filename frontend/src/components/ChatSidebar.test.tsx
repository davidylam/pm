import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ApiError, sendChat } from "@/lib/api";
import { ChatSidebar, recentHistory } from "@/components/ChatSidebar";
import type { BoardData } from "@/lib/kanban";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, sendChat: vi.fn() };
});

const board: BoardData = {
  columns: [{ id: "col-backlog", title: "Backlog", cardIds: [] }],
  cards: {},
};

const openChat = async () => {
  await userEvent.click(screen.getByRole("button", { name: "Open chat" }));
};

const sendMessage = async (text: string) => {
  await userEvent.type(screen.getByLabelText("Message"), text);
  await userEvent.click(screen.getByRole("button", { name: "Send" }));
};

describe("recentHistory", () => {
  it("keeps only the most recent messages", () => {
    const messages = Array.from({ length: 25 }, (_, i) => ({
      role: "user" as const,
      content: `message ${i}`,
    }));
    const history = recentHistory(messages);
    expect(history).toHaveLength(20);
    expect(history[0].content).toBe("message 5");
    expect(history[19].content).toBe("message 24");
  });
});

describe("ChatSidebar", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("is closed until the user opens it", () => {
    render(<ChatSidebar onBoardUpdated={vi.fn()} onSignedOut={vi.fn()} />);
    expect(screen.queryByLabelText("Message")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Open chat" })).toBeInTheDocument();
  });

  it("shows the reply and passes the returned board to the parent", async () => {
    vi.mocked(sendChat).mockResolvedValue({ message: "Five columns.", board });
    const onBoardUpdated = vi.fn();
    render(<ChatSidebar onBoardUpdated={onBoardUpdated} onSignedOut={vi.fn()} />);
    await openChat();

    await sendMessage("What columns?");

    expect(await screen.findByText("Five columns.")).toBeInTheDocument();
    expect(screen.getByText("What columns?")).toBeInTheDocument();
    expect(sendChat).toHaveBeenCalledWith("What columns?", []);
    expect(onBoardUpdated).toHaveBeenCalledWith(board);
  });

  it("sends the earlier exchange as history with the next message", async () => {
    vi.mocked(sendChat)
      .mockResolvedValueOnce({ message: "First answer", board })
      .mockResolvedValueOnce({ message: "Second answer", board });
    render(<ChatSidebar onBoardUpdated={vi.fn()} onSignedOut={vi.fn()} />);
    await openChat();

    await sendMessage("First question");
    await screen.findByText("First answer");
    await sendMessage("Second question");
    await screen.findByText("Second answer");

    expect(sendChat).toHaveBeenLastCalledWith("Second question", [
      { role: "user", content: "First question" },
      { role: "assistant", content: "First answer" },
    ]);
  });

  it("disables sending while the request is in flight", async () => {
    let finish: (value: { message: string; board: BoardData }) => void = () => {};
    vi.mocked(sendChat).mockReturnValue(new Promise((resolve) => (finish = resolve)));
    render(<ChatSidebar onBoardUpdated={vi.fn()} onSignedOut={vi.fn()} />);
    await openChat();

    await sendMessage("Slow one");

    expect(await screen.findByText("Thinking...")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
    expect(screen.getByLabelText("Message")).toBeDisabled();

    finish({ message: "Done.", board });
    expect(await screen.findByText("Done.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled(); // draft is empty again
  });

  it("does not send an empty message", async () => {
    render(<ChatSidebar onBoardUpdated={vi.fn()} onSignedOut={vi.fn()} />);
    await openChat();

    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Message"), "   ");
    expect(screen.getByRole("button", { name: "Send" })).toBeDisabled();
    expect(sendChat).not.toHaveBeenCalled();
  });

  it("shows the error, keeps the draft, and leaves the board alone", async () => {
    vi.mocked(sendChat).mockRejectedValue(new ApiError(502, "OpenRouter returned HTTP 500"));
    const onBoardUpdated = vi.fn();
    render(<ChatSidebar onBoardUpdated={onBoardUpdated} onSignedOut={vi.fn()} />);
    await openChat();

    await sendMessage("Add a card");

    expect(await screen.findByRole("alert")).toHaveTextContent("OpenRouter returned HTTP 500");
    expect(screen.getByLabelText("Message")).toHaveValue("Add a card");
    expect(onBoardUpdated).not.toHaveBeenCalled();
  });

  it("calls onSignedOut when the server says the user is not signed in", async () => {
    vi.mocked(sendChat).mockRejectedValue(new ApiError(401, "Not signed in"));
    const onSignedOut = vi.fn();
    render(<ChatSidebar onBoardUpdated={vi.fn()} onSignedOut={onSignedOut} />);
    await openChat();

    await sendMessage("Hi");

    await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
  });
});
