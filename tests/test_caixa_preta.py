"""Casos de caixa preta (seção 2.4 do relatório).

Derivados da especificação (regras do CPF e do CNPJ), sem olhar o código:
partição de equivalência (EQ-*) e análise de valor limite (VL-*).
Os documentos nos limites do resto foram calculados por
docs/oraculo_valores_limite.py, que não usa o pacote validador/.
"""
import pytest

from validador import cnpj, cpf

# ======================================================== partição de equivalência: CPF
@pytest.mark.parametrize(
    "numero",
    [
        pytest.param("529.982.247-25", id="EQ-CPF-V1-com-pontuacao"),
        pytest.param("52998224725", id="EQ-CPF-V2-sem-pontuacao"),
        pytest.param("123.456.704-01", id="EQ-CPF-V3-digito-verificador-0"),
    ],
)
def test_cpf_classes_validas_sao_aceitas(numero):
    assert cpf.validar(numero) is True


@pytest.mark.parametrize(
    "entrada",
    [
        pytest.param(None, id="EQ-CPF-I1-none"),
        pytest.param(52998224725, id="EQ-CPF-I1-inteiro"),
        pytest.param("5299822472", id="EQ-CPF-I2-curto"),
        pytest.param("529982247250", id="EQ-CPF-I3-longo"),
        pytest.param("", id="EQ-CPF-I4-vazio"),
        pytest.param("529.982.247-2A", id="EQ-CPF-I5-letra"),
        pytest.param("529/982/247-25", id="EQ-CPF-I5-barra"),
        pytest.param("333.333.333-33", id="EQ-CPF-I6-digitos-iguais"),
        pytest.param("529.982.247-15", id="EQ-CPF-I7-primeiro-digito-errado"),
        pytest.param("529.982.247-26", id="EQ-CPF-I7-segundo-digito-errado"),
    ],
)
def test_cpf_classes_invalidas_sao_recusadas(entrada):
    assert cpf.validar(entrada) is False


# ======================================================== partição de equivalência: CNPJ
@pytest.mark.parametrize(
    "numero",
    [
        pytest.param("11.222.333/0001-81", id="EQ-CNPJ-V1-numerico-com-pontuacao"),
        pytest.param("11222333000181", id="EQ-CNPJ-V2-numerico-sem-pontuacao"),
        pytest.param("12.ABC.345/01DE-35", id="EQ-CNPJ-V3-com-letras-exemplo-da-receita"),
        pytest.param("12.abc.345/01de-35", id="EQ-CNPJ-V4-letras-minusculas"),
        pytest.param("11.222.333/0005-05", id="EQ-CNPJ-V5-digito-verificador-0"),
    ],
)
def test_cnpj_classes_validas_sao_aceitas(numero):
    assert cnpj.validar(numero) is True


@pytest.mark.parametrize(
    "entrada",
    [
        pytest.param(None, id="EQ-CNPJ-I1-none"),
        pytest.param(11222333000181, id="EQ-CNPJ-I1-inteiro"),
        pytest.param("1122233300018", id="EQ-CNPJ-I2-curto"),
        pytest.param("112223330001811", id="EQ-CNPJ-I3-longo"),
        pytest.param("", id="EQ-CNPJ-I4-vazio"),
        pytest.param("12.AB@.345/01DE-35", id="EQ-CNPJ-I5-simbolo-na-base"),
        pytest.param("12ABC34501DEA5", id="EQ-CNPJ-I6-letra-nos-digitos-verificadores"),
        pytest.param("77.777.777/7777-77", id="EQ-CNPJ-I7-caracteres-iguais"),
        pytest.param("11.222.333/0001-82", id="EQ-CNPJ-I8-segundo-digito-errado"),
        pytest.param("11.222.333/0001-91", id="EQ-CNPJ-I8-primeiro-digito-errado"),
    ],
)
def test_cnpj_classes_invalidas_sao_recusadas(entrada):
    assert cnpj.validar(entrada) is False


@pytest.mark.xfail(strict=True, reason="F-01: limpar() usa upper() e converte letras Unicode em ASCII")
@pytest.mark.parametrize(
    "entrada",
    [
        pytest.param("12ABı34501DE42", id="F-01-i-turco-sem-ponto"),
        pytest.param("12ABſ34501DE28", id="F-01-s-longo"),
    ],
)
def test_cnpj_com_letra_unicode_e_recusado(entrada):
    """EQ-CNPJ-I9. Hoje falha de propósito (xfail estrito): é o defeito F-01."""
    assert cnpj.validar(entrada) is False


# ======================================================== valor limite: tamanho
@pytest.mark.parametrize(
    "numero, esperado",
    [
        pytest.param("5299822472", False, id="VL-CPF-T1-10-digitos"),
        pytest.param("52998224725", True, id="VL-CPF-T2-11-digitos"),
        pytest.param("529982247250", False, id="VL-CPF-T3-12-digitos"),
    ],
)
def test_cpf_limites_de_tamanho(numero, esperado):
    assert cpf.validar(numero) is esperado


