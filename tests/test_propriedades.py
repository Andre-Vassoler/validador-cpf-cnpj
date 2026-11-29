"""Testes baseados em propriedades (Hypothesis) - entregável 10, carta "Teste além da cobertura".

Em vez de escolher exemplos à mão, cada teste descreve uma PROPRIEDADE que precisa valer para
qualquer entrada, e o Hypothesis sorteia centenas de entradas tentando derrubá-la. Quando acha
uma que derruba, ele a reduz ao menor contraexemplo possível.

O resultado do pacote é comparado com um ORÁCULO independente (a regra pública do CPF e do CNPJ,
escrita de novo aqui, sem importar validador/). Assim o teste não fica circular.

Usa só cpf.validar() e cnpj.validar(), que já existem no pacote.
Semente fixa (derandomize=True): toda execução sorteia as mesmas entradas, como o resto da suíte.

Requer: pip install hypothesis   (acrescentar ao requirements.txt)
"""
from __future__ import annotations

import string
import sys
import unicodedata

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from validador import cnpj, cpf

CONFIG = settings(derandomize=True, max_examples=400, deadline=None, database=None)

# ----------------------------------------------------------------------------- oráculo
PESOS_CPF_1, PESOS_CPF_2 = list(range(10, 1, -1)), list(range(11, 1, -1))
PESOS_CNPJ_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
PESOS_CNPJ_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
DIGITOS = string.digits
ALFANUM = string.digits + string.ascii_uppercase


def _dv(soma: int) -> int:
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def _dvs(base: str, p1: list[int], p2: list[int]) -> str:
    v = [ord(c) - 48 for c in base]  # regra da Receita: código ASCII menos 48
    d1 = _dv(sum(a * b for a, b in zip(v, p1)))
    d2 = _dv(sum(a * b for a, b in zip(v + [d1], p2)))
    return f"{d1}{d2}"


def oraculo_cpf(doc: str) -> bool:
    if not (len(doc) == 11 and doc.isascii() and doc.isdigit()) or len(set(doc)) == 1:
        return False
    return doc[9:] == _dvs(doc[:9], PESOS_CPF_1, PESOS_CPF_2)


def oraculo_cnpj(doc: str) -> bool:
    if not (len(doc) == 14 and doc.isascii()):
        return False
    doc = doc.upper()
    if any(c not in ALFANUM for c in doc[:12]) or any(c not in DIGITOS for c in doc[12:]):
        return False
    if len(set(doc)) == 1:
        return False
    return doc[12:] == _dvs(doc[:12], PESOS_CNPJ_1, PESOS_CNPJ_2)


# --------------------------------------------------------------------------- estratégias
# Caracteres "armadilha": parecem válidos para funções do Python que entendem Unicode.
#  - viram ASCII com upper()  (classe do defeito F-01; ver docs/experimento/analise_regra_mod11.py)
VIRAM_ASCII = "ßıſﬀﬁﬂﬃﬄﬅﬆ"
#  - são "dígitos" para str.isdigit() sem serem 0-9 ASCII (árabe, devanágari, largura total,
#    matemático, sobrescrito, em círculo...). int() aceita alguns e quebra com outros.
DIGITOS_UNICODE: dict[int, list[str]] = {}
for _cp in range(0x80, sys.maxunicode + 1):
    _ch = chr(_cp)
    if _ch.isdigit():
        DIGITOS_UNICODE.setdefault(unicodedata.digit(_ch), []).append(_ch)
#  - letras fora do ASCII que passam em str.isalnum()
LETRAS_UNICODE = "ÁÉÇãéÑＡＢ"
TROCAS = st.one_of(
    st.sampled_from(string.printable.strip() + string.ascii_lowercase
                    + VIRAM_ASCII + "٣٥۷५５𝟓²③" + LETRAS_UNICODE),
    st.characters(),
)


@st.composite
def cpf_valido(draw) -> str:
    base = draw(st.text(DIGITOS, min_size=9, max_size=9))
    doc = base + _dvs(base, PESOS_CPF_1, PESOS_CPF_2)
    return doc if len(set(doc)) > 1 else "52998224725"


@st.composite
def cnpj_valido(draw, alfabeto: str = ALFANUM) -> str:
    base = draw(st.text(alfabeto, min_size=12, max_size=12))
    doc = base + _dvs(base, PESOS_CNPJ_1, PESOS_CNPJ_2)
    return doc if len(set(doc)) > 1 else "12ABC34501DE35"


@st.composite
def com_uma_troca(draw, documento):
    doc = draw(documento)
    i = draw(st.integers(0, len(doc) - 1))
    return doc[:i] + draw(TROCAS) + doc[i + 1:]


# ------------------------------------------------------------------ P1: nunca quebra
@CONFIG
@given(st.text(max_size=20))
def test_p1_validar_nunca_quebra(texto):
    """Confiabilidade (ISO 25010): qualquer texto digitado gera True ou False, nunca exceção."""
    assert cpf.validar(texto) in (True, False)
    assert cnpj.validar(texto) in (True, False)


