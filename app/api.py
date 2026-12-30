"""Web API for the chore tracker."""

from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.chores import ChoreList, Repeat, Status

app = FastAPI(title="Chore tracker")

# One shared list for the whole app. It lives in memory for now,
# so restarting the server clears it.
chore_list = ChoreList()


class ChoreIn(BaseModel):
    """What a client sends to add a chore."""

    name: str
    assignee: str | None = None
    repeat: Repeat = Repeat.NONE


class ChoreOut(BaseModel):
    """What the API sends back for a chore."""

    name: str
    status: Status
    assignee: str
    repeat: Repeat
    completed_on: date | None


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