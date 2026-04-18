"""Run the Veris AI simulation suite and print a report."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.testing import veris_runner


def main() -> int:
    report = veris_runner.run_suite()
    print(veris_runner.format_report(report))
    return 0 if report.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
