"""Generates sample_data/expenses_2026.csv and sample_data/calendar_2026.ics.

These are clearly labelled SAMPLE inputs so evaluators can test the app end to end.
The app's output is always produced live by the AI from whatever files are loaded.
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "sample_data"
rng = random.Random(2026)

# busier, more stressful months -> more food delivery and late events
STRESS = {1: 1, 2: 2, 3: 3, 4: 0, 5: 1, 6: 0, 7: 0, 8: 2, 9: 3, 10: 0, 11: 2, 12: 3}

rows = []
for month in range(1, 13):
    rows.append((datetime(2026, month, 1), "Rent share", "Housing", 6000))
    rows.append((datetime(2026, month, 3), "Mobile + internet", "Bills", 499))
    for _ in range(2 + STRESS[month] * 3):
        day = rng.randint(1, 28)
        rows.append((datetime(2026, month, day), rng.choice(["Swiggy", "Zomato"]), "Food delivery", rng.randint(180, 520)))
    for _ in range(3):
        rows.append((datetime(2026, month, rng.randint(1, 28)), "Groceries", "Groceries", rng.randint(300, 900)))
    if month >= 7:
        rows.append((datetime(2026, month, 22), "StreamMax subscription", "Subscriptions", 199))
        rows.append((datetime(2026, month, 22), "FlixPlus subscription", "Subscriptions", 149))
    if month == 5:
        rows.append((datetime(2026, 5, 16), "Laptop stand + chair", "Work setup", 4200))
    if month in (4, 10):
        rows.append((datetime(2026, month, 4), "Train ticket home", "Travel", 850))
    if month in (6, 7):
        rows.append((datetime(2026, month, 8), "Running shoes" if month == 6 else "Gym day pass", "Health", 2400 if month == 6 else 300))
rows.sort()
with open(OUT / "expenses_2026.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["date", "description", "category", "amount_inr"])
    for d, desc, cat, amt in rows:
        w.writerow([d.strftime("%Y-%m-%d"), desc, cat, amt])

events = []
def add(start, hours, summary, desc=""):
    events.append((start, start + timedelta(hours=hours), summary, desc))

for month in range(1, 13):
    add(datetime(2026, month, 2, 18), 1.5, "Coding club meetup")
    for _ in range(STRESS[month] * 2):
        day = rng.randint(1, 27)
        add(datetime(2026, month, day, 21), rng.choice([2, 3, 4]), rng.choice(["Assignment deadline sprint", "Group project call", "Study session"]))
    if month in (3, 12):
        for d in (5, 9, 13, 17):
            add(datetime(2026, month, d, 9), 3, "Exam")
    if month in (6, 7, 10):
        for d in (3, 10, 17, 24):
            add(datetime(2026, month, d, 6, 30), 1, "Morning walk")
    if month in (5, 6, 7):
        for d in (4, 11, 18, 25):
            add(datetime(2026, month, d, 10), 8, "Internship")
add(datetime(2026, 9, 6, 10), 24, "Hackathon #1")
add(datetime(2026, 9, 13, 10), 24, "Hackathon #2", "Won 2nd place")
add(datetime(2026, 9, 20, 10), 24, "Hackathon #3")
add(datetime(2026, 4, 5, 8), 6, "Trip home", "Train")
add(datetime(2026, 10, 5, 8), 6, "Trip home for the festival", "Train")
add(datetime(2026, 12, 19, 11, 30), 3, "Main Challenge | Submission", "Closes 2:30 PM. Usage of Gen AI is mandatory.")
events.sort()

lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sample//Year in Review//EN"]
for n, (s, e, summary, desc) in enumerate(events):
    lines += ["BEGIN:VEVENT", f"UID:sample-{n}@example", f"DTSTART:{s:%Y%m%dT%H%M%S}", f"DTEND:{e:%Y%m%dT%H%M%S}",
              f"SUMMARY:{summary}"] + ([f"DESCRIPTION:{desc}"] if desc else []) + ["END:VEVENT"]
lines.append("END:VCALENDAR")
(OUT / "calendar_2026.ics").write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
print(len(rows), "expense rows,", len(events), "events")
