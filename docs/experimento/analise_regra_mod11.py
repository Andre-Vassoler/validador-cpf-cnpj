"""
Experimento de inovação (entregável 10) - análise da própria regra do dígito verificador.

Oráculo independente: implementa a regra pública do CPF e do CNPJ (numérico e
alfanumérico, valor = código ASCII - 48) sem importar o pacote validador/.

O script mede:
  1. Conferência do oráculo com os números já publicados pelo grupo
     (CPF 529.982.247-25: somas 295 e 347; CNPJ 12.ABC.345/01DE-35: soma 459).
  2. Poder de detecção da regra: quantas trocas de 1 caractere e quantas
     inversões de 2 vizinhos passam despercebidas pelos dígitos verificadores.
     Conta exata (programação dinâmica sobre os restos da divisão por 11),
     conferida por uma amostra de força bruta com semente fixa.
  3. Classes de caracteres do CNPJ alfanumérico com o mesmo valor módulo 11.
  4. Caracteres Unicode que viram ASCII ao passar por str.upper() (origem do F-01).

Uso:  python docs/experimento/analise_regra_mod11.py
"""
from __future__ import annotations

import random
import string
import sys
import unicodedata
from collections import Counter

SEMENTE = 20261128

# ---------------------------------------------------------------- regra oficial
PESOS_CPF_1 = list(range(10, 1, -1))            # 10..2 (9 posições)
PESOS_CPF_2 = list(range(11, 1, -1))            # 11..2 (10 posições)
PESOS_CNPJ_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
PESOS_CNPJ_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

DIGITOS = string.digits
ALFANUM = string.digits + string.ascii_uppercase


def valor(c: str) -> int:
    return ord(c) - 48


def dv(soma: int) -> int:
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def dvs(base: str, p1: list[int], p2: list[int]) -> str:
    v = [valor(c) for c in base]
    d1 = dv(sum(a * b for a, b in zip(v, p1)))
    d2 = dv(sum(a * b for a, b in zip(v + [d1], p2)))
    return f"{d1}{d2}"


def oraculo_cpf(doc: str) -> bool:
    if not (isinstance(doc, str) and len(doc) == 11 and doc.isascii() and doc.isdigit()):
        return False
    if len(set(doc)) == 1:
        return False
    return doc[9:] == dvs(doc[:9], PESOS_CPF_1, PESOS_CPF_2)


def oraculo_cnpj(doc: str) -> bool:
    if not (isinstance(doc, str) and len(doc) == 14 and doc.isascii()):
        return False
    doc = doc.upper()
    if any(c not in ALFANUM for c in doc[:12]) or any(c not in DIGITOS for c in doc[12:]):
        return False
    if len(set(doc)) == 1:
        return False
    return doc[12:] == dvs(doc[:12], PESOS_CNPJ_1, PESOS_CNPJ_2)


# ------------------------------------------------------- 1. conferência do oráculo
def conferir_oraculo() -> list[str]:
    linhas = []
    base = "529982247"
    s1 = sum(valor(c) * p for c, p in zip(base, PESOS_CPF_1))
    s2 = sum(valor(c) * p for c, p in zip(base + "2", PESOS_CPF_2))
    assert (s1, s2) == (295, 347), (s1, s2)
    assert oraculo_cpf("52998224725") and not oraculo_cpf("52998224726")
    linhas.append(f"CPF 529.982.247-25: somas {s1} e {s2}, DV {dvs(base, PESOS_CPF_1, PESOS_CPF_2)} (confere)")

    base = "12ABC34501DE"
    s1 = sum(valor(c) * p for c, p in zip(base, PESOS_CNPJ_1))
    assert s1 == 459, s1
    assert dvs(base, PESOS_CNPJ_1, PESOS_CNPJ_2) == "35"
    assert oraculo_cnpj("12ABC34501DE35") and oraculo_cnpj("12abc34501de35")
    assert oraculo_cnpj("11222333000181")
    linhas.append(f"CNPJ 12.ABC.345/01DE-35: soma {s1}, DV 35 (confere)")
    return linhas


