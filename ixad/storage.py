import sqlite3, json, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from . import config, accounts

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

@contextmanager
def db():
    path = accounts.account_dir()/"assistant.sqlite3" if accounts.USER.get() else config.DB
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        yield con
        con.commit()
    finally:
        con.close()

def init():
    with db() as c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY, title TEXT NOT NULL, mode TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE, role TEXT NOT NULL, content TEXT NOT NULL, provider TEXT, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY, content TEXT NOT NULL, created_at TEXT NOT NULL);
        """)

def conversations():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM conversations ORDER BY updated_at DESC")]

def create_conversation(mode="NEXUS", title="New conversation", cid=None):
    cid = cid or str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT OR IGNORE INTO conversations VALUES(?,?,?,?,?)", (cid, title, mode, now(), now()))
    return cid

def get_conversation(cid):
    with db() as c:
        r = c.execute("SELECT * FROM conversations WHERE id=?", (cid,)).fetchone()
        if not r:
            return None
        out = dict(r)
        out["messages"] = [dict(m) for m in c.execute("SELECT role,content,provider,created_at FROM messages WHERE conversation_id=? ORDER BY id", (cid,))]
        return out

def add_pair(cid, mode, prompt, reply, provider):
    with db() as c:
        r = c.execute("SELECT title FROM conversations WHERE id=?", (cid,)).fetchone()
        if not r:
            raise ValueError("Conversation not found")
        title = r["title"]
        if title == "New conversation":
            title = " ".join(prompt.split())[:58] or title
        c.executemany("INSERT INTO messages(conversation_id,role,content,provider,created_at) VALUES(?,?,?,?,?)",
            [(cid,"user",prompt,None,now()),(cid,"assistant",reply,provider,now())])
        c.execute("UPDATE conversations SET title=?,mode=?,updated_at=? WHERE id=?", (title,mode,now(),cid))

def delete_conversation(cid):
    with db() as c:
        return bool(c.execute("DELETE FROM conversations WHERE id=?", (cid,)).rowcount)

def memories():
    with db() as c:
        return [dict(r) for r in c.execute("SELECT * FROM memories ORDER BY created_at DESC, rowid DESC")]

def remember(content):
    mid = str(uuid.uuid4())
    with db() as c:
        c.execute("INSERT INTO memories VALUES(?,?,?)", (mid, content, now()))
    return mid

def forget(mid):
    with db() as c:
        return bool(c.execute("DELETE FROM memories WHERE id=?", (mid,)).rowcount)

def export():
    return {"conversations": [get_conversation(c["id"]) for c in conversations()], "memories": memories()}
