"""Implementação de REFERÊNCIA com defeitos plantados de propósito (NÃO é o código do grupo).
Usada só para provar que tests/test_propriedades.py reprova código defeituoso (evidência 7)."""
P1, P2 = list(range(10, 1, -1)), list(range(11, 1, -1))
def _dv(s):
    r = s % 11
    return 0 if r < 2 else 11 - r
def limpar(doc):
    return doc.replace(".", "").replace("-", "")
def validar(doc):
    if not isinstance(doc, str):
        return False
    d = limpar(doc)
    if len(d) != 11 or not d.isdigit():
        return False
    if len(set(d)) == 1:
        return False
    n = [int(c) for c in d]
    d1 = _dv(sum(a * b for a, b in zip(n[:9], P1)))
    d2 = _dv(sum(a * b for a, b in zip(n[:9] + [d1], P2)))
    return n[9:] == [d1, d2]
