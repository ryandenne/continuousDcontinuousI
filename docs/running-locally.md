# Running it locally

These steps are for Windows with PowerShell. The server itself runs anywhere
Python does.

## First-time setup

```
git clone https://github.com/ryandenne/continuousDcontinuousI.git
cd continuousDcontinuousI
git switch dev
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

If activation fails with "running scripts is disabled", allow scripts for your
user once:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Your prompt starts with `(.venv)` when the environment is active. Always run
`pytest` and `uvicorn` from the top folder of the repo.

## Development server

```
uvicorn app.api:app --reload
```

`--reload` restarts the server whenever you save a file. Open
`http://127.0.0.1:8000/` for the page and `http://127.0.0.1:8000/docs` to try the
API. Stop it with Ctrl+C.

The server runs whatever code is checked out right now. If you switch branches
and restart it, you are running that branch.

## Using it from a phone

The phone and the PC must be on the same Wi-Fi.

On the PC:

1. Start the server so it listens on the network, not just on this PC:
   ```
   uvicorn app.api:app --host 0.0.0.0 --port 8000
   ```
2. Windows asks about firewall access for Python the first time. Allow
   **Private networks** only.
3. Find the PC's address:
   ```
   ipconfig | Select-String "IPv4"
   ```
   Use the address that starts with `192.168.` or `10.`. Ignore the virtual
   adapters (often `172.`).

On the phone:

4. Open Safari and go to `http://` followed by that address and `:8000`, for
   example `http://192.168.1.25:8000/` (use your own number).
5. To make an icon, tap Share, then **Add to Home Screen**.

`--host 0.0.0.0` lets anyone on the same network use the app, and there is no
login. Do not run it that way on a public network.

The PC's address can change after a restart. If the page stops loading, run the
`ipconfig` command again.

## A launcher you can double-click

To start the server without VS Code, save this as `start-chores.cmd` on your
Desktop (outside the repo, because it contains paths for your machine):

```
@echo off
cd /d C:\Users\Ryan\dev\continuousDcontinuousI
set CHORES_DB=C:\Users\Ryan\chores-data\chores-dev.db
.venv\Scripts\python.exe -m uvicorn app.api:app --host 0.0.0.0 --port 8000
pause
```

Create the `chores-data` folder first. SQLite will not create folders. Closing
the window stops the server. The PC must be on and awake for phones to reach it.

## Where the data is

Chores live in one file, set by `CHORES_DB`. Without the setting it is
`chores.db` in the folder the server starts from. The file is ignored by Git.

**Back it up** by stopping the server and copying the file. Copying while the
server is writing can capture a half-finished save.

**Start over** by stopping the server and deleting the file. A new one is created
at the next start.

## Reading the server log

Each line is one request:

```
192.168.1.40:51234 - "GET /chores HTTP/1.1" 200 OK
```

- The address at the start shows which device asked. `127.0.0.1` is this PC.
- `GET /chores` every 5 seconds per open page is normal. The page polls.
- `PUT` and `POST` lines are taps and changes.
- A `404` for `/favicon.ico` is harmless.
- Check that the addresses are devices you recognise. There is no login.

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `Could not import module "app.api"` | You are not in the repo's top folder, or `api.py` is missing from `app/`. Run `dir app` and check. |
| `ModuleNotFoundError: No module named 'app'` | Run from the top folder. For tests, run plain `pytest`, not VS Code's Run button on one test file. |
| `No module named 'fastapi'` | The environment is not active, or packages are not installed. Activate `.venv` and run `pip install -r requirements.txt`. |
| Port 8000 already in use | Another server is running. Stop it, or start this one with `--port 8001`. |
| Page loads on the PC but not on the phone | Not the same Wi-Fi, firewall set to Public only, or the server was not started with `--host 0.0.0.0`. |
| Page stopped loading on the phone | The PC's address may have changed. Run `ipconfig` again. |
| Pager shows `:` or `(END)` after a Git command | Press `q`. Or use `git --no-pager diff`. |
| Pasted a command and PowerShell complains about `<` | The command had a placeholder like `<hash>`. Replace it, brackets included, with the real value. |