# Scripts

Start and stop the app container on Mac, Linux and Windows.

- `start.sh` / `stop.sh` - bash (Mac, Linux)
- `start.ps1` / `stop.ps1` - PowerShell (Windows)

Start builds the image `pm-mvp`, runs container `pm-mvp` on port 8000 with `data/` mounted at `/app/data`, and waits for `/api/hello` to respond. Stop removes container `pm-mvp`.
