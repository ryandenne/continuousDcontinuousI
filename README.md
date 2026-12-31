# continuousDcontinuousI

A small chore tracker, built as a practice ground for CI/CD: branching, pull
requests, required checks, a gated release pipeline, hotfixes and automatic
back-merges.

The app is deliberately tiny so the pipeline around it is the interesting part.
It tracks chores with a status, an assignee and an optional repeat schedule, and
it has a phone-friendly page two people can use at once.

## What it does

- Chores have a status (Not started, In progress, Done), an assignee and a
  repeat (None, Daily, Weekly, Monthly).
- Finished repeating chores reset on a fixed calendar schedule: a day, a
  Monday-to-Sunday week, or a calendar month.
- A web API wraps the rules, and a single HTML page for phones uses the API.
- Chores are saved to a SQLite file, so a restart does not lose them.

## Quick start

You need Python 3.12 and Git. These commands are for Windows PowerShell. On
macOS or Linux, activate the environment with `source .venv/bin/activate`.

```
git clone https://github.com/ryandenne/continuousDcontinuousI.git
cd continuousDcontinuousI
git switch dev
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
uvicorn app.api:app --reload
```

Then open:

- `http://127.0.0.1:8000/` for the chore page
- `http://127.0.0.1:8000/docs` for the API, where you can try every endpoint

`git switch dev` matters: day-to-day work happens on `dev`, and `main` only holds
released versions. See [branching and releases](docs/branching-and-releases.md).

To try the rules without the server, run `python demo.py` from the top folder.

## Settings

| Setting | What it does | Default |
|---|---|---|
| `CHORES_DB` | Path of the SQLite file that stores the chores | `chores.db` in the folder the server starts from |

Database files (`*.db`) are ignored by Git. Never commit one.

## Project layout

```
app/
  chores.py        the rules: Chore, ChoreList, Status, Repeat, errors
  storage.py       saving and loading with SQLite (ChoreStore)
  api.py           the web API, and it serves the page
  static/index.html  the phone-friendly page
tests/
  test_chores.py   the rules
  test_storage.py  saving and loading
  test_api.py      the API and the page
.github/
  workflows/       ci.yml, pipeline.yml, hotfix-guard.yml
  pull_request_template.md
docs/              architecture, branching and releases, running locally
demo.py            a hand-run walk through the rules
```

## Documentation

- [Architecture](docs/architecture.md): how the pieces fit, the rules, and why
  they were built this way
- [Branching and releases](docs/branching-and-releases.md): the branch model,
  the pipeline, the hotfix procedure, and the Azure DevOps equivalents
- [Running it locally](docs/running-locally.md): starting the server, using it
  from a phone, backups and troubleshooting

The API reference is generated from the code. Run the server and open `/docs`.

## Contributing

1. Branch from `dev`: `git switch dev`, `git pull`, `git switch -c feature/your-change`.
2. Make the change, run `pytest`, and read `git diff` before committing.
3. Open a pull request into `dev`. CI must pass.
4. Merge with a merge commit, not a squash. See the reasons in
   [branching and releases](docs/branching-and-releases.md).

Hotfixes are the exception: branch from `main`, never from `dev`.