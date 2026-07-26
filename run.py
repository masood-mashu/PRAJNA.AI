"""
PRAJNA - Quick launcher
Starts the backend server. Run from project root.
Usage: python run.py
"""
import os
import sys
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent

def main():
    # Check if data exists
    data_dir = PROJECT_ROOT / "synthetic_data"
    if not data_dir.exists():
        print("[!] No synthetic_data/ found. Generating...")
        subprocess.run([sys.executable, "generate_data.py", "--cases", "5000"],
                       cwd=str(PROJECT_ROOT))

    # Check if DB exists
    db_path = PROJECT_ROOT / "prajna.db"
    if not db_path.exists():
        print("[!] Database not initialized. Will initialize on startup...")

    # Start backend
    print("=" * 60)
    print("  PRAJNA - Crime Intelligence Operating System")
    print("  Karnataka State Police")
    print("=" * 60)
    print()
    print("  Backend:  http://localhost:8000")
    print("  API Docs: http://localhost:8000/docs")
    print("  Frontend: cd frontend && npm run dev")
    print()
    print("=" * 60)

    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

    subprocess.run(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "0.0.0.0", "--port", "8000", "--reload"],
        cwd=str(PROJECT_ROOT)
    )

if __name__ == "__main__":
    main()
