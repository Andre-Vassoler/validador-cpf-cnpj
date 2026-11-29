"""Implementação de REFERÊNCIA com defeitos plantados de propósito (NÃO é o código do grupo).
Usada só para provar que tests/test_propriedades.py reprova código defeituoso (evidência 7)."""
import string
P1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
P2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
ALFANUM = string.digits + string.ascii_uppercase
def _dv(s):
    r = s % 11
    return 0 if r < 2 else 11 - r
def limpar(doc):
    doc = doc.replace(".", "").replace("/", "").replace("-", "")
    return doc.upper()
def validar(doc):
    if not isinstance(doc, str):
        return False
    d = limpar(doc)
    if len(d) != 14 or any(c not in ALFANUM for c in d[:12]) or any(c not in string.digits for c in d[12:]):
        return False
    if len(set(d)) == 1:
        return False
    v = [ord(c) - 48 for c in d[:12]]
    d1 = _dv(sum(a * b for a, b in zip(v, P1)))
    d2 = _dv(sum(a * b for a, b in zip(v + [d1], P2)))
    return d[12:] == f"{d1}{d2}"
