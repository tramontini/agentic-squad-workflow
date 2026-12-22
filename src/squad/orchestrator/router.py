import re


def risk(text):
    if re.search(
        r"balance|receivable|production|credential|pagament|payment|finance|auth|autentica|permiss|migration|migraç|seguran|security|saldo|recebíve|credencia|produção",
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
