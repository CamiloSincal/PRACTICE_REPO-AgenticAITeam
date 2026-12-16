"""Command line interface: python -m split_bill TOTAL PERSON [PERSON ...]"""
import sys

from split_bill.core import format_euros, parse_amount, split

USAGE = "Uso: python -m split_bill TOTAL PERSONA [PERSONA ...]"


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) < 2:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        total = parse_amount(argv[0])
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    for person, cents in split(total, argv[1:]).items():
        print(f"{person}: {format_euros(cents)}")
    return 0
