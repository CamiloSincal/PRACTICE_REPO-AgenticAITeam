"""Core logic for splitting a bill. Money is always handled in cents (int)."""


def parse_amount(text):
    """Convert "12,50", "12.5" or "60" into cents (int)."""
    cleaned = text.strip().replace(",", ".")
    whole, sep, fraction = cleaned.partition(".")
    if not whole.isdigit() or (sep and not fraction.isdigit()) or len(fraction) > 2:
        raise ValueError(f"Importe no válido: {text!r}")
    return int(whole) * 100 + int(fraction.ljust(2, "0") or "0")


def split(total, people):
    """Return a dict with the cents each person pays.

    The shares add up exactly to the total: the leftover cents go, one each,
    to the first people in the list.
    """
    if not people:
        raise ValueError("Hace falta al menos una persona")
    share, remainder = divmod(total, len(people))
    return {person: share + (1 if i < remainder else 0)
            for i, person in enumerate(people)}


def format_euros(cents):
    """Format cents as a euro string, e.g. 1250 -> "12,50 €"."""
    return f"{cents // 100},{cents % 100:02d} €"
