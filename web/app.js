// Interface do Validador de CPF e CNPJ. Toda a regra fica no servidor (servidor.py).
"use strict";

const $ = (id) => document.getElementById(id);
const MSG_SEM_SERVIDOR = "Não foi possível falar com o servidor. Rode python servidor.py e tente de novo.";

async function api(rota, dados) {
  const resposta = await fetch(rota, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dados),
  });
  const json = await resposta.json();
  if (!resposta.ok) throw new Error(json.erro || "Erro no servidor.");
  return json;
}

async function verificarServidor() {
  try {
    const resposta = await fetch("/api/status");
    if (!resposta.ok) throw new Error();
    $("status").textContent = "Servidor conectado";
    $("status").className = "status ligado";
  } catch {
    $("status").textContent = "Servidor desligado";
    $("status").className = "status desligado";
  }
}

function linhaDaConta(nome, parte) {
  return `<tr><td>${nome}</td><td>${parte.pesos.join(", ")}</td><td>${parte.soma}</td>` +
    `<td>${parte.resto}</td><td>${parte.digito}</td></tr>`;
}

function mostrarResultado(r) {
  const caixa = $("resultado");
  caixa.hidden = false;
  caixa.className = "resultado " + (r.valido ? "valido" : "invalido");
  const titulo = document.createElement("h2");
  titulo.textContent = r.valido ? "Válido" : "Inválido";
  const motivo = document.createElement("p");
  motivo.textContent = r.motivo;
  caixa.replaceChildren(titulo, motivo);
  if (r.conta) {
    const conta = document.createElement("div");
    conta.className = "conta";
    conta.innerHTML = "<table><thead><tr><th>Dígito</th><th>Pesos</th><th>Soma</th>" +
      "<th>Resto (÷ 11)</th><th>Dígito calculado</th></tr></thead><tbody>" +
      linhaDaConta("1º", r.conta.primeiro) + linhaDaConta("2º", r.conta.segundo) +
      "</tbody></table>";
    caixa.append(conta);
  }
}

function mostrarErro(caixa, mensagem) {
  caixa.hidden = false;
  caixa.className = "resultado invalido";
  const p = document.createElement("p");
  p.textContent = mensagem;
  caixa.replaceChildren(p);
}

async function validar(tipo, numero) {
  try {
    mostrarResultado(await api("/api/validar", { tipo, numero }));
  } catch (erro) {
    mostrarErro($("resultado"), erro instanceof TypeError ? MSG_SEM_SERVIDOR : erro.message);
  }
}

function abrirAba(nome) {
  for (const aba of ["validar", "gerar"]) {
    const ativa = aba === nome;
    $("aba-" + aba).classList.toggle("ativa", ativa);
    $("aba-" + aba).setAttribute("aria-selected", String(ativa));
    $("painel-" + aba).hidden = !ativa;
  }
}

$("form-validar").addEventListener("submit", (evento) => {
  evento.preventDefault();
  validar($("tipo").value, $("numero").value);
});

for (const botao of document.querySelectorAll(".exemplo")) {
  botao.addEventListener("click", () => {
    $("tipo").value = botao.dataset.tipo;
    $("numero").value = botao.dataset.numero;
    validar(botao.dataset.tipo, botao.dataset.numero);
  });
}

$("form-gerar").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const escolha = $("tipo-gerar").value;
  const tipo = escolha === "cpf" ? "cpf" : "cnpj";
  try {
    const r = await api("/api/gerar", { tipo, alfanumerico: escolha === "cnpj-letras" });
    $("gerado").hidden = false;
    $("gerado").className = "resultado";
    $("numero-gerado").textContent = r.formatado;
    $("validar-gerado").dataset.tipo = tipo;
  } catch (erro) {
    $("gerado").hidden = false;
    $("numero-gerado").textContent = erro instanceof TypeError ? MSG_SEM_SERVIDOR : erro.message;
  }
});

$("validar-gerado").addEventListener("click", () => {
  const tipo = $("validar-gerado").dataset.tipo;
  $("tipo").value = tipo;
  $("numero").value = $("numero-gerado").textContent;
  abrirAba("validar");
  validar(tipo, $("numero").value);
});

$("aba-validar").addEventListener("click", () => abrirAba("validar"));
$("aba-gerar").addEventListener("click", () => abrirAba("gerar"));

verificarServidor();
setInterval(verificarServidor, 5000);
