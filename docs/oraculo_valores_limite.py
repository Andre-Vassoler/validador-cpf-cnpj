"""Oráculo dos casos de valor limite (seção 2.4 do relatório).

Recalcula, SEM importar o pacote validador/, documentos que caem nas fronteiras
da regra "resto < 2 vira 0" do módulo 11. Os valores impressos aqui são os que
estão escritos em tests/test_caixa_preta.py. Assim o teste não usa o próprio
código para calcular o resultado esperado (oráculo circular, risco 13 do plano).

Uso:  python docs/oraculo_valores_limite.py
"""
import random
import string

SEMENTE = 2026
ALFANUM = string.digits + string.ascii_uppercase


def valor(c):
    return ord(c) - 48  # regra da Receita: código ASCII menos 48


def pesos_cpf(n):
    return list(range(n + 1, 1, -1))


def pesos_cnpj(n):
    pesos, p = [], 2
    for _ in range(n):
        pesos.append(p)
        p = 2 if p == 9 else p + 1
    return list(reversed(pesos))


def resto(texto, pesos):
    return sum(valor(c) * p for c, p in zip(texto, pesos)) % 11


def dv(r):
    return 0 if r < 2 else 11 - r


def documento(base, pesos):
    r1 = resto(base, pesos(len(base)))
    d1 = dv(r1)
    r2 = resto(base + str(d1), pesos(len(base) + 1))
    return base + str(d1) + str(dv(r2)), r1, r2


def bases_por_resto(tamanho, alfabeto, pesos, rnd):
    """Primeira base sorteada para cada resto do 1º dígito: 0, 1, 2 e 10."""
    achadas = {}
    while len(achadas) < 4:
        base = "".join(rnd.choice(alfabeto) for _ in range(tamanho))
        r = resto(base, pesos(tamanho))
        if r in (0, 1, 2, 10) and r not in achadas and len(set(base)) > 1:
            achadas[r] = base
    return dict(sorted(achadas.items()))


def documentos_no_limite(tamanho, alfabeto, pesos, rnd):
    """7 documentos completos: 1º dígito com resto 0, 1, 2 e 10; 2º dígito com resto 0, 1 e 2."""
    alvos = [("1", 0), ("1", 1), ("1", 2), ("1", 10), ("2", 0), ("2", 1), ("2", 2)]
    achados = {}
    while len(achados) < len(alvos):
        base = "".join(rnd.choice(alfabeto) for _ in range(tamanho))
        if len(set(base)) == 1:
            continue
        doc, r1, r2 = documento(base, pesos)
        for qual, r in alvos:
            if (qual, r) not in achados and (r1 if qual == "1" else r2) == r:
                achados[(qual, r)] = doc
                break
    return [(f"d{q}-resto{r}", achados[(q, r)]) for q, r in alvos]


def main():
    rnd = random.Random(SEMENTE)
    print("# CPF: base de 9 dígitos -> resto do 1º dígito")
    for r, base in bases_por_resto(9, string.digits, pesos_cpf, rnd).items():
        print(f"  resto {r:2d}: base {base} -> dígito {dv(r)}")
    print("# CNPJ: base de 12 caracteres (letras e números) -> resto do 1º dígito")
    for r, base in bases_por_resto(12, ALFANUM, pesos_cnpj, rnd).items():
        print(f"  resto {r:2d}: base {base} -> dígito {dv(r)}")
    print("# CPFs completos nos limites do resto")
    for nome, doc in documentos_no_limite(9, string.digits, pesos_cpf, rnd):
        print(f"  {nome}: {doc}")
    print("# CNPJs completos (com letras) nos limites do resto")
    for nome, doc in documentos_no_limite(12, ALFANUM, pesos_cnpj, rnd):
        print(f"  {nome}: {doc}")
    print("# Conferência com os exemplos oficiais")
    print(f"  CPF 529982247 -> {documento('529982247', pesos_cpf)[0]} (esperado 52998224725)")
    print(f"  CNPJ 12ABC34501DE -> {documento('12ABC34501DE', pesos_cnpj)[0]} (esperado 12ABC34501DE35)")


if __name__ == "__main__":
    main()
