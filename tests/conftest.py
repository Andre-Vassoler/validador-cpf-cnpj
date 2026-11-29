"""Configurações compartilhadas pelos testes."""

import random

import pytest


@pytest.fixture(autouse=True)
def sorteio_repetivel():
    """Fixa a semente do sorteio antes de cada teste.

    Os geradores de CPF e CNPJ usam números aleatórios. Com a semente fixa,
    cada execução sorteia os mesmos documentos, e o resultado dos testes
    (e do mutmut) é sempre o mesmo.
    """
    random.seed(2026)
