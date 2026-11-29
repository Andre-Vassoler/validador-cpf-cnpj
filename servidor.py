"""Servidor local do Validador de CPF e CNPJ.

Usa só a biblioteca padrão do Python. Escuta apenas em 127.0.0.1, entrega a
interface que está em web/ e responde a uma API em JSON:

    GET  /api/status     -> {"ok": true}
    POST /api/validar    -> {"tipo": "cpf" | "cnpj", "numero": "..."}
    POST /api/formatar   -> {"tipo": "cpf" | "cnpj", "numero": "..."}
    POST /api/gerar      -> {"tipo": "cpf" | "cnpj", "alfanumerico": true | false}

A resposta de /api/validar explica o motivo da recusa e mostra a conta dos
dígitos verificadores (somas, restos e dígitos calculados).

Cuidados de segurança (seção 1.4 do relatório):
  - escuta só em 127.0.0.1;
  - recusa corpo maior que 4096 bytes e número maior que 64 caracteres;
  - não entrega arquivos fora de web/;
  - não registra no log o número digitado (CPF é dado pessoal).

Uso:  python servidor.py [porta]      (padrão: 8000)
"""
from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from validador import cnpj, cpf

ENDERECO = "127.0.0.1"
PORTA_PADRAO = 8000
LIMITE_CORPO = 4096  # bytes
LIMITE_NUMERO = 64  # caracteres
PASTA_WEB = (Path(__file__).parent / "web").resolve()

TIPOS_DE_ARQUIVO = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}
CABECALHOS_DE_SEGURANCA = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "no-referrer",
}


# ---------------------------------------------------------------- a conta, explicada
def _conta_do_digito(valores: list[int], pesos: list[int]) -> dict:
    soma = sum(v * p for v, p in zip(valores, pesos))
    resto = soma % 11
    return {"pesos": pesos, "soma": soma, "resto": resto, "digito": 0 if resto < 2 else 11 - resto}


def _pesos_cnpj(tamanho: int) -> list[int]:
    """Pesos de 2 a 9 da direita para a esquerda, voltando a 2 depois do 9."""
    pesos, peso = [], 2
    for _ in range(tamanho):
        pesos.append(peso)
        peso = 2 if peso == 9 else peso + 1
    return list(reversed(pesos))


def explicar_cpf(numero: str) -> dict:
    """Valida o CPF e explica o resultado: motivo e conta dos dígitos."""
    texto = cpf.limpar(numero)
    if not all(c in cpf.DIGITOS for c in texto):
        return {"valido": False, "motivo": "O CPF só pode ter números (0 a 9).", "conta": None}
    if len(texto) != cpf.TAMANHO:
        motivo = f"O CPF precisa ter {cpf.TAMANHO} dígitos; foram informados {len(texto)}."
        return {"valido": False, "motivo": motivo, "conta": None}
    valores = [int(c) for c in texto]
    primeiro = _conta_do_digito(valores[:9], list(range(10, 1, -1)))
    segundo = _conta_do_digito(valores[:9] + [primeiro["digito"]], list(range(11, 1, -1)))
    conta = {"primeiro": primeiro, "segundo": segundo}
    return _resultado(cpf.validar(numero), texto, conta, "CPF")


def explicar_cnpj(numero: str) -> dict:
    """Valida o CNPJ (numérico ou com letras) e explica o resultado."""
    texto = cnpj.limpar(numero)
    if len(texto) != cnpj.TAMANHO:
        motivo = f"O CNPJ precisa ter {cnpj.TAMANHO} caracteres; foram informados {len(texto)}."
        return {"valido": False, "motivo": motivo, "conta": None}
    if not all(c in cnpj.CARACTERES_DA_BASE for c in texto[:12]):
        motivo = "Os 12 primeiros caracteres do CNPJ só podem ser letras (A a Z) ou números."
        return {"valido": False, "motivo": motivo, "conta": None}
    if not all(c in cnpj.DIGITOS for c in texto[12:]):
        motivo = "Os dois últimos caracteres do CNPJ são sempre números."
        return {"valido": False, "motivo": motivo, "conta": None}
    valores = [cnpj.valor_do_caractere(c) for c in texto[:12]]
    primeiro = _conta_do_digito(valores, _pesos_cnpj(12))
    segundo = _conta_do_digito(valores + [primeiro["digito"]], _pesos_cnpj(13))
    conta = {"primeiro": primeiro, "segundo": segundo}
    return _resultado(cnpj.validar(numero), texto, conta, "CNPJ")


def _resultado(valido: bool, texto: str, conta: dict, nome: str) -> dict:
    calculado = f"{conta['primeiro']['digito']}{conta['segundo']['digito']}"
    informado = texto[-2:]
    if valido:
        motivo = f"{nome} válido: os dígitos verificadores conferem ({calculado})."
    elif len(set(texto)) == 1:
        motivo = f"Números com todos os caracteres iguais passam na conta, mas não são {nome} válido."
    else:
        motivo = (f"Os dígitos verificadores não conferem: informado {informado}, "
                  f"calculado {calculado}.")
    return {"valido": valido, "motivo": motivo, "conta": conta}


