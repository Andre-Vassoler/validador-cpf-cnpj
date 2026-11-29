"""Testes da API e do servidor (camada "API e aceitação" da pirâmide, seção 2.1).

A maior parte chama servidor.tratar() direto, sem rede. O grupo final sobe um
servidor HTTP de verdade em 127.0.0.1, numa porta livre, e conversa com ele.

Fora do escopo desta suíte, por decisão registrada no achado F-04: erros do corpo
HTTP (Content-Length inválido ou grande demais, JSON que não é objeto), troca de
porta ocupada e main().
"""
import http.client
import json
import threading

import pytest

import servidor


def post(rota, dados):
    status, tipo, corpo = servidor.tratar("POST", rota, json.dumps(dados).encode("utf-8"))
    return status, json.loads(corpo)


def validar(tipo, numero):
    status, dados = post("/api/validar", {"tipo": tipo, "numero": numero})
    assert status == 200
    return dados


# ---------------------------------------------------------------- /api/validar: CPF
def test_cpf_valido_e_aceito_com_motivo():
    r = validar("cpf", "529.982.247-25")
    assert r["valido"] is True
    assert "CPF válido" in r["motivo"]


def test_cpf_valido_mostra_a_conta_do_exemplo():
    conta = validar("cpf", "529.982.247-25")["conta"]
    assert (conta["primeiro"]["soma"], conta["primeiro"]["digito"]) == (295, 2)
    assert (conta["segundo"]["soma"], conta["segundo"]["digito"]) == (347, 5)
    assert conta["primeiro"]["pesos"] == [10, 9, 8, 7, 6, 5, 4, 3, 2]


def test_cpf_com_digito_errado_explica_que_nao_confere():
    r = validar("cpf", "529.982.247-26")
    assert r["valido"] is False
    assert "não conferem" in r["motivo"]
    assert "informado 26" in r["motivo"] and "calculado 25" in r["motivo"]


def test_cpf_curto_explica_o_tamanho():
    r = validar("cpf", "5299822472")
    assert r["valido"] is False and "11 dígitos" in r["motivo"] and r["conta"] is None


def test_cpf_com_letra_explica_que_so_aceita_numeros():
    r = validar("cpf", "529.982.247-2A")
    assert r["valido"] is False and "só pode ter números" in r["motivo"]


def test_cpf_com_digitos_iguais_explica_o_motivo():
    r = validar("cpf", "111.111.111-11")
    assert r["valido"] is False and "iguais" in r["motivo"]


# ---------------------------------------------------------------- /api/validar: CNPJ
def test_cnpj_numerico_valido_e_aceito():
    assert validar("cnpj", "11.222.333/0001-81")["valido"] is True


