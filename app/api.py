"""Web API for the chore tracker."""

from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.chores import ChoreList, ChoreNotFoundError, Repeat, Status

app = FastAPI(title="Chore tracker")

# One shared list for the whole app. It lives in memory for now,
# so restarting the server clears it.
chore_list = ChoreList()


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


def _all_chores():
    found = [chore for status in Status for chore in chore_list.by_status(status)]
    return sorted(found, key=lambda chore: chore.name)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/chores", response_model=list[ChoreOut])
def list_chores():
    return _all_chores()


@app.post("/chores", response_model=ChoreOut, status_code=201)
def add_chore(body: ChoreIn):
    try:
        return chore_list.add(body.name, body.assignee, body.repeat)
    except ValueError as error:
        # Empty name, duplicate name, or assignee name too long.
        raise HTTPException(status_code=400, detail=str(error))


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
        return chore_list.set_status(name, body.status, today)
    except ChoreNotFoundError as error:
        raise _not_found(error)


@app.put("/chores/{name}/assignee", response_model=ChoreOut)
def set_assignee(name: str, body: AssigneeIn):
    try:
        return chore_list.assign(name, body.assignee)
    except ChoreNotFoundError as error:
        raise _not_found(error)
    except ValueError as error:
        # Assignee name too long.
        raise HTTPException(status_code=400, detail=str(error))


# Resets finished repeating chores whose day, week or month has ended.
# Nothing calls this automatically yet.
@app.post("/chores/reset", response_model=list[ChoreOut])
def reset_due(today: date | None = None):
    return chore_list.reset_due(date.today() if today is None else today)