"""Command line interface.

    python -m split_bill [--save] TOTAL PERSON[:WEIGHT] [PERSON[:WEIGHT] ...]
    python -m split_bill --history
"""
import sys
from datetime import datetime

from split_bill import history
from split_bill.core import format_euros, parse_amount, parse_person, split

USAGE = (
    "Uso: python -m split_bill [--save] TOTAL PERSONA[:PESO] [PERSONA[:PESO] ...]\n"
    "     python -m split_bill --history"
)


def format_date(iso_text):
    """Format an ISO date as "17/12/2026 20:30"."""
    return datetime.fromisoformat(iso_text).strftime("%d/%m/%Y %H:%M")


def show_history(path):
    try:
        entries = history.load_history(path)
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    if not entries:
        print("No hay repartos guardados.")
        return 0
    for index, entry in enumerate(entries):
        if index:
            print()
        print(f"{format_date(entry['date'])} - Total: {format_euros(entry['total'])}")
        for share in entry["shares"]:
            print(f"  {share['name']}: {format_euros(share['cents'])}")
    return 0


def main(argv=None, history_path=None, now=None):
    if argv is None:
        argv = sys.argv[1:]
    if history_path is None:
        history_path = history.DEFAULT_PATH
    if argv == ["--history"]:
        return show_history(history_path)
    save = False
    if argv[:1] == ["--save"]:
        save, argv = True, argv[1:]
    if len(argv) < 2 or any(arg in ("--save", "--history") for arg in argv):
        print(USAGE, file=sys.stderr)
        return 2
    try:
        total = parse_amount(argv[0])
        parsed = [parse_person(text) for text in argv[1:]]
        shares = split(total, [name for name, _ in parsed],
                       [weight for _, weight in parsed])
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    for person, cents in shares.items():
        print(f"{person}: {format_euros(cents)}")
    if save:
        try:
            history.save_entry(history.make_entry(total, shares, now), history_path)
        except (ValueError, OSError) as error:
            print(f"No se pudo guardar el reparto: {error}", file=sys.stderr)
            return 1
        print("Reparto guardado en el historial.")
    return 0
