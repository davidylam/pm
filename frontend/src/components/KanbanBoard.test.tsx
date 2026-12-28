import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ApiError } from "@/lib/api";
import * as api from "@/lib/api";
import { KanbanBoard } from "@/components/KanbanBoard";
import type { BoardData } from "@/lib/kanban";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return {
    ...actual,
    getBoard: vi.fn(),
    logout: vi.fn(),
    renameColumn: vi.fn(),
    createCard: vi.fn(),
    updateCard: vi.fn(),
    sendChat: vi.fn(),
    deleteCard: vi.fn(),
  };
});

const serverBoard: BoardData = {
  columns: [
    { id: "col-backlog", title: "Backlog", cardIds: ["card-1", "card-2"] },
    { id: "col-done", title: "Done", cardIds: [] },
  ],
  cards: {
    "card-1": { id: "card-1", title: "First", details: "One" },
    "card-2": { id: "card-2", title: "Second", details: "Two" },
  },
};

const renderBoard = async (onSignedOut = vi.fn()) => {
  render(<KanbanBoard onSignedOut={onSignedOut} />);
  await screen.findByTestId("column-col-backlog");
  return onSignedOut;
};

const backlog = () => screen.getByTestId("column-col-backlog");

describe("KanbanBoard", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.getBoard).mockResolvedValue(structuredClone(serverBoard));
  });

  it("shows loading, then the board from the server", async () => {
    render(<KanbanBoard onSignedOut={vi.fn()} />);
    expect(screen.getByText("Loading board...")).toBeInTheDocument();
    expect(await screen.findByTestId("column-col-backlog")).toBeInTheDocument();
    expect(screen.getAllByTestId(/column-/)).toHaveLength(2);
    expect(within(backlog()).getByText("First")).toBeInTheDocument();
  });

  it("calls onSignedOut when the server says the user is not signed in", async () => {
    vi.mocked(api.getBoard).mockRejectedValue(new ApiError(401, "Not signed in"));
    const onSignedOut = vi.fn();
    render(<KanbanBoard onSignedOut={onSignedOut} />);
    await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
  });

  it("saves a column rename on blur", async () => {
    vi.mocked(api.renameColumn).mockResolvedValue({
      ...serverBoard,
      columns: [{ ...serverBoard.columns[0], title: "New Name" }, serverBoard.columns[1]],
    });
    await renderBoard();

    const input = within(backlog()).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    await userEvent.tab();

    expect(api.renameColumn).toHaveBeenCalledWith("col-backlog", "New Name");
    expect(await within(backlog()).findByDisplayValue("New Name")).toBeInTheDocument();
  });

  it("restores the column title and shows the error when the rename fails", async () => {
    vi.mocked(api.renameColumn).mockRejectedValue(new ApiError(500, "Server unavailable"));
    await renderBoard();

    const input = within(backlog()).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "Broken");
    await userEvent.tab();

    expect(await screen.findByRole("alert")).toHaveTextContent("Server unavailable");
    expect(within(backlog()).getByLabelText("Column title")).toHaveValue("Backlog");
  });

  it("adds a card using the server's board", async () => {
    vi.mocked(api.createCard).mockResolvedValue({
      ...serverBoard,
      columns: [
        { ...serverBoard.columns[0], cardIds: ["card-1", "card-2", "card-new"] },
        serverBoard.columns[1],
      ],
      cards: { ...serverBoard.cards, "card-new": { id: "card-new", title: "Added", details: "Notes" } },
    });
    await renderBoard();

    await userEvent.click(within(backlog()).getByRole("button", { name: /add a card/i }));
    await userEvent.type(within(backlog()).getByPlaceholderText(/card title/i), "Added");
    await userEvent.type(within(backlog()).getByPlaceholderText(/details/i), "Notes");
    await userEvent.click(within(backlog()).getByRole("button", { name: /add card/i }));

    expect(api.createCard).toHaveBeenCalledWith("col-backlog", "Added", "Notes");
    expect(await within(backlog()).findByText("Added")).toBeInTheDocument();
  });

  it("edits a card's title and details", async () => {
    vi.mocked(api.updateCard).mockResolvedValue({
      ...serverBoard,
      cards: { ...serverBoard.cards, "card-1": { id: "card-1", title: "Renamed", details: "Fresh" } },
    });
    await renderBoard();

    await userEvent.click(within(backlog()).getByRole("button", { name: "Edit First" }));
    const form = within(backlog()).getByRole("form", { name: "Edit card" });
    const title = within(form).getByLabelText("Card title");
    await userEvent.clear(title);
    await userEvent.type(title, "Renamed");
    const details = within(form).getByLabelText("Card details");
    await userEvent.clear(details);
    await userEvent.type(details, "Fresh");
    await userEvent.click(within(form).getByRole("button", { name: "Save" }));

    expect(api.updateCard).toHaveBeenCalledWith("card-1", { title: "Renamed", details: "Fresh" });
    expect(await within(backlog()).findByText("Renamed")).toBeInTheDocument();
  });

  it("removes a card using the server's board", async () => {
    vi.mocked(api.deleteCard).mockResolvedValue({
      columns: [{ ...serverBoard.columns[0], cardIds: ["card-2"] }, serverBoard.columns[1]],
      cards: { "card-2": serverBoard.cards["card-2"] },
    });
    await renderBoard();

    await userEvent.click(within(backlog()).getByRole("button", { name: "Delete First" }));

    expect(api.deleteCard).toHaveBeenCalledWith("card-1");
    await waitFor(() => expect(within(backlog()).queryByText("First")).not.toBeInTheDocument());
  });

  it("brings a removed card back when the delete fails", async () => {
    vi.mocked(api.deleteCard).mockRejectedValue(new ApiError(500, "Delete failed"));
    await renderBoard();

    await userEvent.click(within(backlog()).getByRole("button", { name: "Delete First" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Delete failed");
    expect(within(backlog()).getByText("First")).toBeInTheDocument();
  });

  it("logs out through the server and calls onSignedOut", async () => {
    vi.mocked(api.logout).mockResolvedValue(undefined);
    const onSignedOut = await renderBoard();

    await userEvent.click(screen.getByRole("button", { name: "Log out" }));

    await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
    expect(api.logout).toHaveBeenCalledTimes(1);
  });

  it("shows cards the AI created without a reload", async () => {
    const withNewCard: BoardData = {
      columns: [
        { id: "col-backlog", title: "Backlog", cardIds: ["card-1", "card-2", "card-new"] },
        { id: "col-done", title: "Done", cardIds: [] },
      ],
      cards: {
        ...serverBoard.cards,
        "card-new": { id: "card-new", title: "From chat", details: "" },
      },
    };
    vi.mocked(api.sendChat).mockResolvedValue({ message: "Card added", board: withNewCard });
    await renderBoard();

    await userEvent.click(screen.getByRole("button", { name: "Open chat" }));
    await userEvent.type(screen.getByLabelText("Message"), "Add a card called From chat");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(await within(backlog()).findByText("From chat")).toBeInTheDocument();
    expect(screen.getByText("Card added")).toBeInTheDocument();
  });
});