def test_cnpj_com_letras_mostra_a_conta_da_receita():
    r = validar("cnpj", "12.ABC.345/01DE-35")
    assert r["valido"] is True
    assert (r["conta"]["primeiro"]["soma"], r["conta"]["primeiro"]["digito"]) == (459, 3)
    assert r["conta"]["primeiro"]["pesos"] == [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def test_cnpj_em_minusculas_e_aceito():
    assert validar("cnpj", "12.abc.345/01de-35")["valido"] is True


def test_cnpj_com_digito_errado_explica_que_nao_confere():
    r = validar("cnpj", "12.ABC.345/01DE-36")
    assert r["valido"] is False and "não conferem" in r["motivo"]


def test_cnpj_com_tamanho_errado_explica_o_tamanho():
    r = validar("cnpj", "1122233300018")
    assert r["valido"] is False and "14 caracteres" in r["motivo"]


def test_cnpj_com_letra_no_digito_verificador_explica_o_motivo():
    r = validar("cnpj", "12ABC34501DEA5")
    assert r["valido"] is False and "sempre números" in r["motivo"]


def test_cnpj_com_simbolo_na_base_explica_o_motivo():
    r = validar("cnpj", "12.AB@.345/01DE-35")
    assert r["valido"] is False and "letras (A a Z) ou números" in r["motivo"]


def test_cnpj_com_caracteres_iguais_explica_o_motivo():
    r = validar("cnpj", "77.777.777/7777-77")
    assert r["valido"] is False and "iguais" in r["motivo"]


# ---------------------------------------------------------------- entradas recusadas pela API
def test_numero_maior_que_o_limite_e_recusado():
    status, dados = post("/api/validar", {"tipo": "cpf", "numero": "1" * 65})
    assert status == 400 and "64" in dados["erro"]


def test_numero_que_nao_e_texto_e_recusado():
    status, dados = post("/api/validar", {"tipo": "cpf", "numero": 52998224725})
    assert status == 400


def test_tipo_desconhecido_e_recusado():
    status, dados = post("/api/validar", {"tipo": "rg", "numero": "123"})
    assert status == 400 and "tipo" in dados["erro"]


# ---------------------------------------------------------------- /api/formatar e /api/gerar
def test_formata_cpf():
    assert post("/api/formatar", {"tipo": "cpf", "numero": "52998224725"}) == (200, {"formatado": "529.982.247-25"})


def test_formata_cnpj_com_letras_em_minusculas():
    status, dados = post("/api/formatar", {"tipo": "cnpj", "numero": "12abc34501de35"})
    assert (status, dados["formatado"]) == (200, "12.ABC.345/01DE-35")


def test_formatar_numero_com_tamanho_errado_devolve_erro():
    status, dados = post("/api/formatar", {"tipo": "cpf", "numero": "123"})
    assert status == 400 and "11 dígitos" in dados["erro"]


def test_gera_cpf_valido():
    status, dados = post("/api/gerar", {"tipo": "cpf"})
    assert status == 200 and validar("cpf", dados["numero"])["valido"] is True


def test_gera_cnpj_numerico_so_com_numeros():
    status, dados = post("/api/gerar", {"tipo": "cnpj", "alfanumerico": False})
    assert status == 200 and dados["numero"].isdigit()


def test_gera_cnpj_com_letras_valido_e_formatado():
    status, dados = post("/api/gerar", {"tipo": "cnpj", "alfanumerico": True})
    assert status == 200 and validar("cnpj", dados["numero"])["valido"] is True
    assert dados["formatado"][2] == "." and dados["formatado"][-3] == "-"


# ---------------------------------------------------------------- rotas e arquivos
def test_status_responde_ok():
    status, tipo, corpo = servidor.tratar("GET", "/api/status")
    assert status == 200 and json.loads(corpo) == {"ok": True}


def test_rota_da_api_com_get_responde_405():
    assert servidor.tratar("GET", "/api/validar")[0] == 405


def test_rota_inexistente_da_api_responde_404_em_json():
    status, tipo, corpo = servidor.tratar("POST", "/api/nao-existe", b"{}")
    assert status == 404 and tipo.startswith("application/json")


def test_pagina_inicial_e_entregue():
    status, tipo, corpo = servidor.tratar("GET", "/")
    assert status == 200 and tipo.startswith("text/html") and b"Validador de CPF e CNPJ" in corpo


@pytest.mark.parametrize("arquivo, tipo", [("/style.css", "text/css"), ("/app.js", "text/javascript")])
def test_arquivos_da_interface_sao_entregues_com_o_tipo_certo(arquivo, tipo):
    status, tipo_recebido, _ = servidor.tratar("GET", arquivo)
    assert status == 200 and tipo_recebido.startswith(tipo)


def test_arquivo_inexistente_responde_404():
    assert servidor.tratar("GET", "/nao-existe.html")[0] == 404


@pytest.mark.parametrize("caminho", ["/../servidor.py", "/%2e%2e/servidor.py", "/..%2fservidor.py", "/../../etc/passwd"])
def test_arquivos_fora_de_web_nao_sao_entregues(caminho):
    status, _, corpo = servidor.tratar("GET", caminho)
    assert status == 404 and b"import" not in corpo


def test_parametros_na_url_sao_ignorados_na_rota():
    assert servidor.tratar("GET", "/api/status?x=1")[0] == 200


# ---------------------------------------------------------------- servidor HTTP de verdade
@pytest.fixture
def servidor_real():
    srv = servidor.criar_servidor(0)  # porta livre escolhida pelo sistema
    linha = threading.Thread(target=srv.serve_forever, daemon=True)
    linha.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def pedir(srv, metodo, rota, dados=None):
    conexao = http.client.HTTPConnection(*srv.server_address, timeout=5)
    corpo = json.dumps(dados) if dados is not None else None
    conexao.request(metodo, rota, body=corpo, headers={"Content-Type": "application/json"})
    resposta = conexao.getresponse()
    return resposta, resposta.read()


def test_servidor_escuta_so_em_127_0_0_1(servidor_real):
    assert servidor_real.server_address[0] == "127.0.0.1"


def test_servidor_real_responde_status(servidor_real):
    resposta, corpo = pedir(servidor_real, "GET", "/api/status")
    assert resposta.status == 200 and json.loads(corpo) == {"ok": True}


def test_servidor_real_valida_um_cpf(servidor_real):
    resposta, corpo = pedir(servidor_real, "POST", "/api/validar", {"tipo": "cpf", "numero": "529.982.247-25"})
    assert resposta.status == 200 and json.loads(corpo)["valido"] is True
    assert resposta.getheader("Content-Type") == "application/json; charset=utf-8"


def test_servidor_real_envia_cabecalhos_de_seguranca(servidor_real):
    resposta, _ = pedir(servidor_real, "GET", "/")
    assert resposta.getheader("X-Content-Type-Options") == "nosniff"
    assert resposta.getheader("Content-Security-Policy") == "default-src 'self'"


def test_servidor_real_nao_registra_o_numero_no_log(servidor_real, capsys):
    pedir(servidor_real, "POST", "/api/validar", {"tipo": "cpf", "numero": "529.982.247-25"})
    log = capsys.readouterr().err
    assert "/api/validar" in log
    assert "529" not in log
