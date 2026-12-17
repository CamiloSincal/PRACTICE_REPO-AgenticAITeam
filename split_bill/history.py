"""Read and write the history of saved splits (a JSON file).

Each entry looks like:
    {"date": "2026-12-17T20:30:00", "total": 6000,
     "shares": [{"name": "Ana", "cents": 1500}, ...]}
Money is stored in cents (int). Shares are a list to keep the people's order.
"""
import json
import os
import tempfile
from datetime import datetime

DEFAULT_PATH = "history.json"


def make_entry(total, shares, now=None):
    """Build a history entry from a total in cents and a {name: cents} dict."""
    if now is None:
        now = datetime.now()
    return {
        "date": now.isoformat(timespec="seconds"),
        "total": total,
        "shares": [{"name": name, "cents": cents} for name, cents in shares.items()],
    }


def _is_cents(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_entry(entry):
    if not isinstance(entry, dict):
        return False
    if not isinstance(entry.get("date"), str) or not _is_cents(entry.get("total")):
        return False
    try:
        datetime.fromisoformat(entry["date"])
    except ValueError:
        return False
    shares = entry.get("shares")
    if not isinstance(shares, list):
        return False
    return all(
        isinstance(share, dict)
        and isinstance(share.get("name"), str)
        and _is_cents(share.get("cents"))
        for share in shares
    )


def load_history(path=DEFAULT_PATH):
    """Return the list of saved entries. A missing file means an empty history."""
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError(f"El historial {path!r} está dañado: no es un JSON válido.")
    if not isinstance(data, list) or not all(_is_valid_entry(e) for e in data):
        raise ValueError(f"El historial {path!r} está dañado: formato inesperado.")
    return data


def save_entry(entry, path=DEFAULT_PATH):
    """Append an entry to the history file, writing it atomically."""
    entries = load_history(path)
    entries.append(entry)
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".history-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(entries, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
