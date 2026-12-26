import { ApiError, getBoard, login, moveCard } from "@/lib/api";

const board = {
  columns: [{ id: "col-backlog", title: "Backlog", cardIds: [] }],
  cards: {},
};

const jsonResponse = (status: number, body: unknown) => ({
  ok: status >= 200 && status < 300,
  status,
  statusText: "",
  json: async () => body,
});

describe("api", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("getBoard returns the board from the server", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, board));
    vi.stubGlobal("fetch", fetchMock);

    expect(await getBoard()).toEqual(board);
    expect(fetchMock).toHaveBeenCalledWith("/api/board", expect.objectContaining({ method: "GET" }));
  });

  it("throws ApiError with the status when not signed in", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse(401, { detail: "Not signed in" })));

    const error = await getBoard().catch((err: unknown) => err);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(401);
    expect((error as ApiError).message).toBe("Not signed in");
  });

  it("moveCard sends the target column and index", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, board));
    vi.stubGlobal("fetch", fetchMock);

    await moveCard("card-1", "col-review", 2);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/cards/card-1/move",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ column_id: "col-review", index: 2 }),
      })
    );
  });

  it("login posts the credentials", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, { username: "user" }));
    vi.stubGlobal("fetch", fetchMock);

    await login("user", "password");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/login",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ username: "user", password: "password" }),
      })
    );
  });
});
