"""Optional multi-user accounts. Passwords are hashed; sessions are revocable."""
import contextvars, hashlib, hmac, re, secrets, sqlite3, threading, time
from contextlib import contextmanager
from . import config
USER=contextvars.ContextVar("ask_user",default=None)
FAMILY=config.env("ASK_FAMILY_MODE","false").lower()=="true"
USERNAME=re.compile(r"[a-z0-9][a-z0-9_-]{1,31}\Z")
attempts={}
attempt_lock=threading.Lock()
def valid(name):
    return isinstance(name,str) and bool(USERNAME.fullmatch(name))
def account_dir():
    u=USER.get()
    return config.DATA/"accounts"/u if u else config.DATA
@contextmanager
def db():
    config.DATA.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(config.DATA/"family.sqlite3",timeout=15)
    c.row_factory=sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")
        c.executescript("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,salt TEXT NOT NULL,hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'member'); CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,name TEXT NOT NULL REFERENCES users(name) ON DELETE CASCADE,expires INTEGER NOT NULL);")
        if "role" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}:c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'member'")
        yield c;c.commit()
    finally:c.close()
def digest(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),600000).hex()
def create(name,password,role="member"):
    if role not in ("owner","member"):raise ValueError("Invalid account role.")
    if not valid(name) or not isinstance(password,str) or not 12<=len(password)<=256:
        raise ValueError("Use a lowercase username (2–32 characters) and a password of at least 12 characters.")
    salt=secrets.token_hex(16)
    with db() as c:
        try:c.execute("INSERT INTO users(name,salt,hash,role) VALUES(?,?,?,?)",(name,salt,digest(password,salt),role))
        except sqlite3.IntegrityError as e:raise ValueError("Username already exists.") from e
def login(name,password,ip):
    if not valid(name) or not isinstance(password,str) or len(password)>256:raise ValueError("Invalid credentials.")
    now=time.monotonic()
    with attempt_lock:
        for k,v in list(attempts.items()):
            if now-v[0]>300:attempts.pop(k,None)
        # Limit per IP and per username to discourage guessing.
        for k,limit in (("ip:"+ip,20),("user:"+name,6)):
            t,count=attempts.get(k,(now,0))
            if count>=limit:raise ValueError("Too many attempts. Try again in five minutes.")
            attempts[k]=(t,count+1)
    with db() as c:
        u=c.execute("SELECT * FROM users WHERE name=?",(name,)).fetchone()
        expected=u["hash"] if u else "0"*64
        calculated=digest(password,u["salt"] if u else "0"*32)
        if not hmac.compare_digest(expected,calculated):raise ValueError("Invalid credentials.")
        c.execute("DELETE FROM sessions WHERE expires<?",(int(time.time()),))
        token=secrets.token_urlsafe(32)
        c.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),name,int(time.time())+86400*7))
    with attempt_lock:attempts.pop("user:"+name,None)
    return token
def authenticate(token):
    if not isinstance(token,str) or len(token)>128 or not token:return None
    with db() as c:
        row=c.execute("SELECT name FROM sessions WHERE token_hash=? AND expires>?",(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
        return row["name"] if row else None
def logout(token):
    with db() as c:c.execute("DELETE FROM sessions WHERE token_hash=?",(hashlib.sha256(token.encode()).hexdigest(),))
def list_users():
    with db() as c:return [r["name"] for r in c.execute("SELECT name FROM users ORDER BY name")]
def reset_password(name,password):
    if not valid(name) or not 12<=len(password)<=256:raise ValueError("Invalid username or password length.")
    salt=secrets.token_hex(16)
    with db() as c:
        if not c.execute("UPDATE users SET salt=?,hash=? WHERE name=?",(salt,digest(password,salt),name)).rowcount:raise ValueError("Unknown account.")
        c.execute("DELETE FROM sessions WHERE name=?",(name,))

def role(name):
    with db() as c:
        r=c.execute("SELECT role FROM users WHERE name=?",(name,)).fetchone()
        return r["role"] if r else None
def user_records():
    with db() as c:return [dict(r) for r in c.execute("SELECT name,role FROM users ORDER BY role DESC,name")]
def revoke(name):
    with db() as c:c.execute("DELETE FROM sessions WHERE name=?",(name,))

def issue_bot_token(name):
    if not valid(name):raise ValueError("Invalid username.")
    with db() as c:
        if not c.execute("SELECT name FROM users WHERE name=?",(name,)).fetchone():raise ValueError("Unknown account.")
        token=secrets.token_urlsafe(32)
        c.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),name,int(time.time())+86400*30))
        return token
