// App do aluno Shin Gi Tai — login (e-mail + senha), cursos, aulas e painel do administrador.
import { initializeApp } from "firebase/app";
import { animar, svgEstatico } from "./bonecos.js";
import { getAuth, onAuthStateChanged, signInWithEmailAndPassword, sendPasswordResetEmail, verifyPasswordResetCode, confirmPasswordReset, signOut, setPersistence, browserLocalPersistence } from "firebase/auth";

const FIREBASE = { apiKey: "__API_KEY__", authDomain: "project-ca1348c0-fd1f-46bf-b8c.firebaseapp.com", projectId: "project-ca1348c0-fd1f-46bf-b8c", appId: "1:348938527666:web:f29693cb3c5c71b947faab" };
const API = "https://app-cursos-348938527666.us-central1.run.app";
const SITE = "https://magnoribeiro-fisic.github.io/shingitai/";
const WHATS = "https://wa.me/5561991840814";
const fb = initializeApp(FIREBASE);
const auth = getAuth(fb);
auth.languageCode = "pt";
setPersistence(auth, browserLocalPersistence);

const $ = (s, el = document) => el.querySelector(s);
const tela = $("#tela");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtDur = (s) => (s ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` : "");
const brl = (c) => (c / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
let dados = null; // resposta de /api/eu
let usuario = null;

function aviso(msg, ms = 3200) { const a = $("#aviso"); a.textContent = msg; a.hidden = false; clearTimeout(aviso.t); aviso.t = setTimeout(() => (a.hidden = true), ms); }
function carregando() { tela.innerHTML = '<div class="carregando"><span></span></div>'; }
async function api(caminho, opt = {}) {
  const h = { ...(opt.headers || {}) };
  if (usuario) h.Authorization = "Bearer " + (await usuario.getIdToken());
  if (opt.body && typeof opt.body !== "string") { h["Content-Type"] = "application/json"; opt.body = JSON.stringify(opt.body); }
  const r = await fetch(API + caminho, { ...opt, headers: h });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.erro || "Algo deu errado. Tente de novo.");
  return j;
}
const traduz = (e) => ({ "auth/invalid-credential": "E-mail ou senha incorretos.", "auth/wrong-password": "E-mail ou senha incorretos.", "auth/user-not-found": "E-mail ou senha incorretos.", "auth/too-many-requests": "Muitas tentativas. Espere alguns minutos ou redefina sua senha.", "auth/invalid-email": "E-mail inválido.", "auth/network-request-failed": "Sem internet. Confira sua conexão." }[e.code] || e.message);

// ---------- telas públicas ----------
function telaEntrar(msg = "") {
  $("#topo").hidden = true;
  tela.innerHTML = `<div class="caixa">
    <div class="logo"><div class="marca-k">SHIN GI TAI</div><div class="sub">Área do aluno</div></div>
    <form class="card" id="f">
      <label class="campo"><span>E-mail da compra</span><input type="email" name="email" autocomplete="email" required></label>
      <label class="campo"><span>Senha</span><input type="password" name="senha" autocomplete="current-password" required></label>
      <div class="erro" id="err">${esc(msg)}</div>
      <button class="btn">Entrar</button>
      <p class="centro mt"><button type="button" class="link" id="esqueci">Esqueci minha senha</button></p>
    </form>
    <p class="centro sub mt2">Ainda não é aluno? <a href="${SITE}">Conheça os treinos</a></p>
  </div>`;
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn"); b.disabled = true;
    try { await signInWithEmailAndPassword(auth, f.get("email").trim(), f.get("senha")); }
    catch (er) { $("#err").textContent = traduz(er); b.disabled = false; }
  };
  $("#esqueci").onclick = () => telaRedefinir($("[name=email]").value);
}
function telaRedefinir(email = "") {
  tela.innerHTML = `<div class="caixa"><a class="voltar" href="#/entrar">← Voltar</a>
    <form class="card" id="f"><h2>Esqueci minha senha</h2>
      <p class="sub mb">Digite o e-mail usado na compra. Se ele tiver acesso, você recebe um link para criar sua senha (olhe também o spam/lixo eletrônico).</p>
      <label class="campo"><span>E-mail da compra</span><input type="email" name="email" value="${esc(email)}" required></label>
      <div class="erro" id="err"></div><button class="btn">Enviar link</button></form></div>`;
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const em = new FormData(e.target).get("email").trim();
    try { await api("/api/enviar-link", { method: "POST", body: { email: em } }); tela.innerHTML = `<div class="caixa card centro"><h2>Pronto!</h2><p class="sub mt">Se <b>${esc(em)}</b> tiver acesso, o link chega em alguns minutos. Abra o e-mail, crie sua senha e volte aqui para entrar.</p><a class="btn mt2" href="#/entrar">Voltar para o login</a></div>`; }
    catch (er) { $("#err").textContent = er.message; }
  };
}
async function telaBemVindo() {
  $("#topo").hidden = true;
  const s = new URLSearchParams(location.search).get("s");
  if (!s) return (location.hash = "#/entrar");
  carregando();
  let info;
  try { info = await api("/api/primeiro-acesso?s=" + encodeURIComponent(s)); } catch (e) { return telaEntrar(e.message); }
  if (info.pendente) { tela.innerHTML = `<div class="caixa card centro"><h2>Quase lá!</h2><p class="sub mt">Seu pagamento está aguardando confirmação. Assim que ele for aprovado, seu acesso é liberado e você cria sua senha por esta mesma página.</p><button class="btn mt2" onclick="location.reload()">Já paguei, verificar de novo</button></div>`; return; }
  if (info.processando) { setTimeout(telaBemVindo, 3000); return; }
  if (!info.precisaSenha) { telaEntrar("Você já criou sua senha. É só entrar."); $("[name=email]").value = info.email; return; }
  tela.innerHTML = `<div class="caixa"><div class="logo"><div class="marca-k">SHIN GI TAI</div></div>
    <form class="card" id="f"><h2>Pagamento aprovado! 🎉</h2>
      <p class="sub mb">Agora crie a senha que você vai usar para entrar no app.</p>
      <label class="campo"><span>Seu e-mail de acesso</span><input type="email" value="${esc(info.email)}" disabled></label>
      <label class="campo"><span>Crie uma senha (mínimo 8 caracteres)</span><input type="password" name="s1" minlength="8" autocomplete="new-password" required></label>
      <label class="campo"><span>Repita a senha</span><input type="password" name="s2" minlength="8" autocomplete="new-password" required></label>
      <div class="erro" id="err"></div><button class="btn">Criar senha e entrar</button></form></div>`;
  if ($("#corr")) $("#corr").onclick = () => telaCorrigirSessao(s, info.email);
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn");
    if (f.get("s1") !== f.get("s2")) return ($("#err").textContent = "As senhas não são iguais.");
    b.disabled = true;
    try {
      await api("/api/primeiro-acesso", { method: "POST", body: { s, senha: f.get("s1") } });
      history.replaceState(null, "", location.pathname + "#/inicio");
      await signInWithEmailAndPassword(auth, info.email, f.get("s1"));
    } catch (er) { $("#err").textContent = traduz(er); b.disabled = false; }
  };
}


// Olhinho para mostrar/esconder a senha em qualquer campo de senha do app
const OLHO_ABERTO = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
const OLHO_FECHADO = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3l18 18M10.6 5.1A10.8 10.8 0 0 1 12 5c6.5 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6C3.8 8.4 2 12 2 12s3.5 7 10 7a10.4 10.4 0 0 0 5.4-1.5M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';
function poeOlhos(raiz) {
  raiz.querySelectorAll('input[type="password"]:not([data-olho])').forEach((i) => {
    i.dataset.olho = "1";
    const w = document.createElement("span"); w.className = "senha-w"; i.parentNode.insertBefore(w, i); w.appendChild(i);
    const b = document.createElement("button"); b.type = "button"; b.className = "olho"; b.setAttribute("aria-label", "Mostrar senha"); b.innerHTML = OLHO_ABERTO;
    b.onclick = () => { const ver = i.type === "password"; i.type = ver ? "text" : "password"; b.innerHTML = ver ? OLHO_FECHADO : OLHO_ABERTO; b.setAttribute("aria-label", ver ? "Esconder senha" : "Mostrar senha"); i.focus(); };
    w.appendChild(b);
  });
}
new MutationObserver(() => poeOlhos(document.body)).observe(document.body, { childList: true, subtree: true });

// ---------- correção de e-mail ----------
const avisoTipo = (e) => { const d = (e.split("@")[1] || "").toLowerCase(); const certo = { "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gmail.con": "gmail.com", "gmail.co": "gmail.com", "gmal.com": "gmail.com", "gamil.com": "gmail.com", "hotmial.com": "hotmail.com", "hotmail.con": "hotmail.com", "hotmai.com": "hotmail.com", "outlok.com": "outlook.com", "yaho.com": "yahoo.com", "icloud.con": "icloud.com" }[d]; return certo ? `Você quis dizer <b>${esc(e.split("@")[0])}@${certo}</b>?` : ""; };
function campoEmailDuplo() {
  return `<label class="campo"><span>E-mail certo (onde você quer receber o acesso)</span><input type="email" name="n1" autocomplete="email" required></label><p class="peq erro" id="tipo" style="margin-top:-8px"></p>
    <label class="campo"><span>Repita o e-mail certo</span><input type="email" name="n2" autocomplete="off" required></label>`;
}
function ligaEmailDuplo(form) { const i = form.querySelector("[name=n1]"); i.oninput = () => ($("#tipo").innerHTML = avisoTipo(i.value.trim())); }
function resultadoCorrecao(r) {
  if (r.analise) return `<div class="caixa card centro"><h2>Pedido recebido</h2><p class="sub mt">Encontramos sua compra (feita com <b>${esc(r.emailCompra)}</b>). Por segurança, esse caso precisa ser conferido pela nossa equipe antes de mudar o acesso.</p><a class="btn mt2" href="${WHATS}?text=${encodeURIComponent("Olá! Pedi a correção do e-mail da minha compra no app.")}">Falar no WhatsApp</a><a class="btn sec mt" href="#/entrar">Voltar para o login</a></div>`;
  if (r.mesmo) return `<div class="caixa card centro"><h2>Esse já é o e-mail da compra</h2><p class="sub mt">O acesso já está em <b>${esc(r.emailCompra)}</b>. Toque em "Esqueci minha senha" para receber o link.</p><a class="btn mt2" href="#/redefinir">Receber o link</a></div>`;
  return `<div class="caixa card centro"><h2>Pronto! ✅</h2><p class="sub mt">A compra feita com <b>${esc(r.emailCompra)}</b> agora está no e-mail <b>${esc(r.novoEmail)}</b>. Enviamos para ele um link para você criar sua senha (olhe também o spam).</p><a class="btn mt2" href="#/entrar">Ir para o login</a></div>`;
}
function telaCorrigirSessao(s, emailAtual) {
  tela.innerHTML = `<div class="caixa"><button class="voltar" onclick="location.reload()">‹ Voltar</button>
    <form class="card" id="f"><h2>Corrigir meu e-mail</h2><p class="sub mb">A compra foi feita com <b>${esc(emailAtual)}</b>. Digite o e-mail certo: o acesso passa para ele e sai do e-mail errado.</p>
      ${campoEmailDuplo()}<div class="erro" id="err"></div><button class="btn">Corrigir e receber o acesso</button></form></div>`;
  ligaEmailDuplo($("#f"));
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn");
    if (f.get("n1").trim().toLowerCase() !== f.get("n2").trim().toLowerCase()) return ($("#err").textContent = "Os e-mails não são iguais.");
    b.disabled = true;
    try { const r = await api("/api/corrigir-email", { method: "POST", body: { s, novoEmail: f.get("n1") } }); tela.innerHTML = resultadoCorrecao({ ...r, novoEmail: f.get("n1").trim().toLowerCase() }); }
    catch (er) { $("#err").textContent = er.message; b.disabled = false; }
  };
}
async function telaCorrigir() {
  $("#topo").hidden = true;
  let ofertas = []; try { ofertas = await api("/api/ofertas"); } catch {}
  tela.innerHTML = `<div class="caixa" style="margin-top:3vh"><a class="voltar" href="#/entrar">‹ Voltar</a>
    <form class="card" id="f"><h2>Paguei e não recebi o acesso</h2>
      <p class="sub mb">Quase sempre é o e-mail digitado errado na compra. Confirme os dados do pagamento e diga o e-mail certo.</p>
      <label class="campo"><span>O que você comprou?</span><select name="oferta" required><option value="">Escolha</option>${ofertas.map((o) => `<option value="${esc(o.id)}">${esc(o.nome)}</option>`).join("")}</select></label>
      <label class="campo"><span>Dia da compra</span><input type="date" name="data" required max="${new Date().toISOString().slice(0, 10)}"></label>
      <label class="campo"><span>4 últimos números do cartão</span><input name="final" inputmode="numeric" pattern="[0-9]{4}" maxlength="4" placeholder="0000" required></label>
      <p class="peq sub" style="margin:-8px 0 14px">Pagou com Apple Pay ou Google Pay? Pode usar os 4 números que aparecem na Carteira do celular.</p>
      ${campoEmailDuplo()}
      <label class="campo"><span>Seu WhatsApp (se precisarmos falar com você)</span><input name="whatsapp" inputmode="tel" placeholder="(00) 00000-0000"></label>
      <div class="erro" id="err"></div><button class="btn">Procurar minha compra</button></form>
    <p class="centro sub mt">Não conseguiu? <a href="${WHATS}">Chame no WhatsApp</a></p></div>`;
  ligaEmailDuplo($("#f"));
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn");
    if (f.get("n1").trim().toLowerCase() !== f.get("n2").trim().toLowerCase()) return ($("#err").textContent = "Os e-mails não são iguais.");
    b.disabled = true; b.textContent = "Procurando…";
    try { const r = await api("/api/corrigir-email", { method: "POST", body: { oferta: f.get("oferta"), data: f.get("data"), final: f.get("final"), novoEmail: f.get("n1"), whatsapp: f.get("whatsapp") } }); tela.innerHTML = resultadoCorrecao({ ...r, novoEmail: f.get("n1").trim().toLowerCase() }); }
    catch (er) { $("#err").textContent = er.message; b.disabled = false; b.textContent = "Procurar minha compra"; }
  };
}
// Link do e-mail (boas-vindas / esqueci a senha) abre aqui: cria a senha e já entra
async function telaCriarSenha(codigo) {
  $("#topo").hidden = true; carregando();
  let email;
  try { email = await verifyPasswordResetCode(auth, codigo); }
  catch { history.replaceState(null, "", location.pathname + "#/redefinir"); tela.innerHTML = `<div class="caixa card centro"><h2>Link expirado</h2><p class="sub mt">Por segurança, o link do e-mail vale por 1 hora e só pode ser usado uma vez. Peça um novo:</p><a class="btn mt2" href="#/redefinir">Receber novo link</a></div>`; return; }
  tela.innerHTML = `<div class="caixa"><div class="logo"><div class="marca-k">SHIN GI TAI</div><div class="sub">Área do aluno</div></div>
    <form class="card" id="f"><h2>Bem-vindo(a)! 💪</h2><p class="sub mb">Crie a senha que você vai usar para entrar no app.</p>
      <label class="campo"><span>Seu e-mail de acesso</span><input type="email" value="${esc(email)}" disabled></label>
      <label class="campo"><span>Crie uma senha (mínimo 8 caracteres)</span><input type="password" name="s1" minlength="8" autocomplete="new-password" required></label>
      <label class="campo"><span>Repita a senha</span><input type="password" name="s2" minlength="8" autocomplete="new-password" required></label>
      <div class="erro" id="err"></div><button class="btn">Criar senha e entrar</button></form></div>`;
  $("#f").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn");
    if (f.get("s1") !== f.get("s2")) return ($("#err").textContent = "As senhas não são iguais.");
    b.disabled = true;
    try {
      await confirmPasswordReset(auth, codigo, f.get("s1"));
      history.replaceState(null, "", location.pathname + "#/inicio");
      await signInWithEmailAndPassword(auth, email, f.get("s1"));
    } catch (er) { $("#err").textContent = traduz(er); b.disabled = false; }
  };
}

// ---------- telas do aluno ----------
async function carregarDados(forcar) { if (!dados || forcar) dados = await api("/api/eu"); $("#link-admin").hidden = !dados.admin; return dados; }
function progresso(c) { const ids = (c.modulos || []).flatMap((m) => m.aulas.map((a) => a.id)); const f = ids.filter((i) => dados.concluidas.includes(i)).length; return ids.length ? Math.round((f / ids.length) * 100) : 0; }
const DIAS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const DIAS_LONGO = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"];
const MODO = { iso: "Isométrica", neg: "Negativa", lento: "Lenta" };
const EXPLICA = {
  iso: "Isométrica: vá até a posição e segure parado, sem deixar o corpo descer.",
  neg: "Negativa: comece na posição final e desça o mais devagar que conseguir.",
  lento: "Execução lenta: controle a subida e a descida, sem embalo.",
};
const ls = { get: (k, d) => { try { const v = localStorage.getItem("sgt:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } }, set: (k, v) => { try { localStorage.setItem("sgt:" + k, JSON.stringify(v)); } catch {} } };
const cursosComTreino = () => dados.cursos.filter((c) => c.liberado && c.programa);
function semanaAno(d = new Date()) { const x = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())); const n = x.getUTCDay() || 7; x.setUTCDate(x.getUTCDate() + 4 - n); const a = new Date(Date.UTC(x.getUTCFullYear(), 0, 1)); return x.getUTCFullYear() + "-" + Math.ceil(((x - a) / 864e5 + 1) / 7); }
const chaveFeito = (cid, s, d) => `feito:${cid}:${semanaAno()}:${s}:${d}`;
function cursoAtual() { const cs = cursosComTreino(); const id = ls.get("curso"); return cs.find((c) => c.id === id) || cs[0]; }
const semanaAtual = (c) => Math.min(ls.get("semana:" + c.id, 0), c.programa.semanas.length - 1);
const temBA = () => ls.get("ba", true);
function blocosDoDia(dia) { return dia.blocos.filter((b) => (b.ba ? temBA() : b.semBA ? !temBA() : true)); }
const contaEx = (dia) => blocosDoDia(dia).filter((b) => !b.extra).reduce((n, b) => n + b.ex.length, 0);
const ordemSemana = [1, 2, 3, 4, 5, 6, 0];

function navAtiva(r) { $("#nav").hidden = false; document.body.classList.add("com-nav"); $("#nav").querySelectorAll("a").forEach((a) => a.classList.toggle("on", a.dataset.r === r)); }

async function telaInicio(diaSel) {
  await carregarDados(); navAtiva("inicio");
  const c = cursoAtual();
  if (!c) return telaAulas(true);
  const p = c.programa, si = semanaAtual(c), sem = p.semanas[si];
  const hoje = new Date().getDay();
  const ds = diaSel ?? hoje;
  const dia = sem.dias.find((x) => x.d === ds);
  const nome = dados.nome ? ", " + esc(dados.nome.split(" ")[0]) : "";
  const cs = cursosComTreino();
  tela.innerHTML = `<div class="ola"><h1>Bora treinar${nome}!</h1><p>${DIAS_LONGO[hoje]} · ${esc(c.titulo)}</p></div>
    ${cs.length > 1 ? `<div class="chips" id="cursos">${cs.map((x) => `<button class="chip ${x.id === c.id ? "on" : ""}" data-c="${x.id}">${esc(x.titulo)}</button>`).join("")}</div>` : ""}
    ${p.semanas.length > 1 ? `<div class="chips" id="semanas">${p.semanas.map((s, i) => `<button class="chip ${i === si ? "on" : ""}" data-s="${i}">${esc(s.titulo)}</button>`).join("")}</div>` : ""}
    <div class="semana">${ordemSemana.map((d) => { const x = sem.dias.find((y) => y.d === d); const feito = x && ls.get(chaveFeito(c.id, si, d), false);
      return `<button data-d="${d}" class="${x ? "" : "folga"} ${d === hoje ? "hoje" : ""} ${d === ds ? "sel" : ""} ${feito ? "feito" : ""}"><span class="dn">${DIAS[d]}</span><span class="cod">${x ? esc(x.cod) : "–"}</span></button>`; }).join("")}</div>
    ${dia ? `<a class="hero" href="#/dia/${c.id}/${si}/${dia.d}">
        <div class="rot">${ds === hoje ? "Treino de hoje" : DIAS_LONGO[ds]}</div><h2>${esc(dia.foco)}</h2>
        <div class="info"><span>${contaEx(dia)} exercícios</span><span>${blocosDoDia(dia).filter((b) => !b.extra).length} blocos</span></div>
        <span class="ir">${ls.get(chaveFeito(c.id, si, dia.d), false) ? "✓ Feito · ver de novo" : "Ver treino"} →</span>
        <div class="bon" id="heroBon"></div></a>`
      : (() => { const px = ordemSemana.slice(ordemSemana.indexOf(ds) + 1).concat(ordemSemana).map((d) => sem.dias.find((y) => y.d === d)).find(Boolean);
          return `<div class="hero descanso"><div class="rot">${DIAS_LONGO[ds]}</div><h2>Dia de descanso</h2><div class="info"><span>O músculo cresce no descanso. Recupere bem.</span></div>${px ? `<a class="ir" href="#/dia/${c.id}/${si}/${px.d}">Próximo: ${DIAS_LONGO[px.d].split("-")[0]} · ${esc(px.foco)} →</a>` : ""}</div>`; })()}
    ${c.id === "iniciantes" ? `<div class="opcao" id="ba"><span class="t"><b>Tenho barra baixa</b><br><span class="sub">Para a barra australiana. Sem ela, o treino troca por mais ciclos na barra fixa.</span></span><span class="chave ${temBA() ? "on" : ""}"></span></div>` : ""}
    ${p.nota3x ? `<div class="dica">💡 ${esc(p.nota3x)}</div>` : ""}
    <div class="secao"><h2>Sua semana</h2></div>
    <div class="dias">${sem.dias.map((x) => `<a class="dia ${ls.get(chaveFeito(c.id, si, x.d), false) ? "ok" : ""}" href="#/dia/${c.id}/${si}/${x.d}"><span class="n">${esc(x.cod)}</span><span class="t"><b>${DIAS_LONGO[x.d]}</b><span>${esc(x.foco)} · ${contaEx(x)} exercícios</span></span><span class="seta">›</span></a>`).join("")}</div>
    ${p.circuitos ? cartaoCircuitos(c) : ""}
    ${outrosCursos()}${instalarDica()}${avisoLegal(c.titulo)}`;
  const heroEx = dia ? (blocosDoDia(dia).find((b) => !b.aq) || blocosDoDia(dia)[0]).ex[0] : null;
  if ($("#heroBon")) animar($("#heroBon"), heroEx.p, heroEx.m, undefined, { perto: "#ffffff", longe: "#6b707b", chao: "rgba(255,255,255,.12)", equip: "#6b707b", borda: "#24262d" }, heroEx.n);
  tela.querySelectorAll(".semana button").forEach((b) => (b.onclick = () => telaInicio(+b.dataset.d)));
  tela.querySelectorAll("#cursos .chip").forEach((b) => (b.onclick = () => { ls.set("curso", b.dataset.c); telaInicio(ds); }));
  tela.querySelectorAll("#semanas .chip").forEach((b) => (b.onclick = () => { ls.set("semana:" + c.id, +b.dataset.s); telaInicio(ds); }));
  if ($("#ba")) $("#ba").onclick = () => { ls.set("ba", !temBA()); telaInicio(ds); };
}
function outrosCursos() {
  const bloq = dados.cursos.filter((c) => !c.liberado);
  if (!bloq.length) return "";
  return `<div class="secao"><h2>Próximos passos</h2></div><div class="cursos">${bloq.map((c) => {
    const capa = c.capa ? `style="background-image:url('${esc(c.capa)}')"` : "";
    const comprar = c.ofertaVenda && !c.emBreve ? `<a class="btn peq mt" href="${API}/comprar/${c.ofertaVenda}?email=${encodeURIComponent(dados.email)}">Desbloquear</a>` : "";
    return `<div class="curso bloq"><div class="capa" ${capa}></div><span class="selo">${c.emBreve ? "Em breve" : "🔒 Bloqueado"}</span><div class="corpo"><h3>${esc(c.titulo)}</h3><p class="sub peq">${esc(c.descricao).slice(0, 120)}</p>${comprar}</div></div>`;
  }).join("")}</div>`;
}
function avisoLegal(nome) {
  const prog = nome ? `o programa "${esc(nome)}" possui` : "os programas do Método Shin Gi Tai possuem";
  return `<footer class="aviso-legal"><b>@magno.riibeiro</b><p>Aviso legal: ${prog} caráter exclusivamente educacional e informativo, baseado na experiência pessoal do autor. A prática de exercícios físicos envolve riscos; consulte um médico antes de iniciar. Os criadores isentam-se de responsabilidade por lesões decorrentes da execução dos treinos e não garantem resultados idênticos para todos os alunos.</p><p>© ${new Date().getFullYear()} Método Shin Gi Tai. Todos os direitos reservados.</p></footer>`;
}
function instalarDica() {
  if (matchMedia("(display-mode: standalone)").matches || navigator.standalone) return "";
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  return `<div class="instalar">📲 <b>Coloque o app na tela do celular:</b> ${ios ? "toque em Compartilhar (quadrado com seta) → <b>Adicionar à Tela de Início</b>." : "toque nos três pontinhos do navegador → <b>Instalar app</b> ou <b>Adicionar à tela inicial</b>."}</div>`;
}

async function telaDia(cid, si, d) {
  await carregarDados(); navAtiva("inicio");
  const c = dados.cursos.find((x) => x.id === cid && x.liberado && x.programa);
  if (!c) return (location.hash = "#/inicio");
  si = +si; d = +d;
  const sem = c.programa.semanas[si], dia = sem?.dias.find((x) => x.d === d);
  if (!dia) return (location.hash = "#/inicio");
  const blocos = blocosDoDia(dia);
  const marc = ls.get(`marc:${cid}:${semanaAno()}:${si}:${d}`, []);
  const todos = []; // lista plana para "próximo exercício"
  blocos.forEach((b, bi) => b.ex.forEach((e, ei) => todos.push({ ...e, k: bi + "-" + ei, bloco: b.t })));
  const feito = ls.get(chaveFeito(cid, si, d), false);
  tela.innerHTML = `<a class="voltar" href="#/inicio">‹ Início</a>
    <div class="cab-dia"><span class="n">${esc(dia.cod)}</span><div><h1>${esc(dia.foco)}</h1><p>${DIAS_LONGO[d]} · ${esc(sem.titulo)}</p></div></div>
    <div class="resumo"><span>${contaEx(dia)} exercícios</span><span>⏱ Descanso ${esc(c.programa.descanso)}</span></div>
    <div class="dica">🔁 <b>Ciclo</b> = fazer os exercícios do bloco em sequência, sem intervalo. Descanse só no fim do ciclo. Toque em um exercício para ver como é.</div>
    ${blocos.map((b, bi) => `<div class="bloco ${b.aq ? "aq" : ""} ${b.extra ? "extra" : ""}"><div class="bloco-t">${esc(b.t)}</div><div class="lista">
      ${b.ex.map((e, ei) => { const k = bi + "-" + ei; return `<div class="ex ${marc.includes(k) ? "marcado" : ""}" data-k="${k}"><span class="mini-b">${svgEstatico(e.p, e.m, e.n)}</span>
        <span class="t"><b>${esc(e.n)}</b><span class="r"><span class="reps">${esc(e.r)}${/^\d/.test(e.r) && !/seg|cada/.test(e.r) ? " reps" : ""}</span>${MODO[e.m] ? `<span class="modo ${e.m}">${MODO[e.m]}</span>` : ""}</span></span>
        <span class="check" data-c="${k}">✓</span></div>`; }).join("")}
      ${b.obs ? `<div class="obs">${esc(b.obs)}</div>` : ""}</div></div>`).join("")}
    ${c.programa.piramide && blocos.some((b) => b.ex.some((e) => /Pirâmide/.test(e.n))) ? `<div class="dica">${esc(c.programa.piramide)}</div>` : ""}
    ${c.programa.pdfs?.[String(si + 1)] ? `<a class="btn sec mt" href="#/aula/${cid}/${c.programa.pdfs[String(si + 1)]}">📄 Ver treino em PDF</a>` : ""}
    <div class="barra-fim"><button class="btn ${feito ? "verde" : "escuro"}" id="concluir">${feito ? "✓ Treino concluído" : "Concluir treino de hoje"}</button></div>${avisoLegal(c.titulo)}`;
  tela.querySelectorAll(".ex").forEach((el) => (el.onclick = (ev) => {
    const k = el.dataset.k;
    if (ev.target.closest(".check")) {
      const m = ls.get(`marc:${cid}:${semanaAno()}:${si}:${d}`, []); const i = m.indexOf(k);
      i >= 0 ? m.splice(i, 1) : m.push(k); ls.set(`marc:${cid}:${semanaAno()}:${si}:${d}`, m); el.classList.toggle("marcado");
      return;
    }
    abrirExercicio(cid, todos, todos.findIndex((x) => x.k === k));
  }));
  $("#concluir").onclick = () => { const v = !ls.get(chaveFeito(cid, si, d), false); ls.set(chaveFeito(cid, si, d), v); if (v) { aviso("Treino concluído! 💪 Bom trabalho."); location.hash = "#/inicio"; } else telaDia(cid, si, d); };
}

let pararAnim = null;
function fecharFolha() { const f = $(".folha"), v = $(".veu"); if (!f) return; f.classList.remove("on"); v.classList.remove("on"); if (pararAnim) pararAnim(); setTimeout(() => { f.remove(); v.remove(); }, 260); }
function abrirExercicio(cid, todos, i) {
  const e = todos[i]; if (!e) return;
  let f = $(".folha"), v = $(".veu");
  if (!f) {
    v = document.createElement("div"); v.className = "veu"; v.onclick = fecharFolha; document.body.appendChild(v);
    f = document.createElement("div"); f.className = "folha"; document.body.appendChild(f);
    requestAnimationFrame(() => { v.classList.add("on"); f.classList.add("on"); });
  }
  if (pararAnim) pararAnim();
  const prox = todos[i + 1];
  f.innerHTML = `<div class="puxador"></div><button class="fechar" aria-label="Fechar"><svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
    <div class="palco" id="palco"></div>
    <p class="sub peq mt">${esc(e.bloco)}</p><h2 style="margin-top:2px">${esc(e.n)}</h2>
    <div class="r" style="display:flex;gap:8px;margin-top:8px;align-items:center"><span class="reps" style="font-size:16px">${esc(e.r)}${/^\d/.test(e.r) && !/seg|cada/.test(e.r) ? " repetições" : ""}</span>${MODO[e.m] ? `<span class="modo ${e.m}">${MODO[e.m]}</span>` : ""}</div>
    ${EXPLICA[e.m] ? `<p class="explica">${EXPLICA[e.m]}</p>` : ""}
    <div class="acoes">${e.a ? `<a class="btn" href="#/aula/${cid}/${e.a}">▶ Assistir à aula deste exercício</a>` : ""}
      ${prox ? `<button class="btn sec" id="prox"><span class="sub peq" style="display:block;font-weight:500">Próximo exercício</span>${esc(prox.n)} →</button>` : `<button class="btn sec" id="fim">Fechar</button>`}</div>`;
  pararAnim = animar($("#palco", f), e.p, e.m, undefined, undefined, e.n);
  $(".fechar", f).onclick = fecharFolha;
  if ($("#prox", f)) $("#prox", f).onclick = () => abrirExercicio(cid, todos, i + 1);
  if ($("#fim", f)) $("#fim", f).onclick = fecharFolha;
  const link = $("a.btn", f); if (link) link.onclick = () => { if (pararAnim) pararAnim(); f.remove(); v.remove(); };
}

// ---------- Circuitos SHIN GI TAI (extra, fora da semana) ----------
const FORMATO = { amrap: "Máximo de voltas", tempo: "Contra o relógio", emom: "A cada minuto" };
const COMO = {
  amrap: (x) => `Faça o circuito em sequência, sem parar, e repita o máximo de voltas que conseguir em ${x.min} minutos. Anote quantas voltas fez e tente bater na próxima.`,
  tempo: (x) => x.voltas > 1 ? `Complete ${x.voltas} voltas do circuito o mais rápido que conseguir, com boa execução. Descanse só se precisar. Anote o tempo e tente bater na próxima.` : `Desafio: complete o circuito uma vez, na ordem, o mais rápido que conseguir. Pode dividir as repetições, mas só passa para o próximo exercício depois de terminar o anterior. Anote o tempo e tente bater na próxima.`,
  emom: (x) => `No começo de cada minuto, faça o exercício da vez e descanse o que sobrar do minuto. No minuto seguinte, passe para o próximo exercício. São ${x.min} minutos no total.`,
};
const durCirc = (x) => (x.f === "tempo" ? (x.voltas > 1 ? `${x.voltas} voltas` : "1 volta (desafio)") : `${x.min} min`);
const exCirc = (e) => (e.semBA && !temBA() ? { ...e.semBA } : e);
let pararCrono = null;
function cartaoCircuitos(c) {
  const k = c.programa.circuitos;
  return `<div class="secao circ-secao"><h2>${esc(k.titulo)} <span class="tag-extra">Extra</span></h2></div>
    <p class="circ-aviso">${esc(k.aviso)}</p>
    <div class="dias"><a class="dia circ" href="#/circuitos/${c.id}"><span class="n">🔥</span><span class="t"><b>Treinos de resistência</b><span>${k.lista.length} circuitos para treinar a mais</span></span><span class="seta">›</span></a></div>`;
}
async function telaCircuitos(cid, filtro) {
  await carregarDados(); navAtiva("inicio");
  const c = dados.cursos.find((x) => x.id === cid && x.liberado && x.programa?.circuitos);
  if (!c) return (location.hash = "#/inicio");
  const k = c.programa.circuitos, f = filtro || "", porCat = !!k.categorias;
  const lista = k.lista.filter((x) => !f || (porCat ? x.cat === f : x.f === f));
  const filtros = porCat ? k.categorias : Object.entries(FORMATO);
  tela.innerHTML = `<a class="voltar" href="#/inicio">‹ Início</a>
    <div class="ola"><h1>${esc(k.titulo)}</h1><p>${esc(c.titulo)}</p></div>
    <p class="circ-aviso">${esc(k.aviso)}</p>
    <div class="chips" id="formatos"><button class="chip ${!f ? "on" : ""}" data-f="">Todos</button>${filtros.map(([id, t]) => `<button class="chip ${f === id ? "on" : ""}" data-f="${id}">${esc(t)}</button>`).join("")}</div>
    <p class="circ-conta">${lista.length} circuito${lista.length === 1 ? "" : "s"}</p>
    <div class="dias">${lista.map((x) => { const u = ls.get(`circ:${cid}:${x.cod}`, null);
      return `<a class="dia circ-item f-${x.f} ${x.cat ? "c-" + x.cat : ""}" href="#/circuito/${cid}/${x.cod}"><span class="n">${esc(x.cod)}</span><span class="t"><b>${esc(x.t)}</b><span>${FORMATO[x.f]} · ${durCirc(x)} · ${x.ex.length} exercícios${u ? ` · último: ${esc(u)}` : ""}</span></span><span class="seta">›</span></a>`; }).join("")}</div>
    ${avisoLegal(c.titulo)}`;
  tela.querySelectorAll("#formatos .chip").forEach((b) => (b.onclick = () => telaCircuitos(cid, b.dataset.f)));
}
async function telaCircuito(cid, cod) {
  await carregarDados(); navAtiva("inicio");
  const c = dados.cursos.find((x) => x.id === cid && x.liberado && x.programa?.circuitos);
  const x = c?.programa.circuitos.lista.find((y) => y.cod === cod);
  if (!x) return (location.hash = "#/inicio");
  const k = c.programa.circuitos;
  const exs = x.ex.map(exCirc);
  const todos = exs.map((e, i) => ({ ...e, k: String(i), bloco: `${x.cod} · ${x.t}` }));
  const trocou = x.ex.some((e) => e.semBA) && !temBA();
  tela.innerHTML = `<a class="voltar" href="#/circuitos/${cid}">‹ Circuitos</a>
    <div class="cab-dia"><span class="n">${esc(x.cod)}</span><div><h1>${esc(x.t)}</h1><p>${FORMATO[x.f]} · ${durCirc(x)}</p></div></div>
    <div class="dica">⏱ <b>Como fazer:</b> ${COMO[x.f](x)}</div>
    <div class="crono" id="crono"></div>
    <div class="bloco"><div class="bloco-t">${x.f === "emom" ? "Um exercício por minuto, nesta ordem" : "Circuito, sem parar"}</div><div class="lista">
      ${exs.map((e, i) => `<div class="ex" data-k="${i}"><span class="mini-b">${svgEstatico(e.p, e.m, e.n)}</span>
        <span class="t"><b>${x.f === "emom" ? `<span class="min-n">Min ${i + 1}</span> ` : ""}${esc(e.n)}</b><span class="r"><span class="reps">${esc(e.r)}${/^\d/.test(e.r) && !/seg|cada/.test(e.r) ? " reps" : ""}</span>${MODO[e.m] ? `<span class="modo ${e.m}">${MODO[e.m]}</span>` : ""}</span></span><span class="seta">›</span></div>`).join("")}
      ${trocou ? `<div class="obs">Sem barra baixa: a barra australiana foi trocada pela negativa na barra fixa.</div>` : ""}</div></div>
    <div class="dica">🔥 ${esc(k.aquecimento)}</div>
    <div class="dica">💡 ${esc(k.dica)}</div>
    <p class="circ-aviso mt">${esc(k.aviso)}</p>
    ${avisoLegal(c.titulo)}`;
  tela.querySelectorAll(".ex").forEach((el) => (el.onclick = () => abrirExercicio(cid, todos, +el.dataset.k)));
  montarCrono($("#crono"), x, exs, cid);
}
function montarCrono(el, x, exs, cid) {
  const total = x.f === "tempo" ? 0 : x.min * 60;
  let seg = 0, rodando = false, voltas = 0, t = null, ultimoMin = -1;
  const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  const vibra = (p) => { try { navigator.vibrate && navigator.vibrate(p); } catch {} };
  const desenha = () => {
    const fim = total && seg >= total;
    const mostra = x.f === "tempo" ? seg : Math.max(total - seg, 0);
    let sub = "";
    if (x.f === "emom") { const m = Math.min(Math.floor(seg / 60), x.min - 1); const e = exs[m % exs.length]; sub = fim ? "Fim! Bom trabalho." : `Minuto ${m + 1} de ${x.min} · <b>${esc(e.r)} ${esc(e.n)}</b>`; }
    else if (x.f === "amrap") sub = fim ? `Fim! Você fez <b>${voltas}</b> volta${voltas === 1 ? "" : "s"}.` : `Voltas completas: <b>${voltas}</b>`;
    else if (x.voltas === 1) sub = voltas >= 1 ? `Desafio feito em <b>${mmss(seg)}</b>!` : `Desafio valendo tempo`;
    else sub = voltas >= x.voltas ? `Terminou as ${x.voltas} voltas em <b>${mmss(seg)}</b>!` : `Volta <b>${Math.min(voltas + 1, x.voltas)}</b> de ${x.voltas}`;
    const acabou = fim || (x.f === "tempo" && voltas >= x.voltas);
    el.innerHTML = `<div class="crono-t">${mmss(mostra)}</div><div class="crono-s">${sub}</div>
      <div class="crono-b">${acabou ? `<button class="btn sec" data-a="zera">Recomeçar</button>`
        : `<button class="btn ${rodando ? "sec" : ""}" data-a="play">${rodando ? "Pausar" : seg ? "Continuar" : "Começar"}</button>${x.f !== "emom" && seg ? `<button class="btn" data-a="volta">${x.voltas === 1 ? "Terminei" : "+1 volta"}</button>` : ""}${seg && !rodando ? `<button class="btn sec" data-a="zera">Zerar</button>` : ""}`}</div>`;
    el.querySelectorAll("button").forEach((b) => (b.onclick = () => acao(b.dataset.a)));
  };
  const para = () => { clearInterval(t); t = null; rodando = false; };
  const salva = () => { const r = x.f === "amrap" ? `${voltas} volta${voltas === 1 ? "" : "s"}` : x.f === "tempo" ? mmss(seg) : "feito"; ls.set(`circ:${cid}:${x.cod}`, r); };
  const tick = () => {
    seg++;
    if (x.f === "emom") { const m = Math.floor(seg / 60); if (m !== ultimoMin && seg < total) { ultimoMin = m; vibra(300); } }
    if (total && seg >= total) { para(); vibra([300, 150, 300, 150, 600]); salva(); }
    desenha();
  };
  const acao = (a) => {
    if (a === "play") { if (rodando) para(); else { rodando = true; if (!seg && x.f === "emom") { ultimoMin = 0; vibra(200); } t = setInterval(tick, 1000); } }
    if (a === "volta") { voltas++; if (x.f === "tempo" && voltas >= x.voltas) { para(); vibra([300, 150, 600]); salva(); } }
    if (a === "zera") { para(); seg = 0; voltas = 0; ultimoMin = -1; }
    desenha();
  };
  pararCrono = para;
  desenha();
}

async function telaAulas(semTreino) {
  await carregarDados(); navAtiva(semTreino ? "inicio" : "aulas");
  const lib = dados.cursos.filter((c) => c.liberado);
  const card = (c) => { const capa = c.capa ? `style="background-image:url('${esc(c.capa)}')"` : ""; const p = progresso(c);
    return `<a class="curso" href="#/curso/${c.id}"><div class="capa" ${capa}></div><span class="selo on">${p}% assistido</span><div class="corpo"><h3>${esc(c.titulo)}</h3><div class="barra"><i style="width:${p}%"></i></div>${c.acessoAte ? `<p class="sub peq mt">Acesso até ${new Date(c.acessoAte).toLocaleDateString("pt-BR")}</p>` : ""}</div></a>`; };
  tela.innerHTML = `<div class="ola"><h1>Suas aulas</h1><p>Todas as videoaulas e materiais dos seus cursos.</p></div>
    ${lib.length ? `<div class="cursos mt">${lib.map(card).join("")}</div>` : `<div class="card sub mt">Você ainda não tem cursos liberados neste e-mail (${esc(dados.email)}). Se você comprou com outro e-mail, saia e entre com ele.</div>`}
    ${outrosCursos()}${semTreino ? instalarDica() : ""}${avisoLegal(lib.length === 1 ? lib[0].titulo : "")}`;
}
async function telaPerfil() {
  await carregarDados(); navAtiva("perfil");
  tela.innerHTML = `<div class="ola"><h1>Perfil</h1><p>${esc(dados.email)}</p></div>
    <div class="lista mt">${dados.admin ? `<a class="perfil-l" href="#/admin">⚙️ <span style="flex:1">Painel do administrador</span><span class="seta">›</span></a>` : ""}
      <a class="perfil-l" href="${SITE}">🛒 <span style="flex:1">Conhecer outros treinos</span><span class="seta">›</span></a>
      <button class="perfil-l" id="redef">🔑 <span style="flex:1">Trocar minha senha</span><span class="seta">›</span></button>
      <button class="perfil-l" id="sair" style="color:#dc2626">↩ <span style="flex:1">Sair da conta</span></button></div>${instalarDica()}${avisoLegal("")}`;
    $("#redef").onclick = async () => { try { await api("/api/enviar-link", { method: "POST", body: { email: dados.email } }); aviso("Enviamos um link para " + dados.email); } catch (er) { aviso(traduz(er)); } };
}
async function telaCurso(id) {
  await carregarDados(); navAtiva("aulas");
  const c = dados.cursos.find((x) => x.id === id);
  if (!c || !c.liberado) return (location.hash = "#/aulas");
  tela.innerHTML = `<a class="voltar" href="#/aulas">‹ Aulas</a><h1>${esc(c.titulo)}</h1><p class="sub">${esc(c.descricao)}</p>
    ${c.modulos.map((m, i) => `<details class="modulo" ${i === 0 ? "open" : ""}><summary><span>${esc(m.titulo)}</span><span class="sub peq">${m.aulas.length}</span></summary>
      ${m.aulas.map((a) => `<a class="aula ${dados.concluidas.includes(a.id) ? "feita" : ""}" href="#/aula/${c.id}/${a.id}"><span class="ic">${dados.concluidas.includes(a.id) ? "✓" : a.tipo === "pdf" ? "PDF" : "▶"}</span><span class="t">${esc(a.titulo)}</span><span class="d">${fmtDur(a.duracao)}</span></a>`).join("")}</details>`).join("")}${avisoLegal(c.titulo)}`;
}
async function telaAula(cid, aid) {
  await carregarDados(); navAtiva("aulas");
  const c = dados.cursos.find((x) => x.id === cid);
  if (!c || !c.liberado) return (location.hash = "#/inicio");
  const todas = c.modulos.flatMap((m) => m.aulas.map((a) => ({ ...a, modulo: m.titulo })));
  const i = todas.findIndex((a) => a.id === aid); const a = todas[i]; if (!a) return (location.hash = "#/curso/" + cid);
  const prox = todas[i + 1], ant = todas[i - 1];
  const feita = dados.concluidas.includes(a.id);
  tela.innerHTML = `<button class="voltar" id="volta">‹ Voltar</button><p class="sub peq">${esc(a.modulo)}</p><h2 class="mb">${esc(a.titulo)}</h2>
    <div id="midia" class="${a.tipo === "pdf" ? "card centro" : "video"}"><div class="carregando" style="height:auto"><span></span></div></div>
    ${a.descricao ? `<p class="mt">${esc(a.descricao)}</p>` : ""}
    <button class="btn ${feita ? "sec" : "verde"} mt" id="feito">${feita ? "✓ Assistida (desmarcar)" : "Marcar como assistida"}</button>
    <div class="linha mt">${ant ? `<a class="btn sec" href="#/aula/${cid}/${ant.id}">‹ Anterior</a>` : "<span></span>"}${prox ? `<a class="btn sec" href="#/aula/${cid}/${prox.id}">Próxima ›</a>` : "<span></span>"}</div>${avisoLegal(c.titulo)}`;
  $("#volta").onclick = () => (history.length > 1 ? history.back() : (location.hash = "#/curso/" + cid));
  $("#feito").onclick = async () => {
    const novo = !dados.concluidas.includes(a.id);
    dados.concluidas = novo ? [...dados.concluidas, a.id] : dados.concluidas.filter((x) => x !== a.id);
    api("/api/progresso", { method: "POST", body: { aula: a.id, feito: novo } }).catch(() => {});
    telaAula(cid, aid);
  };
  try {
    const r = await api(`/api/arquivo/${cid}/${aid}`);
    const m = $("#midia");
    if (a.tipo === "pdf") m.innerHTML = `<p class="mb">📄 Material em PDF</p><a class="btn" href="${esc(r.url)}" target="_blank" rel="noopener">Abrir PDF</a>`;
    else if (r.provedor === "bunny") m.innerHTML = `<iframe src="${esc(r.url)}" allow="autoplay;fullscreen;picture-in-picture" allowfullscreen></iframe>`;
    else {
      m.innerHTML = `<video controls playsinline preload="metadata" controlslist="nodownload" disablepictureinpicture src="${esc(r.url)}"></video>`;
      const v = $("video", m); v.oncontextmenu = (e) => e.preventDefault();
      v.onloadedmetadata = () => { if (v.videoWidth > v.videoHeight) m.classList.add("h"); };
      v.onended = () => { if (!dados.concluidas.includes(a.id)) $("#feito").click(); };
    }
  } catch (e) { $("#midia").innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}

// ---------- painel do administrador ----------
let cat = null, aba = "cursos";
const novoId = (p) => p + "-" + Math.random().toString(36).slice(2, 8);
async function telaAdmin(sub) {
  await carregarDados(); if (!dados.admin) return (location.hash = "#/inicio");
  aba = sub || aba;
  tela.innerHTML = `<a class="voltar" href="#/perfil">‹ Voltar ao app</a><h1>Painel</h1><div class="abas">${[["cursos", "Cursos"], ["ofertas", "Ofertas"], ["alunos", "Alunos"], ["correcoes", "Correções de e-mail"], ["email", "E-mail"], ["vendas", "Vendas"]].map(([x, n]) => `<button data-a="${x}" class="${x === aba ? "on" : ""}">${n}</button>`).join("")}</div><div id="adm"><div class="carregando"><span></span></div></div>`;
  tela.querySelectorAll(".abas button").forEach((b) => (b.onclick = () => (location.hash = "#/admin/" + b.dataset.a)));
  const el = $("#adm");
  try {
    if (aba === "cursos" || aba === "ofertas") cat = await api("/api/admin/catalogo");
    if (aba === "cursos") return admCursos(el);
    if (aba === "ofertas") return admOfertas(el);
    if (aba === "alunos") return admAlunos(el);
    if (aba === "vendas") return admVendas(el);
    if (aba === "correcoes") return admCorrecoes(el);
    if (aba === "email") return admEmail(el);
  } catch (e) { el.innerHTML = `<p class="erro">${esc(e.message)}</p>`; }
}
function admCursos(el) {
  const cs = cat.cursos.sort((a, b) => (a.ordem || 0) - (b.ordem || 0));
  el.innerHTML = cs.map((c) => `<div class="item"><span class="t"><b>${esc(c.titulo)}</b><br><span class="sub peq">${c.id} · ${(c.modulos || []).reduce((n, m) => n + m.aulas.length, 0)} aulas ${c.ativo === false ? "· <span class='tag no'>oculto</span>" : ""}${c.emBreve ? "<span class='tag'>em breve</span>" : ""}</span></span><a class="btn peq sec" href="#/admin-curso/${c.id}">Editar</a></div>`).join("") +
    `<form id="novo" class="card mt"><h3>Novo curso</h3><p class="sub peq mb">Ex.: identificador <b>muscle-up</b>, título <b>Muscle Up</b></p><div class="linha"><input name="id" placeholder="identificador" pattern="[a-z0-9-]+" required><input name="titulo" placeholder="Título" required></div><button class="btn mt">Criar curso</button></form>`;
  $("#novo").onsubmit = async (e) => {
    e.preventDefault(); const f = new FormData(e.target);
    try { await api("/api/admin/curso/" + f.get("id"), { method: "PUT", body: { titulo: f.get("titulo"), ordem: cs.length + 1, emBreve: true, modulos: [] } }); location.hash = "#/admin-curso/" + f.get("id"); } catch (er) { aviso(er.message); }
  };
}
async function telaAdminCurso(id) {
  await carregarDados(); if (!dados.admin) return (location.hash = "#/inicio");
  cat = await api("/api/admin/catalogo");
  const c = JSON.parse(JSON.stringify(cat.cursos.find((x) => x.id === id)));
  c.modulos = c.modulos || [];
  const desenha = () => {
    tela.innerHTML = `<a class="voltar" href="#/admin/cursos">← Cursos</a><h2>${esc(c.titulo)}</h2>
    <div class="card mt">
      <label class="campo"><span>Título</span><input id="ct" value="${esc(c.titulo)}"></label>
      <label class="campo"><span>Descrição</span><textarea id="cd">${esc(c.descricao || "")}</textarea></label>
      <label class="campo"><span>Imagem de capa (link)</span><input id="cc" value="${esc(c.capa || "")}"></label>
      <div class="linha"><label class="campo"><span>Ordem</span><input id="co" type="number" value="${c.ordem || 0}"></label>
      <label class="campo"><span>Oferta para desbloquear</span><select id="cv"><option value="">—</option>${cat.ofertas.map((o) => `<option ${o.id === c.ofertaVenda ? "selected" : ""}>${o.id}</option>`).join("")}</select></label></div>
      <label class="linha"><span style="flex:0"><input type="checkbox" id="cb" ${c.emBreve ? "checked" : ""} style="width:auto"></span><span>Mostrar como “Em breve”</span></label>
      <label class="linha mt"><span style="flex:0"><input type="checkbox" id="ca" ${c.ativo !== false ? "checked" : ""} style="width:auto"></span><span>Visível no app</span></label>
    </div>
    ${c.modulos.map((m, mi) => `<div class="card mt"><div class="linha"><input data-m="${mi}" class="mt-tit" value="${esc(m.titulo)}"><span style="flex:0;display:flex;gap:4px"><button class="mini" data-acao="msobe" data-m="${mi}">↑</button><button class="mini" data-acao="mdesce" data-m="${mi}">↓</button><button class="mini" data-acao="mdel" data-m="${mi}">✕</button></span></div>
      ${m.aulas.map((a, ai) => `<div class="item"><span class="ic">${a.tipo === "pdf" ? "📄" : "🎬"}</span><input class="t au-tit" data-m="${mi}" data-a="${ai}" value="${esc(a.titulo)}" style="padding:8px"><span class="tag ${a.arquivo ? "ok" : "no"}">${a.arquivo ? "arquivo ok" : "sem arquivo"}</span><button class="mini" data-acao="asobe" data-m="${mi}" data-a="${ai}">↑</button><button class="mini" data-acao="adesce" data-m="${mi}" data-a="${ai}">↓</button><button class="mini" data-acao="adel" data-m="${mi}" data-a="${ai}">✕</button></div>`).join("")}
      <div class="item"><input type="file" data-m="${mi}" class="up" accept="video/*,application/pdf" style="padding:8px"></div><p class="sub peq">Escolha um vídeo ou PDF para adicionar uma aula neste módulo.</p></div>`).join("")}
    <button class="btn sec mt" id="nmod">+ Adicionar módulo</button>
    <button class="btn mt" id="salvar">Salvar curso</button>`;
    const ler = () => {
      c.titulo = $("#ct").value; c.descricao = $("#cd").value; c.capa = $("#cc").value || null; c.ordem = Number($("#co").value); c.ofertaVenda = $("#cv").value || null; c.emBreve = $("#cb").checked; c.ativo = $("#ca").checked;
      tela.querySelectorAll(".mt-tit").forEach((i) => (c.modulos[i.dataset.m].titulo = i.value));
      tela.querySelectorAll(".au-tit").forEach((i) => (c.modulos[i.dataset.m].aulas[i.dataset.a].titulo = i.value));
    };
    const troca = (arr, i, j) => { if (j < 0 || j >= arr.length) return; [arr[i], arr[j]] = [arr[j], arr[i]]; };
    tela.querySelectorAll("[data-acao]").forEach((b) => (b.onclick = () => {
      ler(); const m = +b.dataset.m, a = +b.dataset.a, ac = b.dataset.acao;
      if (ac === "msobe") troca(c.modulos, m, m - 1); if (ac === "mdesce") troca(c.modulos, m, m + 1);
      if (ac === "mdel" && confirm("Remover este módulo e as aulas dele do app? (os arquivos continuam guardados)")) c.modulos.splice(m, 1);
      if (ac === "asobe") troca(c.modulos[m].aulas, a, a - 1); if (ac === "adesce") troca(c.modulos[m].aulas, a, a + 1);
      if (ac === "adel" && confirm("Remover esta aula do app?")) c.modulos[m].aulas.splice(a, 1);
      desenha();
    }));
    $("#nmod").onclick = () => { ler(); c.modulos.push({ id: novoId("m"), titulo: "Novo módulo", aulas: [] }); desenha(); };
    tela.querySelectorAll(".up").forEach((inp) => (inp.onchange = async () => {
      const f = inp.files[0]; if (!f) return; ler();
      const tipo = f.type === "application/pdf" ? "application/pdf" : (f.type || "video/mp4");
      try {
        aviso("Enviando " + f.name + "… não feche a tela.", 600000);
        const u = await api("/api/admin/upload", { method: "POST", body: { curso: id, nome: f.name, tipo } });
        const r = await fetch(u.url, { method: "PUT", headers: { "Content-Type": tipo }, body: f });
        if (!r.ok) throw new Error("Falha no envio do arquivo.");
        c.modulos[inp.dataset.m].aulas.push({ id: novoId("a"), titulo: f.name.replace(/\.[^.]+$/, ""), tipo: tipo === "application/pdf" ? "pdf" : "video", arquivo: u.arquivo });
        await api("/api/admin/curso/" + id, { method: "PUT", body: c });
        aviso("Aula adicionada e salva!"); desenha();
      } catch (e) { aviso(e.message); }
    }));
    $("#salvar").onclick = async () => { ler(); try { await api("/api/admin/curso/" + id, { method: "PUT", body: c }); dados = null; aviso("Curso salvo!"); } catch (e) { aviso(e.message); } };
  };
  desenha();
}
function admOfertas(el) {
  el.innerHTML = cat.ofertas.map((o) => `<div class="card mt"><h3>${esc(o.nome)} ${o.ativo ? "<span class='tag ok'>à venda</span>" : "<span class='tag no'>pausada</span>"}</h3>
    <p class="sub peq">${o.id} · ${brl(o.precoCentavos)} · ${{ vitalicio: "acesso vitalício", anual: `acesso por ${o.dias || 365} dias`, mensal: "assinatura mensal" }[o.tipo]} · libera: ${o.cursos.join(", ")}</p>
    <div class="item"><span class="t peq">${API}/comprar/${o.id}</span><button class="mini" data-c="${API}/comprar/${o.id}">⧉</button></div></div>`).join("") +
    `<p class="sub peq mt">Para criar ou mudar ofertas (pacotes, acesso de 1 ano, assinatura mensal), peça ao Claude no chat.</p>`;
  el.querySelectorAll("[data-c]").forEach((b) => (b.onclick = () => { navigator.clipboard.writeText(b.dataset.c); aviso("Link copiado!"); }));
}
async function admAlunos(el, q = "") {
  const lista = await api("/api/admin/alunos" + (q ? "?q=" + encodeURIComponent(q) : ""));
  const cursos = (cat || (cat = await api("/api/admin/catalogo"))).cursos;
  el.innerHTML = `<form id="busca" class="linha"><input name="q" placeholder="Buscar por e-mail" value="${esc(q)}"><button class="btn peq" style="flex:0">Buscar</button></form>
    <form id="lib" class="card mt"><h3>Liberar ou tirar acesso</h3><input name="email" type="email" placeholder="e-mail do aluno" required class="mt">
      <div class="mt">${cursos.map((c) => `<label class="tag" style="padding:6px 10px"><input type="checkbox" name="c" value="${c.id}" style="width:auto"> ${esc(c.titulo)}</label>`).join("")}</div>
      <div class="linha mt"><button class="btn peq verde" data-ac="liberar">Liberar</button><button class="btn peq sec" data-ac="revogar">Tirar acesso</button></div></form>
    <form id="troca" class="card mt"><h3>Trocar e-mail de um aluno</h3><p class="sub peq mb">Use quando você já conferiu o comprovante no WhatsApp. Todas as compras do e-mail antigo passam para o novo (o antigo perde o acesso) e o novo recebe o link.</p>
      <div class="linha"><input name="de" type="email" placeholder="e-mail errado" required><input name="para" type="email" placeholder="e-mail certo" required></div><button class="btn peq mt">Trocar e-mail</button></form>
    <form id="reenv" class="card mt"><h3>Reenviar e-mail de acesso</h3><div class="linha"><input name="email" type="email" placeholder="e-mail do aluno" required><button class="btn peq" style="flex:0">Reenviar</button></div></form>
    <div class="card mt"><h3>Importar alunos da Hotmart</h3><p class="sub peq mb">Na Hotmart: Vendas → exportar (CSV). Escolha o curso e envie o arquivo.</p><select id="imc">${cursos.map((c) => `<option value="${c.id}">${esc(c.titulo)}</option>`).join("")}</select><input type="file" id="imf" accept=".csv,text/csv" class="mt"></div>
    <table class="mt"><tr><th>Aluno</th><th>Acessos</th></tr>${lista.map((a) => `<tr><td>${esc(a.email)}<br><span class="sub peq">${esc(a.nome)} ${a.senhaDefinida ? "" : "· sem senha ainda"}</span></td><td>${Object.entries(a.acessos).map(([k, v]) => `<span class="tag ${v.valido ? "ok" : "no"}">${k}${v.ate ? " até " + new Date(v.ate).toLocaleDateString("pt-BR") : ""}</span>`).join("")}</td></tr>`).join("")}</table>`;
  $("#busca").onsubmit = (e) => { e.preventDefault(); admAlunos(el, new FormData(e.target).get("q")); };
  $("#troca").onsubmit = async (e) => { e.preventDefault(); const f = new FormData(e.target); if (!confirm(`Passar as compras de ${f.get("de")} para ${f.get("para")}?`)) return;
    try { const r = await api("/api/admin/trocar-email", { method: "POST", body: { de: f.get("de"), para: f.get("para") } }); aviso(`${r.compras} compra(s) transferida(s) e link enviado.`); admAlunos(el, f.get("para")); } catch (er) { aviso(er.message); } };
  $("#reenv").onsubmit = async (e) => { e.preventDefault(); const em = new FormData(e.target).get("email");
    try { const r = await api("/api/admin/reenviar-acesso", { method: "POST", body: { email: em } }); aviso(r.ok ? "E-mail enviado para " + em : "Não foi possível enviar."); } catch (er) { aviso(er.message); } };
  $("#lib").onsubmit = (e) => e.preventDefault();
  $("#lib").querySelectorAll("[data-ac]").forEach((b) => (b.onclick = async () => {
    const f = new FormData($("#lib")); const cs = f.getAll("c"); if (!f.get("email") || !cs.length) return aviso("Informe o e-mail e marque os cursos.");
    try { await api("/api/admin/acesso", { method: "POST", body: { email: f.get("email"), cursos: cs, acao: b.dataset.ac } }); aviso("Feito!"); admAlunos(el, f.get("email")); } catch (er) { aviso(er.message); }
  }));
  $("#imf").onchange = async (e) => {
    const txt = await e.target.files[0].text();
    const linhas = txt.split(/\r?\n/).filter(Boolean); const sep = (linhas[0].match(/;/g) || []).length > (linhas[0].match(/,/g) || []).length ? ";" : ",";
    const cab = linhas[0].split(sep).map((x) => x.replace(/"/g, "").trim().toLowerCase());
    const iE = cab.findIndex((x) => x.includes("email") || x.includes("e-mail")), iN = cab.findIndex((x) => x === "nome" || x.includes("comprador") || x.includes("name"));
    if (iE < 0) return aviso("Não achei a coluna de e-mail no arquivo.");
    const vistos = new Set(); const reg = [];
    for (const l of linhas.slice(1)) { const p = l.split(sep).map((x) => x.replace(/"/g, "").trim()); const em = (p[iE] || "").toLowerCase(); if (/\S+@\S+/.test(em) && !vistos.has(em)) { vistos.add(em); reg.push({ email: em, nome: iN >= 0 ? p[iN] : "", cursos: [$("#imc").value] }); } }
    if (!confirm(`Liberar ${reg.length} alunos no curso ${$("#imc").value}?`)) return;
    try { const r = await api("/api/admin/importar", { method: "POST", body: { linhas: reg } }); aviso(`${r.ok} alunos liberados${r.erros.length ? `, ${r.erros.length} com erro` : ""}.`, 6000); admAlunos(el); } catch (er) { aviso(er.message); }
  };
}
async function admCorrecoes(el) {
  const l = await api("/api/admin/correcoes");
  const dt = (m) => (m ? new Date(m).toLocaleString("pt-BR") : "—");
  const pend = l.filter((c) => c.status === "pendente"), resto = l.filter((c) => c.status !== "pendente");
  el.innerHTML = `<div class="card"><h3>Como funciona</h3><p class="sub peq mt">O aluno corrige sozinho quando prova que é o pagador (página da compra aberta ou curso + dia + 4 números do cartão) <b>e</b> a conta do e-mail errado nunca foi usada. O acesso é <b>transferido</b>: o e-mail antigo perde. Se a conta antiga já entrou no app, se a compra já foi corrigida antes ou tem mais de 30 dias, o pedido cai aqui para você decidir. Na dúvida, peça o comprovante no WhatsApp.</p></div>
    <h3 class="mt2">Aguardando você (${pend.length})</h3>
    ${pend.map((c) => `<div class="card mt"><p><b>${esc(c.de)}</b> → <b>${esc(c.para)}</b></p><p class="sub peq mt">${esc(c.oferta)} · ${c.valor ? brl(c.valor) : ""} · compra em ${dt(c.compraEm)} · pedido em ${dt(c.criadoEm)}</p>
      <p class="peq mt">⚠️ ${c.motivos.map(esc).join("; ")}</p><p class="sub peq">Conta antiga: último login ${c.antiga?.ultimoLogin ? esc(c.antiga.ultimoLogin) : "nunca"}${c.whatsapp ? " · WhatsApp informado: " + esc(c.whatsapp) : ""}</p>
      <div class="linha mt"><button class="btn peq verde" data-ok="${c.id}">Aprovar e transferir</button><button class="btn peq sec" data-no="${c.id}">Recusar</button></div></div>`).join("") || `<p class="sub">Nenhum pedido pendente.</p>`}
    <h3 class="mt2">Histórico</h3><table class="mt"><tr><th>Quando</th><th>De → para</th><th>Situação</th></tr>${resto.map((c) => `<tr><td class="peq">${dt(c.criadoEm)}</td><td class="peq">${esc(c.de)} → ${esc(c.para)}</td><td class="peq">${esc(c.status)}</td></tr>`).join("")}</table>`;
  el.querySelectorAll("[data-ok],[data-no]").forEach((b) => (b.onclick = async () => {
    const ok = !!b.dataset.ok; if (ok && !confirm("Transferir o acesso para o novo e-mail? O e-mail antigo perde o acesso dessa compra.")) return;
    try { await api("/api/admin/correcoes/" + (b.dataset.ok || b.dataset.no), { method: "POST", body: { acao: ok ? "aprovar" : "recusar" } }); aviso(ok ? "Transferido e link enviado!" : "Recusado."); admCorrecoes(el); } catch (er) { aviso(er.message); }
  }));
}
async function admEmail(el) {
  const c = await api("/api/admin/email");
  el.innerHTML = `<div class="card"><h3>E-mail de boas-vindas ${c.configurado ? "<span class='tag ok'>ativo</span>" : "<span class='tag no'>falta configurar</span>"}</h3>
    <p class="sub peq mt">${c.configurado ? `Os alunos recebem o e-mail personalizado enviado por <b>${esc(c.usuario)}</b>.` : "Enquanto não configurar, o aluno recebe o e-mail padrão do Google (funciona, mas com texto genérico de “redefinir senha”)."}</p></div>
    <form id="fe" class="card mt"><h3>Configurar com o seu Gmail</h3>
      <ol class="sub peq mt" style="padding-left:18px;line-height:1.7"><li>Abra <a href="https://myaccount.google.com/signinoptions/twosv" target="_blank" rel="noopener">Verificação em duas etapas</a> e deixe ativada.</li>
      <li>Abra <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">Senhas de app</a>, digite o nome <b>Shin Gi Tai</b> e toque em Criar.</li>
      <li>Copie a senha de 16 letras que aparecer e cole aqui embaixo.</li></ol>
      <label class="campo mt"><span>Gmail que vai enviar</span><input name="usuario" type="email" value="${esc(c.usuario || dados.email)}" required></label>
      <label class="campo"><span>Senha de app (16 letras)</span><input name="senha" autocomplete="off" placeholder="xxxx xxxx xxxx xxxx" required></label>
      <label class="campo"><span>Nome que o aluno vê</span><input name="nome" value="${esc(c.nome)}"></label>
      <button class="btn">Salvar e testar</button></form>
    ${c.configurado ? `<button class="btn sec mt" id="teste">Me mandar um e-mail de boas-vindas de teste</button>` : ""}`;
  $("#fe").onsubmit = async (e) => { e.preventDefault(); const f = new FormData(e.target); const b = e.target.querySelector(".btn"); b.disabled = true;
    try { await api("/api/admin/email", { method: "POST", body: { usuario: f.get("usuario"), senha: f.get("senha"), nome: f.get("nome") } }); aviso("Gmail conectado!"); admEmail(el); } catch (er) { aviso(er.message, 7000); b.disabled = false; } };
  if ($("#teste")) $("#teste").onclick = async () => { try { const r = await api("/api/admin/email-teste", { method: "POST" }); aviso(r.ok ? "Enviado para " + dados.email + " (olhe o spam também)" : "Falhou o envio."); } catch (er) { aviso(er.message); } };
}
async function admVendas(el) {
  const v = await api("/api/admin/vendas");
  const total = v.filter((x) => x.status === "pago").reduce((s, x) => s + (x.valor || 0), 0);
  el.innerHTML = `<div class="card"><p class="sub">Vendas no app (últimas 100)</p><h2>${brl(total)}</h2></div><table class="mt"><tr><th>Quando</th><th>Aluno</th><th>Oferta</th><th>Valor</th></tr>${v.map((x) => `<tr><td class="peq">${x.quando ? new Date(x.quando).toLocaleString("pt-BR") : ""}</td><td class="peq">${esc(x.email)}</td><td class="peq">${esc(x.oferta)}${x.status !== "pago" ? ` <span class="tag no">${esc(x.status)}</span>` : ""}</td><td>${brl(x.valor || 0)}</td></tr>`).join("")}</table>`;
}

// ---------- rotas ----------
async function rota() {
  const h = location.hash.replace(/^#\/?/, ""); const [r, a, b, c] = h.split("/");
  if ($(".folha")) { $(".folha").remove(); $(".veu")?.remove(); }
  const publico = () => { $("#nav").hidden = true; document.body.classList.remove("com-nav"); };
  const qs = new URLSearchParams(location.search);
  if (qs.get("mode") && qs.get("oobCode")) {
    if (qs.get("mode") === "resetPassword") { publico(); return telaCriarSenha(qs.get("oobCode")); }
    location.href = "https://project-ca1348c0-fd1f-46bf-b8c.firebaseapp.com/__/auth/action" + location.search; return;
  }
  if (r === "bem-vindo") { publico(); return telaBemVindo(); }
  if (r === "corrigir") { publico(); return telaCorrigir(); }
  if (!usuario) { publico(); return r === "redefinir" ? telaRedefinir() : telaEntrar(); }
  $("#topo").hidden = false; if (!dados) carregando(); window.scrollTo(0, 0);
  if (pararCrono) { pararCrono(); pararCrono = null; }
  try {
    if (r === "dia") return await telaDia(a, b, c);
    if (r === "circuitos") return await telaCircuitos(a);
    if (r === "circuito") return await telaCircuito(a, b);
    if (r === "aulas") return await telaAulas();
    if (r === "perfil") return await telaPerfil();
    if (r === "curso") return await telaCurso(a);
    if (r === "aula") return await telaAula(a, b);
    if (r === "admin") { publico(); return await telaAdmin(a); }
    if (r === "admin-curso") { publico(); return await telaAdminCurso(a); }
    return await telaInicio();
  } catch (e) { tela.innerHTML = `<div class="card"><p class="erro">${esc(e.message)}</p><button class="btn mt" onclick="location.reload()">Tentar de novo</button></div>`; }
}
window.addEventListener("hashchange", rota);
let primeira = true;
onAuthStateChanged(auth, (u) => {
  usuario = u; dados = null;
  if (u && /entrar|bem-vindo|redefinir|corrigir/.test(location.hash) && !/oobCode/.test(location.search)) { history.replaceState(null, "", location.pathname + "#/inicio"); }
  if (u && /oobCode/.test(location.search) && /inicio/.test(location.hash)) history.replaceState(null, "", location.pathname + "#/inicio");
  if (primeira || true) rota(); primeira = false;
});
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
