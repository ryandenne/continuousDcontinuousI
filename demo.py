"""Try the chore list by hand. Run from the repo's top folder: python demo.py"""

from datetime import date, timedelta

from app.chores import ChoreList, Repeat, Status


def show(title, chores):
    print(f"\n{title}")
    for status in Status:
        names = [c.name for c in chores.by_status(status)]
        print(f"  {status.value:<12} {', '.join(names) if names else '-'}")


chores = ChoreList()
chores.add("Water trees", "Ryan", Repeat.WEEKLY)
chores.add("Clean dog bowl", "Rachel", Repeat.DAILY)
chores.add("Vacuum bedroom 1", repeat=Repeat.WEEKLY)
chores.add("Clean gutters")  # one-off: never repeats

monday = date(2026, 12, 21)
for name in ["Water trees", "Clean dog bowl", "Clean gutters"]:
    chores.set_status(name, Status.DONE, today=monday)
chores.set_status("Vacuum bedroom 1", Status.IN_PROGRESS)

show("Monday evening", chores)

reset = chores.reset_due(monday + timedelta(days=1))
show(f"Tuesday (reset: {[c.name for c in reset]})", chores)

reset = chores.reset_due(monday + timedelta(days=7))
show(f"Next Monday (reset: {[c.name for c in reset]})", chores)