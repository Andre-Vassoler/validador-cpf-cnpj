# Validador de CPF e CNPJ

Projeto A3 — Gestão e Qualidade de Software (2026.2).

Valida, formata e gera CPF e CNPJ, incluindo o **CNPJ alfanumérico** (com letras), que a Receita Federal emite desde julho de 2026. O núcleo (`validador/`) é escrito em Python puro, sem dependências. Sobre ele há um site local: o servidor (`servidor.py`, só biblioteca padrão) e a interface (`web/`). Só os testes usam bibliotecas externas.

## Integrantes

| Nome | RA | Papel no projeto |
| --- | --- | --- |
| André Fiordiluglio Vassoler | 82514529 | Revisor |
| Gabriel Alves Sanguini | 825145555 | Testador |
| Gustavo Henrique Alves | 8261107610 | Desenvolvedor |
| Raekwon Onirele Santos Aleixo | 825162320 | Responsável pela qualidade (SQA) |

## Versões

| Tag | O que tem |
| --- | --- |
| `v0.1.0-alpha` | Versão de 15/11: núcleo do validador e 53 testes, escritos com TDD |
| `v0.9.0-beta` | Versão de 29/11: servidor e site, 178 testes (caixa preta, valor limite e BDD), testes de propriedade e as medições em `docs/evidencias/` |

O repositório foi criado em 29/11 e o histórico foi montado a partir das duas versões: o primeiro commit é a versão de 15/11, e os seguintes acrescentam, por partes, o que foi feito até 29/11. As branches seguem o Git Flow adaptado: as mudanças entram pela `develop` e chegam à `main` por merge.

## Como rodar

Precisa de Python 3.10 ou mais novo.

```bash
python -m venv .venv
# Windows:            .venv\Scripts\activate
# Linux ou Mac:       source .venv/bin/activate
pip install -r requirements.txt

pytest                                   # toda a suíte
pytest --cov=validador --cov=servidor    # com cobertura de instruções e ramos
```

Resultado esperado: os testes passam, com 4 marcados como `xfail`. Eles reproduzem o defeito conhecido **F-01** (CNPJ com letra Unicode, como `ı`, é aceito) e somem quando o defeito for corrigido.

## O site

```bash
python servidor.py          # ou: iniciar.bat (Windows) / ./iniciar.sh (Linux e Mac)
```

Abre `http://127.0.0.1:8000/` no navegador. Se a porta estiver ocupada, o servidor tenta a próxima. Ele só aceita conexões da própria máquina e não registra no log o número digitado.

### API (JSON)

| Método e rota | Corpo | Resposta |
| --- | --- | --- |
| `GET /api/status` | — | `{"ok": true}` |
| `POST /api/validar` | `{"tipo": "cpf" ou "cnpj", "numero": "..."}` | `valido`, `motivo` e `conta` (pesos, soma, resto e dígito de cada dígito verificador) |
| `POST /api/formatar` | `{"tipo": ..., "numero": "..."}` | `formatado` |
| `POST /api/gerar` | `{"tipo": ..., "alfanumerico": true ou false}` | `numero` e `formatado` |

Limites: corpo de até 4096 bytes e número de até 64 caracteres.

## Como usar o pacote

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
```

## Estrutura

```
validador/cpf.py                 regras do CPF
validador/cnpj.py                regras do CNPJ (numérico e alfanumérico)
servidor.py                      servidor local e API (explica o motivo e mostra a conta)
web/                             interface: index.html, style.css, app.js
features/validador.feature       cenários BDD em português (Gherkin)
tests/test_cpf.py                testes do CPF (TDD, primeira etapa)
tests/test_cnpj.py               testes do CNPJ (TDD, primeira etapa)
tests/test_caixa_preta.py        partição de equivalência e valor limite
tests/test_servidor.py           API e servidor HTTP de verdade
tests/test_bdd.py                executa os cenários de features/
tests/test_propriedades.py       testes de propriedade (Hypothesis) com oráculo independente
tests/conftest.py                semente fixa do sorteio (testes repetíveis)
docs/oraculo_valores_limite.py   calcula os casos limite sem usar o pacote
docs/experimento/                análise do poder de detecção da regra (entregável 10)
docs/evidencias/                 saída das medições citadas no relatório
iniciar.bat, iniciar.sh          atalhos para subir o site
```

## Medições de qualidade

```bash
pytest --cov=validador --cov=servidor --cov-branch   # cobertura
radon cc -s -a validador/ servidor.py                # complexidade ciclomática
ruff check .                                         # análise estática
mutmut run && mutmut results                         # mutation testing (Linux, Mac ou WSL)
python docs/experimento/analise_regra_mod11.py       # poder de detecção do dígito verificador
```

`radon`, `ruff` e `mutmut==3.8.1` não estão no `requirements.txt` porque só servem para medir: `pip install radon ruff mutmut==3.8.1`.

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
