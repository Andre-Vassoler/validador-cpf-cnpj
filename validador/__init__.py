"""Validador de CPF e CNPJ (numérico e alfanumérico).

Uso:
    from validador import cpf, cnpj

    cpf.validar("529.982.247-25")       # True
    cnpj.validar("12.ABC.345/01DE-35")  # True
"""

from . import cnpj, cpf

__all__ = ["cpf", "cnpj"]
