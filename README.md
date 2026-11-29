# Validador de CPF e CNPJ

Projeto A3 — Gestão e Qualidade de Software (2026.2).

Valida, formata e gera CPF e CNPJ, incluindo o **CNPJ alfanumérico** (com letras), que a Receita Federal emite desde julho de 2026. É escrito em Python puro, sem dependências: só os testes usam bibliotecas externas.

## Como rodar

Precisa de Python 3.10 ou mais novo.

```bash
python -m venv .venv
# Windows:            .venv\Scripts\activate
# Linux ou Mac:       source .venv/bin/activate
pip install -r requirements.txt

pytest          # roda os 53 testes
pytest --cov    # roda os testes e mostra a cobertura
```

## Como usar

```python
>>> from validador import cpf, cnpj
>>> cpf.validar("529.982.247-25")
True
>>> cpf.validar("529.982.247-26")
False
>>> cnpj.validar("12.ABC.345/01DE-35")     # CNPJ alfanumérico
True
>>> cnpj.formatar("12abc34501de35")
'12.ABC.345/01DE-35'
>>> cpf.gerar()                             # CPF válido aleatório
'52601815906'
```

## Estrutura

```
validador/cpf.py      regras do CPF
validador/cnpj.py     regras do CNPJ (numérico e alfanumérico)
tests/test_cpf.py     testes do CPF
tests/test_cnpj.py    testes do CNPJ
tests/conftest.py     semente fixa do sorteio (testes repetíveis)
docs/evidencias/      saída dos testes em cada etapa
```

## As regras, em resumo

Os dois documentos terminam com 2 **dígitos verificadores**, calculados pelo "módulo 11": cada caractere é multiplicado por um peso, tudo é somado e o resto da divisão por 11 decide o dígito (resto 0 ou 1 → dígito 0; senão → 11 − resto).

| | CPF | CNPJ |
| --- | --- | --- |
| Tamanho | 11 dígitos | 14 caracteres |
| Base | 9 números | 12 letras (A–Z) ou números |
| Pesos | de 10 (ou 11) descendo até 2 | de 2 a 9, da direita para a esquerda, voltando a 2 |
| Valor de cada caractere | o próprio número | código ASCII − 48 (`0`=0 … `9`=9, `A`=17 … `Z`=42) |
| Exemplo válido | 529.982.247-25 | 12.ABC.345/01DE-35 |

A conta completa, passo a passo, está no comentário do topo de `validador/cpf.py` e `validador/cnpj.py`.

## Primeira etapa de testes

São 53 testes unitários com pytest, escritos **antes** do código (TDD).

| O que é testado | Exemplos |
| --- | --- |
| Cálculo dos dígitos verificadores | 529.982.247 → 25 · 12.ABC.345/01DE → 35 · resto menor que 2 → dígito 0 |
| Documentos aceitos | com e sem pontuação, CNPJ com letras, CNPJ com letras minúsculas |
| Documentos recusados | dígito errado, todos os dígitos iguais, tamanho errado, letra no CPF, letra nos dígitos do CNPJ, caractere especial, valor que não é texto |
| Formatação | coloca a pontuação; tamanho errado gera erro |
| Geração | o documento gerado é válido; bases como 000000000 são descartadas |

### Como a etapa aconteceu

As saídas de cada passo estão em `docs/evidencias/`.

| Passo | Resultado | Evidência |
| --- | --- | --- |
| 1. Red: testes escritos antes do código | 51 testes, todos falhando | `1-red-testes-falhando.txt` |
| 2. Green: código escrito | 51 passando, cobertura de 98%: 2 caminhos sem teste (o gerador sortear uma base proibida, como 000000000) | `2-cobertura-98-dois-caminhos-sem-teste.txt` |
| 3. Testes para os 2 caminhos | 53 passando | `3-green-53-testes-passando.txt` |
| 4. Cobertura final | 100% das linhas e dos branches | `4-cobertura-100.txt` |

### Decisões de projeto

- Aceita o documento com ou sem pontuação (`.`, `-`, `/` e espaços).
- CNPJ com letras minúsculas é aceito e convertido para maiúsculas.
- Documento com todos os caracteres iguais (000.000.000-00) é recusado, mesmo passando na conta.
- `formatar()` só confere o formato; quem confere os dígitos é `validar()`.
- Os testes fixam a semente do sorteio (`tests/conftest.py`), para cada execução dar o mesmo resultado.

## Próxima etapa: testar além da cobertura

Cobertura de 100% quer dizer que todo o código rodou durante os testes, não que os testes pegariam um erro. A linha de base com o **mutmut** — que planta pequenos erros no código e vê se algum teste falha — mostra isso:

| Medida | Primeira etapa |
| --- | --- |
| Cobertura de linhas e branches | 100% |
| Erros plantados pelo mutmut | 192 |
| Erros que nenhum teste percebeu | 15 |
| Mutation score | 92,2% |

Três exemplos de erros que passaram:

1. **`resto < 2` virou `resto <= 2`** (CPF e CNPJ). Nenhum teste usa um documento em que o resto dá 2, ou seja, com dígito verificador 9. Com esse erro, CPFs e CNPJs reais com dígito 9 seriam recusados.
2. **`and` virou `or` na conferência de formato do CNPJ.** O teste com `@` falha por outro motivo (o dígito verificador também não bate), então a regra de formato nunca foi testada sozinha.
3. **O gerador alfanumérico passou a gerar só números.** O teste confere se o CNPJ gerado é válido, mas não se ele tem letras.

A lista completa está em `docs/evidencias/5-linha-de-base-mutmut.txt`. Para reproduzir (Linux, Mac ou WSL no Windows — o mutmut não roda direto no Windows):

```bash
pip install mutmut
mutmut run
mutmut results
```

Na próxima etapa entram testes de valor limite e de propriedade (Hypothesis), e o mutmut é rodado de novo para comparar o antes e o depois.