# ---------------------------------------------------------------- roteador da API
def _json(status: int, dados: dict) -> tuple[int, str, bytes]:
    corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
    return status, "application/json; charset=utf-8", corpo


def _ler_json(corpo: bytes) -> tuple[dict | None, str | None]:
    try:
        dados = json.loads(corpo.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, "O corpo precisa ser um JSON válido."
    if not isinstance(dados, dict):
        return None, "O corpo precisa ser um objeto JSON."
    return dados, None


def _arquivo(caminho: str) -> tuple[int, str, bytes]:
    """Entrega um arquivo de web/. Nada fora dessa pasta é entregue."""
    nome = unquote(caminho).lstrip("/") or "index.html"
    alvo = (PASTA_WEB / nome).resolve()
    if PASTA_WEB not in alvo.parents or not alvo.is_file():
        return _json(404, {"erro": "Arquivo não encontrado."})
    tipo = TIPOS_DE_ARQUIVO.get(alvo.suffix, "application/octet-stream")
    return 200, tipo, alvo.read_bytes()


def tratar(metodo: str, caminho: str, corpo: bytes = b"") -> tuple[int, str, bytes]:
    """Decide a resposta de um pedido. Devolve (status, tipo do conteúdo, corpo)."""
    caminho = caminho.split("?", 1)[0]
    if metodo == "GET" and caminho == "/api/status":
        return _json(200, {"ok": True})
    if metodo == "GET" and not caminho.startswith("/api/"):
        return _arquivo(caminho)
    if caminho not in ("/api/validar", "/api/formatar", "/api/gerar"):
        return _json(404, {"erro": "Rota não encontrada."})
    if metodo != "POST":
        return _json(405, {"erro": "Use POST nesta rota."})
    dados, erro = _ler_json(corpo)
    if erro:
        return _json(400, {"erro": erro})
    tipo = dados.get("tipo")
    if tipo not in ("cpf", "cnpj"):
        return _json(400, {"erro": 'Informe "tipo": "cpf" ou "cnpj".'})
    if caminho == "/api/gerar":
        numero = cpf.gerar() if tipo == "cpf" else cnpj.gerar(bool(dados.get("alfanumerico")))
        modulo = cpf if tipo == "cpf" else cnpj
        return _json(200, {"numero": numero, "formatado": modulo.formatar(numero)})
    numero = dados.get("numero")
    if not isinstance(numero, str) or len(numero) > LIMITE_NUMERO:
        return _json(400, {"erro": f'Informe "numero" como texto de até {LIMITE_NUMERO} caracteres.'})
    if caminho == "/api/formatar":
        try:
            formatado = (cpf if tipo == "cpf" else cnpj).formatar(numero)
        except ValueError as falha:
            return _json(400, {"erro": str(falha).split(":")[0] + "."})
        return _json(200, {"formatado": formatado})
    explicacao = explicar_cpf(numero) if tipo == "cpf" else explicar_cnpj(numero)
    return _json(200, explicacao)


# ---------------------------------------------------------------- HTTP
class Manipulador(BaseHTTPRequestHandler):
    server_version = "ValidadorCPFCNPJ/0.1"

    def do_GET(self) -> None:  # noqa: N802 (nome exigido pela biblioteca padrão)
        self._responder(*tratar("GET", self.path))

    def do_POST(self) -> None:  # noqa: N802
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._responder(*_json(400, {"erro": "Content-Length inválido."}))
            return
        if tamanho < 0 or tamanho > LIMITE_CORPO:
            self._responder(*_json(413, {"erro": f"O corpo pode ter no máximo {LIMITE_CORPO} bytes."}))
            return
        corpo = self.rfile.read(tamanho)
        self._responder(*tratar("POST", self.path, corpo))

    def _responder(self, status: int, tipo: str, corpo: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        for nome, valor in CABECALHOS_DE_SEGURANCA.items():
            self.send_header(nome, valor)
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, formato: str, *args) -> None:
        """Registra só método, rota e status. O número digitado vai no corpo e nunca é registrado."""
        sys.stderr.write(f"{self.command} {self.path.split('?', 1)[0]} -> {args[1] if len(args) > 1 else ''}\n")


def criar_servidor(porta: int = PORTA_PADRAO) -> ThreadingHTTPServer:
    """Cria o servidor em 127.0.0.1. Porta 0 = o sistema escolhe uma livre."""
    return ThreadingHTTPServer((ENDERECO, porta), Manipulador)


def main(argumentos: list[str] | None = None) -> None:
    argumentos = sys.argv[1:] if argumentos is None else argumentos
    porta = int(argumentos[0]) if argumentos else PORTA_PADRAO
    for tentativa in range(10):  # se a porta estiver ocupada, tenta a próxima
        try:
            servidor = criar_servidor(porta + tentativa)
            break
        except OSError:
            continue
    else:
        sys.exit(f"Nenhuma porta livre entre {porta} e {porta + 9}.")
    url = f"http://{ENDERECO}:{servidor.server_address[1]}/"
    print(f"Validador de CPF e CNPJ rodando em {url}  (Ctrl+C para sair)")
    webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