# ------------------------------------------- 2. poder de detecção (conta exata)
def _dist_restos(valores_por_pos: list[list[int]], p1: list[int], p2: list[int]) -> Counter:
    """Distribuição conjunta de (soma1 mod 11, soma2 mod 11) das posições dadas."""
    dist = Counter({(0, 0): 1})
    for vals, w1, w2 in valores_por_pos:
        novo = Counter()
        for (r1, r2), n in dist.items():
            for v in vals:
                novo[((r1 + w1 * v) % 11, (r2 + w2 * v) % 11)] += n
        dist = novo
    return dist


def _dv_de_resto(r: int) -> int:
    return 0 if r < 2 else 11 - r


def detecao_exata(n: int, alfabeto: str, p1: list[int], p2: list[int]) -> dict:
    """Conta trocas e inversões não detectadas na base (as n primeiras posições).

    A troca em um dígito verificador é sempre detectada (o DV correto é único),
    e é somada à parte como detectada.
    """
    vals = [valor(c) for c in alfabeto]
    w2_dv1 = p2[n]
    tot_troca = nd_troca = 0
    nd_por_par = Counter()
    for i in range(n):
        outros = [(vals, p1[j], p2[j]) for j in range(n) if j != i]
        dist = _dist_restos(outros, p1, p2)
        for (r1, r2b), cont in dist.items():
            for a in vals:
                s1 = r1 + p1[i] * a
                d1 = _dv_de_resto(s1 % 11)
                d2 = _dv_de_resto((r2b + p2[i] * a + w2_dv1 * d1) % 11)
                for b in vals:
                    if b == a:
                        continue
                    tot_troca += cont
                    s1b = r1 + p1[i] * b
                    d1b = _dv_de_resto(s1b % 11)
                    if d1b != d1:
                        continue
                    d2b = _dv_de_resto((r2b + p2[i] * b + w2_dv1 * d1) % 11)
                    if d2b == d2:
                        nd_troca += cont
                        nd_por_par[(a, b)] += cont
    # inversão de vizinhos dentro da base
    tot_inv = nd_inv = 0
    for i in range(n - 1):
        outros = [(vals, p1[j], p2[j]) for j in range(n) if j not in (i, i + 1)]
        dist = _dist_restos(outros, p1, p2)
        for (r1, r2b), cont in dist.items():
            for a in vals:
                for b in vals:
                    if a == b:
                        continue
                    tot_inv += cont
                    s1 = r1 + p1[i] * a + p1[i + 1] * b
                    s1x = r1 + p1[i] * b + p1[i + 1] * a
                    d1, d1x = _dv_de_resto(s1 % 11), _dv_de_resto(s1x % 11)
                    if d1 != d1x:
                        continue
                    d2 = _dv_de_resto((r2b + p2[i] * a + p2[i + 1] * b + w2_dv1 * d1) % 11)
                    d2x = _dv_de_resto((r2b + p2[i] * b + p2[i + 1] * a + w2_dv1 * d1) % 11)
                    if d2 == d2x:
                        nd_inv += cont
    # trocas nos dois DVs: 2 posições x 9 dígitos alternativos, sempre detectadas
    total_bases = len(vals) ** n
    tot_troca_dv = total_bases * 2 * 9
    return {
        "troca_base_total": tot_troca,
        "troca_base_nao_detectada": nd_troca,
        "troca_total_com_dv": tot_troca + tot_troca_dv,
        "inversao_total": tot_inv,
        "inversao_nao_detectada": nd_inv,
        "nd_por_par": nd_por_par,
    }


def amostra_forca_bruta(gerar_base, validar, n_base: int, alfabeto_base: str,
                        p1, p2, qtd: int, semente: int) -> tuple[float, float]:
    """Mesmas taxas por força bruta em documentos sorteados (confere a conta exata)."""
    rnd = random.Random(semente)
    tt = nt = ti = ni = 0
    for _ in range(qtd):
        base = gerar_base(rnd)
        doc = base + dvs(base, p1, p2)
        for i in range(n_base):
            for c in alfabeto_base:
                if c == doc[i]:
                    continue
                tt += 1
                if validar(doc[:i] + c + doc[i + 1:]):
                    nt += 1
        for i in range(n_base - 1):
            if doc[i] == doc[i + 1]:
                continue
            ti += 1
            if validar(doc[:i] + doc[i + 1] + doc[i] + doc[i + 2:]):
                ni += 1
    return nt / tt, ni / ti


