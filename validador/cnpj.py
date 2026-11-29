"""Validação, formatação e geração de CNPJ, numérico e alfanumérico.

Desde julho de 2026, a Receita Federal também emite CNPJ com letras.
O formato continua com 14 caracteres:
  - os 12 primeiros podem ser letras de A a Z ou números de 0 a 9;
  - os 2 últimos são sempre números (os dígitos verificadores).

Cada dígito verificador é calculado pelo "módulo 11":

  1. Cada caractere vira um número: o código ASCII dele menos 48.
     Assim, '0' a '9' valem 0 a 9, 'A' vale 17, 'B' vale 18, ..., 'Z' vale 42.
  2. Multiplica cada valor por um peso. Os pesos vão de 2 a 9, da DIREITA
     para a esquerda, e voltam para 2 depois do 9.
  3. Soma tudo e calcula o resto da divisão por 11.
     Se o resto for menor que 2, o dígito verificador é 0.
     Senão, o dígito verificador é 11 - resto.

Exemplo da Receita Federal: 12.ABC.345/01DE-35
"""

import random

TAMANHO = 14
DIGITOS = "0123456789"
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CARACTERES_DA_BASE = DIGITOS + LETRAS


def limpar(cnpj: str) -> str:
    """Remove pontos, barra, traço e espaços e passa as letras para maiúsculas.

    '12.abc.345/01de-35' -> '12ABC34501DE35'
    """
    for simbolo in "./- ":
        cnpj = cnpj.replace(simbolo, "")
    return cnpj.upper()


def _tem_formato_de_cnpj(texto: str) -> bool:
    """Confere se são 14 caracteres: 12 letras ou números + 2 números."""
    if len(texto) != TAMANHO:
        return False
    base, digitos = texto[:12], texto[12:]
    return all(c in CARACTERES_DA_BASE for c in base) and all(c in DIGITOS for c in digitos)


def valor_do_caractere(caractere: str) -> int:
    """Valor usado no cálculo: código ASCII - 48 ('0' -> 0, 'A' -> 17)."""
    return ord(caractere) - 48


def calcular_digito(caracteres: str) -> int:
    """Calcula UM dígito verificador a partir dos caracteres recebidos."""
    soma = 0
    peso = 2
    for caractere in reversed(caracteres):  # da direita para a esquerda
        soma += valor_do_caractere(caractere) * peso
        peso = 2 if peso == 9 else peso + 1
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def calcular_digitos_verificadores(base: str) -> str:
    """Recebe os 12 caracteres de base e devolve os 2 dígitos verificadores."""
    primeiro = calcular_digito(base)
    segundo = calcular_digito(base + str(primeiro))
    return f"{primeiro}{segundo}"


def validar(cnpj: str) -> bool:
    """Diz se o CNPJ é válido. Aceita com ou sem pontuação e letras minúsculas."""
    if not isinstance(cnpj, str):
        return False

    texto = limpar(cnpj)
    if not _tem_formato_de_cnpj(texto):
        return False

    # 00.000.000/0000-00 passa na conta, mas não é válido.
    if len(set(texto)) == 1:
        return False

    base, digitos_informados = texto[:12], texto[12:]
    return digitos_informados == calcular_digitos_verificadores(base)


def formatar(cnpj: str) -> str:
    """Coloca a pontuação: '12ABC34501DE35' -> '12.ABC.345/01DE-35'.

    Só confere o formato; para saber se o CNPJ é válido, use validar().
    """
    texto = limpar(cnpj)
    if not _tem_formato_de_cnpj(texto):
        raise ValueError(f"O CNPJ precisa ter {TAMANHO} caracteres: {cnpj!r}")
    return f"{texto[:2]}.{texto[2:5]}.{texto[5:8]}/{texto[8:12]}-{texto[12:]}"


def gerar(alfanumerico: bool = False) -> str:
    """Gera um CNPJ válido aleatório, sem pontuação (útil para testes).

    Com alfanumerico=True, a base pode ter letras e números.
    """
    caracteres = CARACTERES_DA_BASE if alfanumerico else DIGITOS
    while True:
        base = "".join(random.choice(caracteres) for _ in range(12))
        if len(set(base)) > 1:  # evita bases como 000000000000
            return base + calcular_digitos_verificadores(base)
