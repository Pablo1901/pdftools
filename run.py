"""Start PDF Tools.

Usage:
    python run.py [file.pdf]
"""

from __future__ import annotations

import sys
from pathlib import Path

# Running from a source checkout should not require an editable install.
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pdftools.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