# ---------------------------------------------- 3. classes módulo 11 (alfanumérico)
def classes_mod11() -> dict[int, list[str]]:
    cl: dict[int, list[str]] = {}
    for c in ALFANUM:
        cl.setdefault(valor(c) % 11, []).append(c)
    return dict(sorted(cl.items()))


# ------------------------------------------------- 4. Unicode que vira ASCII (F-01)
def unicode_que_vira_ascii() -> list[tuple[str, str, str]]:
    achados = []
    for cp in range(0x80, sys.maxunicode + 1):
        c = chr(cp)
        u = c.upper()
        if u.isascii() and u.isalnum():
            achados.append((f"U+{cp:04X}", unicodedata.name(c, "?"), u))
    return achados


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.2f}%".replace(".", ",")


def main() -> None:
    print("== 1. Conferência do oráculo ==")
    for l in conferir_oraculo():
        print("  " + l)

    casos = [
        ("CPF", 9, DIGITOS, PESOS_CPF_1, PESOS_CPF_2,
         lambda r: "".join(r.choice(DIGITOS) for _ in range(9)), oraculo_cpf),
        ("CNPJ numérico", 12, DIGITOS, PESOS_CNPJ_1, PESOS_CNPJ_2,
         lambda r: "".join(r.choice(DIGITOS) for _ in range(12)), oraculo_cnpj),
        ("CNPJ alfanumérico", 12, ALFANUM, PESOS_CNPJ_1, PESOS_CNPJ_2,
         lambda r: "".join(r.choice(ALFANUM) for _ in range(12)), oraculo_cnpj),
    ]
    print("\n== 2. Poder de detecção da regra (conta exata) ==")
    resultados = {}
    for nome, n, alf, p1, p2, gerar, validar in casos:
        r = detecao_exata(n, alf, p1, p2)
        resultados[nome] = r
        bf_t, bf_i = amostra_forca_bruta(gerar, validar, n, alf, p1, p2, 3000, SEMENTE)
        print(f"  {nome}:")
        print(f"    troca de 1 caractere na base: {r['troca_base_nao_detectada']:,} de "
              f"{r['troca_base_total']:,} não detectadas = "
              f"{pct(r['troca_base_nao_detectada'], r['troca_base_total'])}"
              f"  (amostra força bruta: {100*bf_t:.2f}%)")
        print(f"    troca de 1 caractere em qualquer posição (com DVs): "
              f"{pct(r['troca_base_nao_detectada'], r['troca_total_com_dv'])}")
        print(f"    inversão de vizinhos na base: {r['inversao_nao_detectada']:,} de "
              f"{r['inversao_total']:,} = {pct(r['inversao_nao_detectada'], r['inversao_total'])}"
              f"  (amostra força bruta: {100*bf_i:.2f}%)")

    print("\n== 3. Classes módulo 11 do CNPJ alfanumérico ==")
    for resto, chars in classes_mod11().items():
        print(f"  resto {resto:2d}: {' '.join(chars)}")
    # troca entre caracteres da mesma classe: nunca detectada
    alfa = resultados["CNPJ alfanumérico"]["nd_por_par"]
    base_total = len(ALFANUM) ** 11  # documentos por par (a,b) numa posição
    sempre = sorted({(chr(a + 48), chr(b + 48)) for (a, b), c in alfa.items()
                     if c == base_total * 12 and a < b})
    print(f"  pares que nunca são detectados em nenhuma posição: {len(sempre)}")
    print("   ", ", ".join(f"{a}<->{b}" for a, b in sempre))
    # exemplos concretos
    ex = "12ABC34501DE35"
    for de, para in (("D", "O"), ("A", "6"), ("0", "Q")):
        i = ex.index(de)
        outro = ex[:i] + para + ex[i + 1:]
        print(f"  {ex} -> {outro}: válido? {oraculo_cnpj(outro)}")

    print("\n== 4. Caracteres Unicode que viram ASCII com upper() ==")
    u = unicode_que_vira_ascii()
    print(f"  Python {sys.version.split()[0]}, Unicode {unicodedata.unidata_version}: {len(u)} caracteres")
    for cp, nome, up in u:
        print(f"    {cp} {nome} -> {up!r} (tamanho {len(up)})")


if __name__ == "__main__":
    main()
