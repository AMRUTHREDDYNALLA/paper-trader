"""One-cycle entry point for GitHub Actions. No persistent server is started."""
import os
os.environ.setdefault("RUN_WORKER", "false")
from app import process_cycle

if __name__ == "__main__":
    process_cycle()
