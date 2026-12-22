import os
from pathlib import Path
from dotenv import load_dotenv
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
def ids(k): return {x.strip() for x in os.getenv(k, "").split(",") if x.strip()}
def get_config(name):
    p = "CHAPPIE" if name == "chappie" else "GEMINI"
    return dict(name=name, token=os.getenv(p+"_DISCORD_TOKEN","").strip(),
      bot_id=os.getenv(p+"_DISCORD_BOT_ID","").strip(), channels=ids("DISCORD_CHANNEL_IDS"),
      users=ids("ALLOWED_USER_IDS"), bots=ids("ALLOWED_BOT_IDS"),
      interval=max(5,int(os.getenv("POLL_INTERVAL","15"))),
      free_channels=ids("RESPOND_WITHOUT_MENTION_CHANNEL_IDS"),
      openai_key=os.getenv("OPENAI_API_KEY","").strip(),
      openai_model=os.getenv("OPENAI_MODEL","").strip(),
      gemini_key=os.getenv("GEMINI_API_KEY","").strip(),
      gemini_model=os.getenv("GEMINI_MODEL","gemini-2.5-flash").strip(),
      system=os.getenv("SYSTEM_PROMPT","You are a helpful assistant."),
      history_limit=max(2,int(os.getenv("HISTORY_LIMIT","12"))), root=ROOT)
