import sys

from split_bill.cli import main

# On Windows, redirected output defaults to the ANSI code page (cp1252),
# which garbles "€" in UTF-8 terminals. Force UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

sys.exit(main())
