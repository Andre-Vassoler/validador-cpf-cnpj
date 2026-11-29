"""Validação, formatação e geração de CPF.

O CPF tem 11 dígitos: 9 dígitos de base + 2 dígitos verificadores.
Cada dígito verificador é calculado pelo "módulo 11":

  1. Multiplica cada dígito por um peso. Os pesos começam em 10 (no 1º dígito
     verificador) ou 11 (no 2º) e descem até 2.
  2. Soma tudo e calcula o resto da divisão por 11.
  3. Se o resto for menor que 2, o dígito verificador é 0.
     Senão, o dígito verificador é 11 - resto.

Exemplo com a base 529.982.247:
  1º dígito: 5x10 + 2x9 + 9x8 + 9x7 + 8x6 + 2x5 + 2x4 + 4x3 + 7x2 = 295
             295 dividido por 11 dá resto 9  ->  11 - 9 = 2
  2º dígito: mesma conta sobre 529982247 + 2, com pesos de 11 a 2 = 347
             347 dividido por 11 dá resto 6  ->  11 - 6 = 5
  CPF completo: 529.982.247-25
"""

import random

TAMANHO = 11
DIGITOS = "0123456789"


def limpar(cpf: str) -> str:
    """Remove pontos, traço e espaços: '529.982.247-25' -> '52998224725'."""
    return cpf.replace(".", "").replace("-", "").replace(" ", "")


def _tem_formato_de_cpf(numeros: str) -> bool:
    """Confere se são exatamente 11 caracteres, todos de 0 a 9."""
    return len(numeros) == TAMANHO and all(c in DIGITOS for c in numeros)


def calcular_digito(digitos: str) -> int:
    """Calcula UM dígito verificador a partir dos dígitos recebidos.

    O primeiro peso é a quantidade de dígitos + 1 (10 para 9 dígitos,
    11 para 10 dígitos), e os pesos descem até 2.
    """
    pesos = range(len(digitos) + 1, 1, -1)
    soma = sum(int(digito) * peso for digito, peso in zip(digitos, pesos))
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def calcular_digitos_verificadores(base: str) -> str:
    """Recebe os 9 dígitos de base e devolve os 2 dígitos verificadores."""
    primeiro = calcular_digito(base)
    segundo = calcular_digito(base + str(primeiro))
    return f"{primeiro}{segundo}"


def validar(cpf: str) -> bool:
    """Diz se o CPF é válido. Aceita o número com ou sem pontuação."""
    if not isinstance(cpf, str):
        return False

    numeros = limpar(cpf)
    if not _tem_formato_de_cpf(numeros):
        return False

    # 000.000.000-00, 111.111.111-11 etc. passam na conta, mas não são válidos.
    if len(set(numeros)) == 1:
        return False

    base, digitos_informados = numeros[:9], numeros[9:]
    return digitos_informados == calcular_digitos_verificadores(base)


def formatar(cpf: str) -> str:
    """Coloca pontos e traço: '52998224725' -> '529.982.247-25'.

    Só confere o tamanho; para saber se o CPF é válido, use validar().
    """
    numeros = limpar(cpf)
    if not _tem_formato_de_cpf(numeros):
        raise ValueError(f"O CPF precisa ter {TAMANHO} dígitos: {cpf!r}")
    return f"{numeros[:3]}.{numeros[3:6]}.{numeros[6:9]}-{numeros[9:]}"


def gerar() -> str:
    """Gera um CPF válido aleatório, sem pontuação (útil para testes)."""
    while True:
        base = "".join(random.choice(DIGITOS) for _ in range(9))
        if len(set(base)) > 1:  # evita bases como 000000000
            return base + calcular_digitos_verificadores(base)
