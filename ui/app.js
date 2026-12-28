"use strict";
const $ = id => document.getElementById(id);
const el = (nome, classe, texto) => {
  const e = document.createElement(nome);
  if (classe) e.className = classe;
  if (texto !== undefined) e.textContent = texto;
  return e;
};
const botao = (texto, acao, classe = "botao") => {
  const b = el("button", classe, texto);
  b.onclick = acao;
  return b;
};
const UNIDADES = { "p.": ["página", "páginas"], slide: ["slide", "slides"], aba: ["aba", "abas"] };
const numero = n => n.toLocaleString("pt-BR");
const plural = (n, um, varios) => `${numero(n)} ${n === 1 ? um : varios}`;
let api, cfg;

function avisar(texto) {
  $("aviso").textContent = texto;
  $("aviso").classList.add("visivel");
  clearTimeout(avisar.relogio);
  avisar.relogio = setTimeout(() => $("aviso").classList.remove("visivel"), 4000);
}

/* ---- navegação e tema ---- */
function irPara(aba) {
  document.querySelectorAll("section").forEach(s => { s.hidden = s.id !== aba; });
  document.querySelectorAll("nav button").forEach(b =>
    b.dataset.aba === aba ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  document.querySelector("main").scrollTop = 0;
}
const sistemaEscuro = matchMedia("(prefers-color-scheme: dark)");
function aplicarTema() {
  const escuro = cfg && cfg.tema !== "sistema" ? cfg.tema === "escuro" : sistemaEscuro.matches;
  document.documentElement.dataset.tema = escuro ? "escuro" : "claro";
}
sistemaEscuro.onchange = aplicarTema;

/* ---- fila ---- */
async function abrir(metodo, arquivo) {
  if (!await api[metodo](arquivo)) { avisar("O arquivo não está mais nesse lugar."); mostrarRecentes(); }
}
const acoesDeAbrir = saida => [botao("Abrir", () => abrir("abrir", saida)), botao("Abrir pasta", () => abrir("abrir_pasta", saida))];

function situacao(i) {
  switch (i.estado) {
    case "aguardando": return "Aguardando";
    case "convertendo":
      if (!i.total) return "Preparando";
      return i.pagina < i.total ? `${numero(i.pagina)} de ${numero(i.total)}` : "Montando o sumário e o índice";
    case "cancelado": return "Cancelado";
    case "erro": return i.mensagem;
  }
  const r = i.resumo;
  return [plural(r.paginas, ...UNIDADES[r.unidade]),
    ...(r.unidade === "aba" ? [] : [`${numero(r.ocr)} com OCR`, `${numero(r.duvidosas)} de leitura duvidosa`]),
    `cerca de ${plural(r.tokens, "token", "tokens")}`].join(" · ");
}
const linhas = new Map();
function mostrarFila(itens) {
  $("bloco-fila").hidden = !itens.length;
  $("limpar-fila").hidden = !itens.some(i => !["aguardando", "convertendo"].includes(i.estado));
  for (const [id, l] of linhas) if (!itens.some(i => i.id === id)) { l.li.remove(); linhas.delete(id); }
  for (const i of itens) {
    let l = linhas.get(i.id);
    if (!l) {
      l = { li: el("li", "linha"), situacao: el("div", "situacao"), barra: el("progress"), acoes: el("div", "acoes") };
      const dados = el("div", "dados"), nome = el("div", "nome", i.nome);
      nome.title = i.nome;
      dados.append(nome, l.situacao, l.barra);
      l.li.append(dados, l.acoes);
      l.barra.setAttribute("aria-label", "Andamento de " + i.nome);
      $("fila").append(l.li);
      linhas.set(i.id, l);
    }
    const texto = situacao(i);
    if (l.situacao.textContent !== texto) l.situacao.textContent = texto;
    l.barra.hidden = i.estado !== "convertendo";
    l.barra.max = i.total || 1;
    l.barra.value = i.pagina;
    if (l.estado !== i.estado) {
      l.estado = i.estado;
      l.li.className = "linha " + i.estado;
      if (i.estado === "pronto") { l.acoes.replaceChildren(...acoesDeAbrir(i.saida)); l.acoes.firstChild.classList.add("forte"); mostrarRecentes(); }
      else if (i.estado === "erro" || i.estado === "cancelado") l.acoes.replaceChildren();
      else if (!l.acoes.firstChild) {
        const b = botao("Cancelar", () => { b.disabled = true; api.cancelar(i.id); });
        b.setAttribute("aria-label", "Cancelar " + i.nome);
        l.acoes.append(b);
      }
    }
  }
}
async function acompanhar() {
  let ativo = false;
  try {
    const itens = await api.fila();
    mostrarFila(itens);
    ativo = itens.some(i => i.estado === "aguardando" || i.estado === "convertendo");
  } finally {
    setTimeout(acompanhar, ativo ? 250 : 700);
  }
}
async function mostrarRecentes() {
  const lista = await api.recentes();
  $("bloco-recentes").hidden = !lista.length;
  $("recentes").replaceChildren(...lista.map(r => {
    const li = el("li", "linha"), dados = el("div", "dados"), nome = el("div", "nome", r.saida.split("\\").pop());
    nome.title = r.saida;
    const quando = new Date(r.quando).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
    dados.append(nome, el("div", "situacao", r.existe ? `${plural(r.paginas, ...UNIDADES[r.unidade || "p."])} · ${quando}` : "O arquivo não está mais nesse lugar"));
    li.append(dados);
    if (r.existe) { const a = el("div", "acoes"); a.append(...acoesDeAbrir(r.saida)); li.append(a); }
    return li;
  }));
}

/* ---- configurações ---- */
const OPCOES = [
  ["destino", "Onde salvar", "Reunir tudo em uma pasta ou deixar cada resultado junto do documento original.", { pasta: "Na pasta de saída", original: "Ao lado do original" }],
  ["pasta_saida", "Pasta de saída", null, "pasta"],
  ["se_existir", "Se o arquivo já existir", "Criar outro com número, como (2), ou substituir o anterior.", { numerar: "Criar outro", sobrescrever: "Substituir" }],
  ["ocr", "OCR", "O automático só reconhece o que for imagem. Refazer em todas é mais lento e ignora o texto do PDF.", { automatico: "Automático", todas: "Refazer em todas as páginas" }],
  ["idioma", "Idioma do OCR", "Use português e inglês só quando o documento misturar os dois.", { por: "Português", "por+eng": "Português e inglês" }],
  ["suprimir_repetidos", "Suprimir cabeçalhos e rodapés", "Retira as linhas que se repetem na maior parte das páginas."],
  ["sumario", "Incluir sumário", "Lista os títulos com a página e a linha em que começam."],
  ["indice", "Incluir índice remissivo", "Lista os termos relevantes e as páginas em que aparecem."],
  ["indice_teto", "Tamanho do índice", "Limite do índice em relação ao tamanho do texto.", { 3: "Até 3%", 5: "Até 5%", 8: "Até 8%" }],
  ["afins", "Indicar páginas afins no índice", "Aponta páginas que parecem tratar do mesmo assunto sem usar a palavra. É uma indicação, sujeita a erro."],
  ["tema", "Tema", "Aparência da janela.", { sistema: "Do sistema", claro: "Claro", escuro: "Escuro" }],
];
function linhaDeOpcao(titulo, frase, controle, rotulo) {
  const d = el("div", "opcao"), t = el("div"), c = el("div", "controle");
  const nome = el(rotulo ? "label" : "div", "", titulo);
  if (rotulo) nome.htmlFor = controle.id;
  t.append(nome, el("p", "", frase));
  c.append(controle);
  d.append(t, c);
  return d;
}
async function alterar(chave, valor) {
  cfg = await api.alterar(chave, valor);
  aplicarTema();
  for (const [dependente, ligado] of [["pasta_saida", cfg.destino === "pasta"], ["indice_teto", cfg.indice], ["afins", cfg.indice]])
    $("op-" + dependente).disabled = !ligado;
}
function mostrarOpcoes() {
  const partes = OPCOES.map(([chave, titulo, frase, tipo]) => {
    let c;
    if (tipo === "pasta") {
      c = botao("Escolher", async () => { cfg = await api.escolher_pasta(); mostrarOpcoes(); $("op-" + chave).focus(); });
      c.disabled = cfg.destino !== "pasta";
    } else if (tipo) {
      c = el("select");
      for (const [v, t] of Object.entries(tipo)) c.add(new Option(t, v, false, String(cfg[chave]) === v));
      c.onchange = () => alterar(chave, typeof cfg[chave] === "number" ? Number(c.value) : c.value);
      if (chave === "indice_teto") c.disabled = !cfg.indice;
    } else {
      c = el("input");
      c.type = "checkbox";
      c.checked = cfg[chave];
      c.onchange = () => alterar(chave, c.checked);
      if (chave === "afins") c.disabled = !cfg.indice;
    }
    c.id = "op-" + chave;
    return linhaDeOpcao(titulo, frase || cfg[chave], c, tipo !== "pasta");
  });
  partes.push(
    linhaDeOpcao("Limpar os recentes", "Esvazia a lista da tela Converter. Os arquivos continuam na pasta.",
      botao("Limpar", async () => { await api.limpar_recentes(); mostrarRecentes(); avisar("Lista de recentes limpa."); })),
    linhaDeOpcao("Restaurar os padrões", "Volta todas as opções desta tela ao valor inicial.",
      botao("Restaurar", async () => { cfg = await api.restaurar(); aplicarTema(); mostrarOpcoes(); avisar("Padrões restaurados."); })));
  $("opcoes").replaceChildren(...partes);
}

/* ---- tutorial ---- */
const simples = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
function irNoManual(ancora) {
  const alvo = $(ancora);
  if (!alvo) return;
  if (alvo.closest("[hidden]")) { $("busca").value = ""; buscar(); }
  alvo.scrollIntoView();
}
function buscar() {
  const termo = simples($("busca").value.trim());
  let achados = 0;
  for (const c of document.querySelectorAll("#manual .capitulo")) {
    const partes = [...c.querySelectorAll(".parte")];
    for (const p of partes) {
      p.hidden = termo.length > 1 && !simples(p.textContent).includes(termo);
      if (!p.hidden) achados++;
    }
    c.hidden = partes.every(p => p.hidden);
  }
  $("achados").textContent = termo.length > 1 ? (achados ? plural(achados, "trecho encontrado", "trechos encontrados") : "Nada encontrado") : "";
}
async function mostrarManual() {
  const indice = [], capitulos = (await api.manual()).map(c => {
    const d = el("div", "capitulo");
    const parte = (ancora, marca, titulo, corpo) => {
      const p = el("div", "parte"), t = el(marca, "", titulo);
      p.id = ancora;
      p.insertAdjacentHTML("beforeend", corpo);      // texto do próprio programa
      p.prepend(t);
      d.append(p);
      indice.push(botao(titulo, () => irNoManual(ancora), marca));
    };
    parte(c.ancora, "h2", c.titulo, c.abertura);
    c.secoes.forEach(s => parte(s.ancora, "h3", s.titulo, s.html));
    return d;
  });
  $("manual").replaceChildren(...capitulos);
  $("indice-manual").replaceChildren(...indice);
  $("manual").onclick = e => {
    const a = e.target.closest("a");
    if (!a) return;
    e.preventDefault();
    const destino = a.getAttribute("href");
    destino.startsWith("#") ? irNoManual(destino.slice(1)) : api.abrir_endereco(destino);
  };
  $("busca").oninput = () => { buscar(); document.querySelector("main").scrollTop = 0; };
  $("salvar-manual").onclick = async () => { const m = await api.salvar_manual(); if (m) avisar(m); };
}

/* ---- início ---- */
document.querySelectorAll("[data-icone]").forEach(e => e.insertAdjacentHTML("afterbegin", ICONES[e.dataset.icone]));
document.querySelectorAll("nav button").forEach(b => { b.onclick = () => irPara(b.dataset.aba); });
aplicarTema();
irPara("converter");
let saiu;
addEventListener("dragover", e => {
  e.preventDefault();
  document.body.classList.add("arrastando");
  clearTimeout(saiu);
  saiu = setTimeout(() => document.body.classList.remove("arrastando"), 200);
});
addEventListener("drop", e => e.preventDefault());
addEventListener("pywebviewready", async () => {
  api = window.pywebview.api;
  const d = await api.inicio();
  cfg = d.config;
  aplicarTema();
  mostrarOpcoes();
  $("versao").textContent = d.versao;
  $("repositorio").textContent = d.repositorio;
  $("repositorio").onclick = () => api.abrir_endereco(d.repositorio);
  $("componentes").replaceChildren(...d.componentes.map(c => {
    const li = el("li");
    li.append(el("strong", "", `${c.nome} ${c.versao}`), el("div", "fraco", `${c.titular} · ${c.licenca}`), botao(c.endereco, () => api.abrir_endereco(c.endereco), "elo"));
    return li;
  }));
  $("soltar").onclick = () => api.escolher_arquivos();
  $("limpar-fila").onclick = async () => { await api.limpar_fila(); mostrarFila(await api.fila()); };
  $("abrir-licencas").onclick = async () => { if (!await api.abrir_licencas()) avisar("A pasta de licenças não acompanha esta cópia do programa."); };
  mostrarRecentes();
  mostrarManual();
  acompanhar();
});
