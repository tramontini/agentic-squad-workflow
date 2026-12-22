"""Classify task descriptions by operational risk."""

import re


def risk(text, critical_terms=()):
    """Infer a risk level from zero to three, defaulting to standard review."""
    if any(term.casefold() in text.casefold() for term in critical_terms):
        return 3
    if re.search(
        r"\b(?:pix|refunds?|chargebacks?|login|jwt|ledger|settlement|estorno|antecipação|financial)\b|balance|receivable|production|credential|pagament|payment|finance|auth|autentica|permiss|migration|migraç|seguran|security|saldo|recebíve|credencia|produção",
        text,
        re.IGNORECASE,
    ):
        return 3
    if re.fullmatch(
        r"(corrigir |fix )?(spelling|formatting|typo|ortografia|formatação)",
        text,
        re.IGNORECASE,
    ):
        return 0
    if re.match(
        r"(simple bug|documentation|bug simples|docs|documentação)\b",
        text,
        re.IGNORECASE,
    ):
        return 1
    return 2
