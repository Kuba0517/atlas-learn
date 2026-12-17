"""Two bounded, offline executions of the same FIFO worker."""
from contextlib import closing
import json
import sqlite3

GOAL = "Message delivery lab"
CONCEPTS = ("Committed writes", "Acknowledgement loss", "Duplicate handling")


def question(batch):
    return (f"A FIFO queue starts with {batch} distinct messages, M1 through M{batch}. "
            "Each delivery appends one row and commits before sending an acknowledgement (ACK). "
            "A missing ACK immediately puts that message at the back of the queue. "
            "Run A receives every ACK. Run B loses only the first ACK for M1. "
            "Both runs start with an empty table. How many rows are in each table after the queue drains?")


def execute(batch, lose_first):
    queue = list(range(1, batch + 1))
    events = []
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE receipts (message INTEGER)")
        while queue:
            message = queue.pop(0)
            db.execute("INSERT INTO receipts VALUES (?)", (message,))
            db.commit()
            writes = db.execute("SELECT count(*) FROM receipts").fetchone()[0]
            ack = not (lose_first and not events)
            if not ack:
                queue.append(message)
            events.append(dict(message=message, writes=writes, ack=ack, queue=queue.copy()))
    return events


def install(db):
    db.execute("""CREATE TABLE delivery (
        turn INTEGER PRIMARY KEY, batch INTEGER NOT NULL CHECK(batch BETWEEN 2 AND 4), result TEXT)""")
    # Older clients must also be unable to grade a pending prediction.
    db.execute("""CREATE TRIGGER require_prediction BEFORE INSERT ON turns
        WHEN EXISTS (SELECT 1 FROM delivery JOIN turns USING(turn)
                     WHERE id=NEW.id AND result IS NULL)
        BEGIN SELECT RAISE(ABORT, 'Use Atlas 0.3 or later to predict writes first'); END""")


def installed(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='delivery'").fetchone())


def pending(db, turn):
    if installed(db):
        row = db.execute("SELECT batch FROM delivery WHERE turn=? AND result IS NULL", (turn,)).fetchone()
        if row:
            return row[0]


def check(db, turn, batch, counts):
    if not batch or any(n < 0 or n > 99 for n in counts):
        raise ValueError("An open prediction requires two counts from 0 to 99.")
    runs = []
    for predicted, lose_first in zip(counts, (False, True)):
        events = execute(batch, lose_first)
        runs.append(dict(predicted=predicted, actual=events[-1]["writes"], events=events))
    passed = all(run["predicted"] == run["actual"] for run in runs)
    result = dict(turn=turn, batch=batch, runs=runs, passed=passed)
    db.execute("UPDATE delivery SET result=? WHERE turn=?", (json.dumps(result), turn))
    return result


def trace(db, turn):
    if installed(db):
        row = db.execute("""SELECT result FROM delivery WHERE result IS NOT NULL
                         AND (? IS NULL OR turn=?) ORDER BY turn DESC LIMIT 1""", (turn, turn)).fetchone()
        if row:
            return json.loads(row[0])
    raise ValueError("No saved execution for that turn. Submit a prediction first.")
