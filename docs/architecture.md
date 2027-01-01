# Architecture

## The pieces

```
phone or browser  --HTTP-->  api.py (FastAPI)  -->  chores.py (the rules)
   index.html     <--JSON--                    <--
                                  |
                                  +-->  storage.py  -->  chores.db (SQLite file)
```

| File | Job | Knows about |
|---|---|---|
| `app/chores.py` | The rules. Names, statuses, assignees, repeats, resets. Pure Python, no web or database code. | nothing else |
| `app/storage.py` | Saves a `ChoreList` to a SQLite file and loads it back. | `chores.py` |
| `app/api.py` | Turns HTTP requests into calls on the rules, and rules errors into HTTP errors. Serves the page. | `chores.py`, `storage.py` |
| `app/static/index.html` | The page people use. Calls the API with JavaScript. | the API only |

The rules know nothing about the web or the database, so they can be tested
alone and reused behind any interface.

## A request, start to finish

Marking "Water trees" done from a phone:

1. The page sends `PUT /chores/Water%20trees/status` with `{"status": "Done"}`.
2. `api.py` checks the request shape. A bad status value is rejected here with a
   422 before any rule runs.
3. `api.py` calls `ChoreList.set_status`. The rules record the completion date.
4. If the chore does not exist, `ChoreNotFoundError` becomes a 404 with the
   rule's own message.
5. On success, `api.py` saves the whole list to the database, then returns the
   updated chore.
6. The page asks for the list again and redraws.

The same pattern applies to every endpoint. The API reference is generated from
the code: run the server and open `/docs`.

## Rules

These are summaries. The tests are the exact source of truth.

- **Names:** cannot be empty, must be unique, and through the API cannot contain
  `/`, because it would break the chore's URL.
- **Assignee:** `None`, an empty string, `none`, `null` and `unassigned` all
  mean "Unassigned". Any other text up to 64 characters is kept. 65 or more is
  rejected.
- **Status:** Not started, In progress or Done. Marking done records the date.
  Moving back to another status clears it.
- **Repeat:** None, Daily, Weekly or Monthly.
- **Reset:** a Done chore that repeats goes back to Not started once today is
  in a later window than the day it was finished. Windows are fixed: a day, an
  ISO week (Monday to Sunday) or a calendar month.
  - Marking an already-done chore done again does not move its schedule.
  - Finishing early is just extra cleaning. It does not count toward the next
    window.
  - A weekly chore finished on a Sunday is due again the next day (Monday).
  - A monthly chore finished on January 31 is due again on February 1.
  - Chores that do not repeat are never reset.
  - Nothing resets chores automatically. `POST /chores/reset` does it on request.

Tests: `tests/test_chores.py` for the rules, `tests/test_api.py` for how they
appear over HTTP.

## Storage

- One SQLite file, located by the `CHORES_DB` setting (default `chores.db`).
- The server loads it once at startup and keeps the list in memory while it runs.
- After every successful change, `ChoreStore.save` replaces all rows in a single
  transaction. A failure partway through leaves the old data intact.
- A lock inside `save` stops two simultaneous requests from overwriting each
  other with an out-of-date copy.
- Unreadable saved data (for example an unknown status) fails loudly at startup
  and is not skipped.
- Creating a `ChoreStore` does not touch the disk. The file appears on first
  load or save.

## The page

- Plain HTML, CSS and JavaScript in one file. No framework, no build step.
- It asks the server for the list every 5 seconds and when the page becomes
  visible again, so two phones stay in step.
- It skips redrawing while a dropdown is open, so a refresh does not close it.
- Chore names are only ever inserted as text, never as HTML. A test fails if
  `innerHTML` appears in the page.
- The people in the assignee dropdown are a list at the top of the script.

## Decisions and why

| Decision | Reason |
|---|---|
| Rules separate from web and storage | Tested without a server or a database. Any interface can sit on top. |
| Fixed calendar windows for resets | "Weekly" means once per calendar week, not 7 days after the last time. Cleaning on Friday does not push the next clean to the following Friday. |
| Manual reset | Version 1 kept the rules open. When to call reset is still undecided. |
| SQLite | Built into Python, one file, no server or account. Plenty for two people. |
| Save the whole list on each change | Simple and safe for a few dozen chores. Row-level SQL is the upgrade if it ever grows. |
| Polling, not push | Simplest thing that keeps two phones in sync. |
| `today` as an optional query parameter | Makes tests deterministic, and lets someone record "I did this yesterday". |

## Known limitations

- No login. Anyone on the same network can use the app.
- One server process. SQLite is not meant for several processes writing one file.
- Chore names cannot contain `/`.
- Resets are manual.
- The assignee choices in the page are fixed.
- No home-screen icon image.