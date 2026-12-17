"""Command line interface: python -m split_bill TOTAL PERSON [PERSON ...]"""
import sys

from split_bill.core import format_euros, parse_amount, parse_person, split

USAGE = "Uso: python -m split_bill TOTAL PERSONA[:PESO] [PERSONA[:PESO] ...]"


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) < 2:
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
    return 0
