import sqlite3, json, datetime, os

DB_PATH = "memory/agent.db"
os.makedirs("memory", exist_ok=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id         INTEGER PRIMARY KEY,
                goal       TEXT,
                chat_id    INTEGER,
                status     TEXT DEFAULT 'running',
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS steps (
                id          INTEGER PRIMARY KEY,
                task_id     INTEGER,
                step_num    INTEGER,
                tool        TEXT,
                args_json   TEXT,
                result_json TEXT,
                status      TEXT,
                executed_at TEXT
            );
        """)

def save_task(goal: str, chat_id: int) -> int:
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (goal, chat_id, created_at) VALUES (?,?,?)",
            (goal, chat_id, datetime.datetime.now().isoformat())
        )
        return cur.lastrowid

def update_task_status(task_id: int, status: str):
    with get_db() as conn:
        conn.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))

def save_step(task_id, step_num, tool, args, result, status="done"):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO steps VALUES (NULL,?,?,?,?,?,?,?)",
            (task_id, step_num, tool, json.dumps(args),
             json.dumps(result), status, datetime.datetime.now().isoformat())
        )

def get_recent_tasks(limit=5):
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()

init_db()
