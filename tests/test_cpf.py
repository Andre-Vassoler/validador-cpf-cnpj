"""Primeira etapa de testes do CPF.

Estes testes foram escritos ANTES do código (TDD): cada um descreve uma regra
que o validador precisa cumprir. Primeiro eles falharam (red), depois o código
foi escrito até todos passarem (green).
"""

import pytest

from validador import cpf

# ---------------------------------------------------------------------------
# 1. Cálculo dos dígitos verificadores
# ---------------------------------------------------------------------------


def test_calcula_os_digitos_verificadores_de_um_cpf_conhecido():
    # 529.982.247 -> dígitos verificadores 2 e 5 -> 529.982.247-25
    assert cpf.calcular_digitos_verificadores("529982247") == "25"


def test_digito_verificador_e_zero_quando_o_resto_da_divisao_e_menor_que_2():
    # Para a base 123.456.704, a soma dá resto 0 na divisão por 11,
    # então o 1º dígito verificador precisa ser 0 (e não 11).
    assert cpf.calcular_digito("123456704") == 0


# ---------------------------------------------------------------------------
# 2. CPFs que devem ser ACEITOS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "numero",
    [
        "52998224725",  # só números
        "529.982.247-25",  # com pontuação
        "111.444.777-35",
        "123.456.704-01",  # dígito verificador 0
    ],
)
def test_cpf_valido_e_aceito(numero):
    assert cpf.validar(numero) is True


# ---------------------------------------------------------------------------
# 3. CPFs que devem ser RECUSADOS
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "numero",
    [
        "529.982.247-26",  # 2º dígito verificador errado
        "529.982.247-15",  # 1º dígito verificador errado
    ],
)
def test_cpf_com_digito_verificador_errado_e_recusado(numero):
    assert cpf.validar(numero) is False


@pytest.mark.parametrize(
    "numero",
    ["000.000.000-00", "111.111.111-11", "999.999.999-99"],
)
def test_cpf_com_todos_os_digitos_iguais_e_recusado(numero):
    # Esses números "passam na conta", mas a Receita não os considera válidos.
    assert cpf.validar(numero) is False


@pytest.mark.parametrize(
    "numero",
    [
        "5299822472",  # 10 dígitos
        "529982247250",  # 12 dígitos
        "",  # vazio
    ],
)
def test_cpf_com_tamanho_errado_e_recusado(numero):
    assert cpf.validar(numero) is False


@pytest.mark.parametrize("numero", ["529.982.247-2A", "abc.def.ghi-jk"])
def test_cpf_com_letras_e_recusado(numero):
    assert cpf.validar(numero) is False


@pytest.mark.parametrize("valor", [None, 52998224725])
def test_valor_que_nao_e_texto_e_recusado(valor):
    assert cpf.validar(valor) is False


# ---------------------------------------------------------------------------
# 4. Formatação
# ---------------------------------------------------------------------------


def test_formata_cpf_com_pontos_e_traco():
    assert cpf.formatar("52998224725") == "529.982.247-25"


def test_formatar_cpf_ja_formatado_mantem_o_formato():
    assert cpf.formatar("529.982.247-25") == "529.982.247-25"


def test_formatar_cpf_com_tamanho_errado_gera_erro():
    with pytest.raises(ValueError):
        cpf.formatar("5299822472")


# ---------------------------------------------------------------------------
# 5. Geração (útil para criar dados de teste)
# ---------------------------------------------------------------------------


def test_cpf_gerado_e_valido():
    assert cpf.validar(cpf.gerar()) is True


def test_cpf_gerado_tem_11_digitos():
    gerado = cpf.gerar()
    assert len(gerado) == 11
    assert gerado.isdigit()


def test_gerador_descarta_base_com_todos_os_digitos_iguais(monkeypatch):
    # Forçamos o sorteio: primeiro sai 000000000 (base proibida),
    # depois sai 529982247. O gerador precisa descartar a primeira.
    sorteios = iter("000000000" + "529982247")
    monkeypatch.setattr(cpf.random, "choice", lambda _: next(sorteios))
    assert cpf.gerar() == "52998224725"
