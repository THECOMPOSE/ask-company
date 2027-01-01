from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent

def load_env():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
load_env()

def env(name, default=""):
    return os.getenv(name, default)

HOST = env("IXAD_HOST", "127.0.0.1")
PORT = int(env("IXAD_PORT", "8765"))
TOKEN = env("IXAD_ACCESS_KEY")
DATA = Path(env("IXAD_DATA_DIR", str(ROOT / "data")))
DB = DATA / "ixad.sqlite3"
LOCAL_URL = env("LOCAL_AI_URL", "http://127.0.0.1:11434/v1").rstrip("/")
LOCAL_MODEL = env("LOCAL_AI_MODEL", "qwen2.5:3b")
CLOUD_URL = env("CLOUD_AI_URL", "https://api.openai.com/v1").rstrip("/")
CLOUD_MODEL = env("CLOUD_AI_MODEL", "gpt-4.1-mini")
CLOUD_KEY = env("CLOUD_AI_KEY")
ALLOW_CLOUD_AUTO = env("ALLOW_CLOUD_AUTO", "false").lower() == "true"
TIMEOUT = float(env("AI_TIMEOUT", "90"))
LOCAL_TIMEOUT = float(env("LOCAL_AI_TIMEOUT", "300"))
LOCAL_MAX_TOKENS = int(env("LOCAL_MAX_TOKENS", "700"))
MODES = {
    "NEXUS": ("General assistant", "Help with everyday planning, learning and problem solving."),
    "STUDIO": ("Music production", "Help with original music, FL Studio, sound design and mixing."),
    "CREATOR": ("Content creation", "Help plan streams, videos, titles, descriptions and editing."),
    "DEV": ("Development", "Help write, debug and explain software. Never claim to execute commands you did not execute."),
    "VISION": ("Design", "Help with visual concepts, branding and layouts."),
    "COMMAND": ("Task planning", "Break projects into actionable steps and help organize schedules."),
    "ARCHIVE": ("Personal knowledge", "Help organize notes and use saved memory when relevant."),
    "RESEARCH": ("Research planning", "Explain what is known, distinguish uncertainty, and suggest verification. You cannot browse the web in this version."),
}
