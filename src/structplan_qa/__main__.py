"""Allow running the package via ``python -m structplan_qa``."""

import sys

from structplan_qa.cli import main

if __name__ == "__main__":
    sys.exit(main())
