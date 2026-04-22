import importlib
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
task = importlib.import_module("app.task_service")


def test_enqueue_pick_done_list() -> None:
    conn = sqlite3.connect(":memory:")
    try:
        task.init_task_table(conn)
        t = task.enqueue_task(conn, photo_id=1, file_path="/tmp/a.jpg", phase="PROCESS")
        assert t.status == "PENDING"

        pending = task.pick_pending_task(conn)
        assert pending is not None
        assert pending.id == t.id

        task.mark_done(conn, t.id)
        pending2 = task.pick_pending_task(conn)
        assert pending2 is None

        rows = task.list_tasks(conn, 10)
        assert len(rows) == 1
        assert rows[0].status == "DONE"
    finally:
        conn.close()