# ----------------------------------------------------- P2: concorda com o oráculo
@CONFIG
@given(com_uma_troca(cpf_valido()))
def test_p2_cpf_concorda_com_oraculo(doc):
    assert cpf.validar(doc) == oraculo_cpf(doc), f"divergência em {doc!r}"


@CONFIG
@given(com_uma_troca(cnpj_valido()))
def test_p2_cnpj_concorda_com_oraculo(doc):
    assert cnpj.validar(doc) == oraculo_cnpj(doc), f"divergência em {doc!r}"


F01 = pytest.mark.xfail(strict=True, reason="F-01: cnpj.limpar() usa upper() antes de conferir o formato")


@F01
@CONFIG
@given(st.data())
def test_p2_cnpj_ligaduras_nao_viram_cnpj(data):
    """Variante do F-01: "ﬃ".upper() == "FFI". Um texto de 12 caracteres pode virar um CNPJ
    válido de 14 depois do upper(). O oráculo recusa porque não é ASCII."""
    lig = data.draw(st.sampled_from([c for c in VIRAM_ASCII if len(c.upper()) > 1]))
    pos = data.draw(st.integers(0, 12 - len(lig.upper())))
    resto = data.draw(st.text(ALFANUM, min_size=12 - len(lig.upper()),
                              max_size=12 - len(lig.upper())))
    base = resto[:pos] + lig.upper() + resto[pos:]
    entrada = (base + _dvs(base, PESOS_CNPJ_1, PESOS_CNPJ_2)).replace(lig.upper(), lig, 1)
    assert cnpj.validar(entrada) is False, f"aceitou {entrada!r}"


@CONFIG
@given(cpf_valido(), st.data())
def test_p2_cpf_digito_unicode_de_mesmo_valor_e_recusado(doc, data):
    """Trocar um dígito por um "dígito" Unicode de mesmo valor (ex.: 5 por ٥ ou ５) deixa a conta
    igual. O validador precisa recusar, e sem levantar exceção (int("²") quebra)."""
    i = data.draw(st.integers(0, 10))
    falso = data.draw(st.sampled_from(DIGITOS_UNICODE[int(doc[i])]))
    entrada = doc[:i] + falso + doc[i + 1:]
    assert cpf.validar(entrada) is False, f"aceitou {entrada!r}"


@F01
@CONFIG
@given(cnpj_valido(), st.data())
@example("12ABC34501DE35", None)
def test_p2_cnpj_letra_unicode_que_vira_ascii_e_recusada(doc, data):
    """Classe inteira do F-01: ı.upper() == "I" e ſ.upper() == "S". Monta um CNPJ válido com a
    letra ASCII e entrega ao validador a versão com a letra Unicode. Tem que recusar."""
    if data is None:
        entrada = "12ABı34501DE42"
    else:
        falsa = data.draw(st.sampled_from([c for c in VIRAM_ASCII if len(c.upper()) == 1]))
        i = data.draw(st.integers(0, 11))
        base = doc[:i] + falsa.upper() + doc[i + 1:12]
        valido = base + _dvs(base, PESOS_CNPJ_1, PESOS_CNPJ_2)
        entrada = valido[:i] + falsa + valido[i + 1:]
    assert cnpj.validar(entrada) is False, f"aceitou {entrada!r}"


# --------------------------------------------- P3: formato com pontuação é aceito
@CONFIG
@given(cpf_valido())
def test_p3_cpf_formatado_e_aceito(doc):
    assert cpf.validar(f"{doc[:3]}.{doc[3:6]}.{doc[6:9]}-{doc[9:]}")


@CONFIG
@given(cnpj_valido())
def test_p3_cnpj_formatado_e_aceito_tambem_em_minusculas(doc):
    fmt = f"{doc[:2]}.{doc[2:5]}.{doc[5:8]}/{doc[8:12]}-{doc[12:]}"
    assert cnpj.validar(fmt)
    assert cnpj.validar(fmt.lower())


# ------------------------------------- P4: limite conhecido da regra oficial (contrato)
CLASSES_MOD11 = {}
for _c in ALFANUM:
    CLASSES_MOD11.setdefault((ord(_c) - 48) % 11, []).append(_c)


@CONFIG
@given(cnpj_valido(), st.data())
@example("12ABC34501DE35", None)  # D -> O continua válido
def test_p4_troca_na_mesma_classe_mod11_continua_valida(doc, data):
    """A regra da Receita NÃO detecta a troca entre caracteres com o mesmo valor módulo 11
    (ex.: D e O, 0 e Q, A e 6). Isso não é defeito do pacote: é limite da regra. O teste fixa
    o contrato: o pacote deve aceitar o mesmo que a Receita aceita, nem mais nem menos."""
    if data is None:
        trocado = "12ABC34501OE35"
    else:
        i = data.draw(st.integers(0, 11))
        irmaos = [c for c in CLASSES_MOD11[(ord(doc[i]) - 48) % 11] if c != doc[i]]
        trocado = doc[:i] + data.draw(st.sampled_from(irmaos)) + doc[i + 1:]
    assert oraculo_cnpj(trocado)
    assert cnpj.validar(trocado)
