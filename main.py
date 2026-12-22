"""Grader entrypoint: hand the bind receipt to /output unchanged."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    out = Path("/output")
    out.mkdir(parents=True, exist_ok=True)
    receipt = ROOT / "PREDICTED.json"
    if not receipt.exists():
        raise SystemExit("PREDICTED.json missing beside main.py")
    shutil.copyfile(receipt, out / "PREDICTED.json")
    print("bind receipt copied to /output/PREDICTED.json")


if __name__ == "__main__":
    main()
