"""Cenários de aceitação em Gherkin (features/validador.feature), executados pela API.

Os passos chamam servidor.tratar(), a mesma função que atende o site.
"""
import json

from pytest_bdd import given, parsers, scenarios, then, when

import servidor

scenarios("../features/validador.feature")


def chamar(rota, dados):
    status, _, corpo = servidor.tratar("POST", rota, json.dumps(dados).encode("utf-8"))
    assert status == 200, corpo
    return json.loads(corpo)


@given(parsers.parse('que informo o {tipo} "{numero}"'), target_fixture="documento")
def documento(tipo, numero):
    return {"tipo": tipo.lower(), "numero": numero}


@when("eu valido o documento", target_fixture="resposta")
def valido_o_documento(documento):
    return chamar("/api/validar", documento)


@when("eu peço para formatar", target_fixture="resposta")
def peco_para_formatar(documento):
    return chamar("/api/formatar", documento)


@when("eu peço um CPF gerado", target_fixture="documento")
def peco_um_cpf_gerado():
    return {"tipo": "cpf", "numero": chamar("/api/gerar", {"tipo": "cpf"})["numero"]}


@when("eu peço um CNPJ com letras gerado", target_fixture="documento")
def peco_um_cnpj_com_letras_gerado():
    gerado = chamar("/api/gerar", {"tipo": "cnpj", "alfanumerico": True})
    return {"tipo": "cnpj", "numero": gerado["numero"]}


@then("o documento é aceito")
def documento_aceito(resposta):
    assert resposta["valido"] is True, resposta["motivo"]


@then("o documento é recusado")
def documento_recusado(resposta):
    assert resposta["valido"] is False


@then(parsers.parse('o motivo informado menciona "{trecho}"'))
def motivo_menciona(resposta, trecho):
    assert trecho in resposta["motivo"], resposta["motivo"]


@then(parsers.parse("a soma do {qual} dígito é {soma:d} e o dígito calculado é {digito:d}"))
def soma_e_digito(resposta, qual, soma, digito):
    parte = resposta["conta"]["primeiro" if qual == "primeiro" else "segundo"]
    assert (parte["soma"], parte["digito"]) == (soma, digito)


@then(parsers.parse('o resultado é "{esperado}"'))
def resultado_formatado(resposta, esperado):
    assert resposta["formatado"] == esperado


@then("o número gerado é aceito pelo validador")
def gerado_e_aceito(documento):
    assert chamar("/api/validar", documento)["valido"] is True


@then("o número gerado tem pelo menos uma letra")
def gerado_tem_letra(documento):
    assert any(c.isalpha() for c in documento["numero"])