@pytest.mark.parametrize(
    "numero, esperado",
    [
        pytest.param("1122233300018", False, id="VL-CNPJ-T1-13-caracteres"),
        pytest.param("11222333000181", True, id="VL-CNPJ-T2-14-caracteres"),
        pytest.param("112223330001811", False, id="VL-CNPJ-T3-15-caracteres"),
    ],
)
def test_cnpj_limites_de_tamanho(numero, esperado):
    assert cnpj.validar(numero) is esperado


# ======================================================== valor limite: resto da divisão
# Regra: resto 0 ou 1 -> dígito 0; resto 2 -> dígito 9; resto 10 -> dígito 1.
@pytest.mark.parametrize(
    "base, digito",
    [
        pytest.param("158813998", 0, id="VL-CPF-R0"),
        pytest.param("079819331", 0, id="VL-CPF-R1"),
        pytest.param("876804571", 9, id="VL-CPF-R2"),
        pytest.param("698797309", 1, id="VL-CPF-R10"),
    ],
)
def test_cpf_digito_nos_limites_do_resto(base, digito):
    assert cpf.calcular_digito(base) == digito


@pytest.mark.parametrize(
    "base, digito",
    [
        pytest.param("8WI5QA8JWQO9", 0, id="VL-CNPJ-R0"),
        pytest.param("JQK1YLCZ37A7", 0, id="VL-CNPJ-R1"),
        pytest.param("GTVQITBKXUS7", 9, id="VL-CNPJ-R2"),
        pytest.param("2YHM90KV8YEU", 1, id="VL-CNPJ-R10"),
    ],
)
def test_cnpj_digito_nos_limites_do_resto(base, digito):
    assert cnpj.calcular_digito(base) == digito


@pytest.mark.parametrize(
    "numero",
    [
        pytest.param("30048764507", id="VL-CPF-DOC-d1-resto0"),
        pytest.param("62705860207", id="VL-CPF-DOC-d1-resto1"),
        pytest.param("07207547390", id="VL-CPF-DOC-d1-resto2-digito9"),
        pytest.param("22808864213", id="VL-CPF-DOC-d1-resto10-digito1"),
        pytest.param("47428435250", id="VL-CPF-DOC-d2-resto0"),
        pytest.param("29128084560", id="VL-CPF-DOC-d2-resto1"),
        pytest.param("14584210829", id="VL-CPF-DOC-d2-resto2-digito9"),
    ],
)
def test_cpf_completo_nos_limites_do_resto_e_aceito(numero):
    assert cpf.validar(numero) is True


@pytest.mark.parametrize(
    "numero",
    [
        pytest.param("U5DC75MA7BDR03", id="VL-CNPJ-DOC-d1-resto0"),
        pytest.param("HI2524XS6OTU00", id="VL-CNPJ-DOC-d1-resto1"),
        pytest.param("QVY1JEWNY5TQ99", id="VL-CNPJ-DOC-d1-resto2-digito9"),
        pytest.param("1AWC5RRCAFEV14", id="VL-CNPJ-DOC-d1-resto10-digito1"),
        pytest.param("DIPEKA6EO8LY50", id="VL-CNPJ-DOC-d2-resto0"),
        pytest.param("B8HYM8TAB3B940", id="VL-CNPJ-DOC-d2-resto1"),
        pytest.param("U5WXKVKLNB4Z49", id="VL-CNPJ-DOC-d2-resto2-digito9"),
    ],
)
def test_cnpj_completo_nos_limites_do_resto_e_aceito(numero):
    assert cnpj.validar(numero) is True


# ======================================================== valor limite: alfabeto do CNPJ
# Na tabela ASCII: ':' vem logo depois de '9', '@' logo antes de 'A',
# '[' logo depois de 'Z' e '`' logo antes de 'a'.
@pytest.mark.parametrize("caractere", ["0", "9", "A", "Z"], ids=lambda c: f"VL-CNPJ-A1-dentro-{c}")
def test_cnpj_caracteres_nos_limites_do_alfabeto_sao_aceitos_na_base(caractere):
    assert cnpj._tem_formato_de_cnpj(caractere * 2 + "ABC34501DE35") is True


@pytest.mark.parametrize(
    "caractere",
    [
        pytest.param(":", id="VL-CNPJ-A2-depois-do-9"),
        pytest.param("@", id="VL-CNPJ-A3-antes-do-A"),
        pytest.param("[", id="VL-CNPJ-A4-depois-do-Z"),
        pytest.param("`", id="VL-CNPJ-A5-antes-do-a"),
    ],
)
def test_cnpj_vizinhos_do_alfabeto_sao_recusados_na_base(caractere):
    assert cnpj._tem_formato_de_cnpj("12" + caractere + "BC34501DE35") is False


def test_formato_recusa_letra_so_nos_digitos_verificadores():
    """VL-CNPJ-F1. Base válida e letra no 13º caractere: a regra de formato sozinha recusa."""
    assert cnpj._tem_formato_de_cnpj("12ABC34501DEA5") is False
