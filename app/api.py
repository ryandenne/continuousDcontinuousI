"""Web API for the chore tracker."""

from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.chores import ChoreList, ChoreNotFoundError, Repeat, Status
from app.storage import ChoreStore, db_path

# The web page that people open on their phones.
PAGE = Path(__file__).parent / "static" / "index.html"

# Where chores are saved. This does not touch the disk until first used.
store = ChoreStore(db_path())

# One shared list for the whole app. It is kept in memory while the server
# runs, and saved to the database after every change.
chore_list = ChoreList()


@asynccontextmanager
async def lifespan(_app):
    """Runs once when the server starts: load the saved chores."""
    global chore_list
    chore_list = store.load()
    yield


app = FastAPI(title="Chore tracker", lifespan=lifespan)


class ChoreIn(BaseModel):
    """What a client sends to add a chore."""

    name: str
    assignee: str | None = None
    repeat: Repeat = Repeat.NONE


class StatusIn(BaseModel):
    """What a client sends to change a chore's status."""

    status: Status


class AssigneeIn(BaseModel):
    """What a client sends to change who a chore is assigned to."""

    assignee: str | None = None


class ChoreOut(BaseModel):
    """What the API sends back for a chore."""

    name: str
    status: Status
    assignee: str
    repeat: Repeat
    completed_on: date | None


def _not_found(error):
    """Turn a missing-chore error into a 404 response."""
    return HTTPException(status_code=404, detail=str(error))


def _save():
    store.save(chore_list)


def _all_chores():
    found = [chore for status in Status for chore in chore_list.by_status(status)]
    return sorted(found, key=lambda chore: chore.name)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(PAGE)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/chores", response_model=list[ChoreOut])
def list_chores():
    return _all_chores()


@app.post("/chores", response_model=ChoreOut, status_code=201)
def add_chore(body: ChoreIn):
    # A "/" would break the chore's address (/chores/{name}/status), so the
    # chore could be added but never changed.
    if "/" in body.name:
        raise HTTPException(status_code=400, detail="Chore names cannot contain '/'.")
    try:
        chore = chore_list.add(body.name, body.assignee, body.repeat)
    except ValueError as error:
        # Empty name, duplicate name, or assignee name too long.
        raise HTTPException(status_code=400, detail=str(error))
    _save()
    return chore


@app.get("/chores/{name}", response_model=ChoreOut)
def get_chore(name: str):
    try:
        return chore_list.get(name)
    except ChoreNotFoundError as error:
        raise _not_found(error)


# `today` is optional. It lets a client record that a chore was finished on
# a different day, for example "I did this yesterday".
@app.put("/chores/{name}/status", response_model=ChoreOut)
def set_status(name: str, body: StatusIn, today: date | None = None):
    try:
        chore = chore_list.set_status(name, body.status, today)
    except ChoreNotFoundError as error:
        raise _not_found(error)
    _save()
    return chore


@app.put("/chores/{name}/assignee", response_model=ChoreOut)
def set_assignee(name: str, body: AssigneeIn):
    try:
        chore = chore_list.assign(name, body.assignee)
    except ChoreNotFoundError as error:
        raise _not_found(error)
    except ValueError as error:
        # Assignee name too long.
        raise HTTPException(status_code=400, detail=str(error))
    _save()
    return chore


# Resets finished repeating chores whose day, week or month has ended.
# Nothing calls this automatically yet.
@app.post("/chores/reset", response_model=list[ChoreOut])
def reset_due(today: date | None = None):
    reset = chore_list.reset_due(date.today() if today is None else today)
    _save()
    return reset