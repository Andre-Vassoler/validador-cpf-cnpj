"""Primeira etapa de testes do CNPJ (numérico e alfanumérico).

Estes testes foram escritos ANTES do código (TDD): cada um descreve uma regra
que o validador precisa cumprir. Primeiro eles falharam (red), depois o código
foi escrito até todos passarem (green).
"""

import pytest

from validador import cnpj

# ---------------------------------------------------------------------------
# 1. Valor de cada caractere (regra da Receita: código ASCII - 48)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "caractere, valor",
    [("0", 0), ("9", 9), ("A", 17), ("Z", 42)],
)
def test_valor_do_caractere(caractere, valor):
    assert cnpj.valor_do_caractere(caractere) == valor


# ---------------------------------------------------------------------------
# 2. Cálculo dos dígitos verificadores
# ---------------------------------------------------------------------------


def test_calcula_os_digitos_verificadores_de_um_cnpj_numerico():
    # 11.222.333/0001 -> dígitos verificadores 8 e 1 -> 11.222.333/0001-81
    assert cnpj.calcular_digitos_verificadores("112223330001") == "81"


def test_calcula_os_digitos_verificadores_de_um_cnpj_alfanumerico():
    # Exemplo da Receita Federal: 12.ABC.345/01DE -> 35
    assert cnpj.calcular_digitos_verificadores("12ABC34501DE") == "35"


def test_digito_verificador_e_zero_quando_o_resto_da_divisao_e_menor_que_2():
    # Para a base 11.222.333/0005, a soma dá resto 0 na divisão por 11,
    # então o 1º dígito verificador precisa ser 0 (e não 11).
    assert cnpj.calcular_digito("112223330005") == 0


# ---------------------------------------------------------------------------
# 3. CNPJs que devem ser ACEITOS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "numero",
    [
        "11.222.333/0001-81",  # numérico, com pontuação
        "11222333000181",  # numérico, sem pontuação
        "11.222.333/0005-05",  # dígito verificador 0
        "12.ABC.345/01DE-35",  # alfanumérico, com pontuação
        "12ABC34501DE35",  # alfanumérico, sem pontuação
        "12.abc.345/01de-35",  # letras minúsculas são aceitas (viram maiúsculas)
    ],
)
def test_cnpj_valido_e_aceito(numero):
    assert cnpj.validar(numero) is True


# ---------------------------------------------------------------------------
# 4. CNPJs que devem ser RECUSADOS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "numero",
    [
        "11.222.333/0001-82",  # numérico, dígito verificador errado
        "12.ABC.345/01DE-36",  # alfanumérico, dígito verificador errado
    ],
)
def test_cnpj_com_digito_verificador_errado_e_recusado(numero):
    assert cnpj.validar(numero) is False


def test_cnpj_com_letra_nos_digitos_verificadores_e_recusado():
    # Os 2 últimos caracteres são SEMPRE números.
    assert cnpj.validar("12ABC34501DEA5") is False


@pytest.mark.parametrize(
    "numero",
    [
        "1122233300018",  # 13 caracteres
        "112223330001811",  # 15 caracteres
        "",  # vazio
    ],
)
def test_cnpj_com_tamanho_errado_e_recusado(numero):
    assert cnpj.validar(numero) is False


def test_cnpj_com_caractere_especial_e_recusado():
    assert cnpj.validar("12.AB@.345/01DE-35") is False


def test_cnpj_com_todos_os_caracteres_iguais_e_recusado():
    assert cnpj.validar("00.000.000/0000-00") is False


@pytest.mark.parametrize("valor", [None, 11222333000181])
def test_valor_que_nao_e_texto_e_recusado(valor):
    assert cnpj.validar(valor) is False


# ---------------------------------------------------------------------------
# 5. Formatação
# ---------------------------------------------------------------------------


def test_formata_cnpj_numerico():
    assert cnpj.formatar("11222333000181") == "11.222.333/0001-81"


def test_formata_cnpj_alfanumerico():
    assert cnpj.formatar("12ABC34501DE35") == "12.ABC.345/01DE-35"


def test_formatar_cnpj_com_tamanho_errado_gera_erro():
    with pytest.raises(ValueError):
        cnpj.formatar("1122233300018")


# ---------------------------------------------------------------------------
# 6. Geração (útil para criar dados de teste)
# ---------------------------------------------------------------------------


def test_cnpj_numerico_gerado_e_valido_e_so_tem_numeros():
    gerado = cnpj.gerar()
    assert cnpj.validar(gerado) is True
    assert gerado.isdigit()


def test_cnpj_alfanumerico_gerado_e_valido():
    assert cnpj.validar(cnpj.gerar(alfanumerico=True)) is True


def test_gerador_descarta_base_com_todos_os_caracteres_iguais(monkeypatch):
    # Forçamos o sorteio: primeiro sai 000000000000 (base proibida),
    # depois sai 112223330001. O gerador precisa descartar a primeira.
    sorteios = iter("000000000000" + "112223330001")
    monkeypatch.setattr(cnpj.random, "choice", lambda _: next(sorteios))
    assert cnpj.gerar() == "11222333000181"
