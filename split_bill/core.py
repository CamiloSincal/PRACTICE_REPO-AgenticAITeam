"""Core logic for splitting a bill. Money is always handled in cents (int)."""


def parse_amount(text):
    """Convert "12,50", "12.5" or "60" into cents (int)."""
    cleaned = text.strip().replace(",", ".")
    whole, sep, fraction = cleaned.partition(".")
    if (
        not (whole.isascii() and whole.isdigit())
        or (sep and not (fraction.isascii() and fraction.isdigit()))
        or len(fraction) > 2
    ):
        raise ValueError(f"Importe no válido: {text!r}")
    return int(whole) * 100 + int(fraction.ljust(2, "0") or "0")


def parse_person(text):
    """Parse "Ana" or "Luis:2" into (name, weight). Default weight is 1."""
    name, sep, weight_text = text.rpartition(":")
    if not sep:
        name, weight = text, 1
    else:
        if not (weight_text.isascii() and weight_text.isdigit()) or int(weight_text) <= 0:
            raise ValueError(
                f"Peso no válido en {text!r}: debe ser un número entero mayor que 0.")
        weight = int(weight_text)
    if not name.strip():
        raise ValueError(f"Nombre no válido en {text!r}: no puede estar vacío.")
    return name, weight


def split(total, people, weights=None):
    """Return a dict with the cents each person pays, in list order.

    Largest remainder method with integers only: the shares add up exactly to
    the total; leftover cents go one each to the largest remainders, ties
    going to whoever comes first in the list.
    """
    if not people:
        raise ValueError("Hace falta al menos una persona")
    if weights is None:
        weights = [1] * len(people)
    if len(weights) != len(people):
        raise ValueError("Debe haber un peso por cada persona")
    if any(weight <= 0 for weight in weights):
        raise ValueError("Los pesos deben ser mayores que 0")
    seen = set()
    for person in people:
        if person in seen:
            raise ValueError(f"Persona repetida: {person!r}")
        seen.add(person)
    weight_sum = sum(weights)
    shares = [total * w // weight_sum for w in weights]
    remainders = [total * w % weight_sum for w in weights]
    leftover = total - sum(shares)
    order = sorted(range(len(people)), key=lambda i: (-remainders[i], i))
    for i in order[:leftover]:
        shares[i] += 1
    return dict(zip(people, shares))


def format_euros(cents):
    """Format cents as a euro string, e.g. 1250 -> "12,50 €"."""
    return f"{cents // 100},{cents % 100:02d} €"
