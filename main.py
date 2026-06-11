import sys

from dotenv import load_dotenv
load_dotenv()

from src.pipeline import run

if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print(f"[ERROR] kb-sync failed: {e}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0)
