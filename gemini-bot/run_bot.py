import sys
from chappie.bot import run
if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("chappie", "gemini"):
        raise SystemExit("Usage: python run_bot.py chappie|gemini")
    run(sys.argv[1])
