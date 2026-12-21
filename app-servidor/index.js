// Servidor do App Shin Gi Tai — cursos, checkout Stripe, liberação de acesso e vídeos protegidos.
// Chaves ficam no Firestore (config_privada/app), nunca no código nem no GitHub.
import express from "express";
import Stripe from "stripe";
import { initializeApp } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { getFirestore, FieldValue, Timestamp } from "firebase-admin/firestore";
import { Storage } from "@google-cloud/storage";
import nodemailer from "nodemailer";
import { createHash } from "node:crypto";

initializeApp();
const auth = getAuth();
const db = getFirestore();
const storage = new Storage();

const APP_URL = process.env.APP_URL || "https://magnoribeiro-fisic.github.io/shingitai/app/";
const SITE_URL = process.env.SITE_URL || "https://magnoribeiro-fisic.github.io/shingitai/";
const BUCKET = process.env.BUCKET || "shingitai-cursos";
const ORIGENS = [new URL(APP_URL).origin, "http://localhost:8080", "http://127.0.0.1:8080"];
const DIA = 86400000;


// ---------- Meta: API de Conversões (pixel do tráfego pago) ----------
const h256 = (v) => v ? createHash("sha256").update(String(v).trim().toLowerCase()).digest("hex") : undefined;
function ipDe(req) { return String(req.headers["x-forwarded-for"] || req.ip || "").split(",")[0].trim(); }
async function metaEvento(nome, { id, valor, moeda = "BRL", email, nome: nomeCli, ip, ua, fbp, fbc, conteudo, url } = {}) {
  try {
    const c = await cfg();
    if (!c.metaPixelId || !c.metaCapiToken) return;
    const [fn, ...resto] = String(nomeCli || "").trim().split(/\s+/);
    const user_data = { country: [h256("br")] };
    if (email) user_data.em = [h256(email)];
    if (fn) user_data.fn = [h256(fn)];
    if (resto.length) user_data.ln = [h256(resto[resto.length - 1])];
    if (ip) user_data.client_ip_address = ip;
    if (ua) user_data.client_user_agent = ua;
    if (fbp) user_data.fbp = fbp;
    if (fbc) user_data.fbc = fbc;
    const ev = { event_name: nome, event_time: Math.floor(Date.now() / 1000), action_source: "website",
      event_source_url: url || SITE_URL, user_data };
    if (id) ev.event_id = id;
    if (valor != null) ev.custom_data = { value: valor, currency: String(moeda).toUpperCase(), content_name: conteudo, content_type: "product" };
    const r = await fetch(`https://graph.facebook.com/v24.0/${c.metaPixelId}/events?access_token=${encodeURIComponent(c.metaCapiToken)}`,
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ data: [ev] }) });
    if (!r.ok) console.warn("meta capi", nome, r.status, (await r.text()).slice(0, 300));
  } catch (e) { console.warn("meta capi falhou", e.message); }
}

// ---------- configuração privada (cache de 5 min) ----------
let _cfg = null, _cfgEm = 0;
async function cfg() {
  if (_cfg && Date.now() - _cfgEm < 300000) return _cfg;
  const d = await db.doc("config_privada/app").get();
  _cfg = d.data() || {}; _cfgEm = Date.now();
  return _cfg;
}
let _stripe = null, _stripeKey = null;
async function stripe() {
  const c = await cfg();
  if (!c.stripeSecret) throw new Error("Stripe não configurada");
  if (!_stripe || _stripeKey !== c.stripeSecret) { _stripe = new Stripe(c.stripeSecret); _stripeKey = c.stripeSecret; }
  return _stripe;
}

// ---------- provedores de vídeo (hoje Google Cloud; Bunny pronto para entrar) ----------
async function urlArquivo(arquivo) {
  const prov = arquivo.provedor || "gcs";
  if (prov === "gcs") {
    const [url] = await storage.bucket(arquivo.bucket || BUCKET).file(arquivo.caminho).getSignedUrl({
      version: "v4", action: "read", expires: Date.now() + 3 * 3600000,
    });
    return url;
  }
  if (prov === "bunny") {
    // Bunny Stream: URL do player com token (assinatura SHA256 de chave+videoId+expira)
    const c = await cfg();
    const exp = Math.floor(Date.now() / 1000) + 3 * 3600;
    const { createHash } = await import("node:crypto");
    const tok = createHash("sha256").update(c.bunnyTokenKey + arquivo.videoId + exp).digest("hex");
    return `https://iframe.mediadelivery.net/embed/${c.bunnyLibraryId}/${arquivo.videoId}?token=${tok}&expires=${exp}`;
  }
  throw new Error("provedor desconhecido");
}

// ---------- acesso ----------
const normEmail = (e) => String(e || "").trim().toLowerCase();
function acessoValido(a) {
  if (!a || a.status !== "ativo") return false;
  if (!a.ate) return true;
  const ate = a.ate.toMillis ? a.ate.toMillis() : new Date(a.ate).getTime();
  return ate > Date.now();
}
async function usuarioPorEmail(email, nome) {
  email = normEmail(email);
  try { return await auth.getUserByEmail(email); }
  catch (e) {
    if (e.code !== "auth/user-not-found") throw e;
    return await auth.createUser({ email, displayName: nome || undefined });
  }
}
// Libera os cursos de uma oferta para um e-mail. ref = id do pagamento (idempotente).
// semPrazo = cursos que ficam vitalícios mesmo numa oferta anual (ex.: bump do Hipercalórico).
// atePorCurso = { curso: millis | null } sobrepõe o prazo (usado na transferência de e-mail).
// Nunca piora um acesso que o aluno já tem válido (vitalício antigo continua vitalício; prazo maior continua).
async function liberar({ email, nome, telefone, cursos, dias, ate, origem, ofertaId, ref, semPrazo = [], atePorCurso = null }) {
  const user = await usuarioPorEmail(email, nome);
  const alunoRef = db.doc(`app_alunos/${user.uid}`);
  const fimPadrao = ate ? Timestamp.fromMillis(ate) : (dias ? Timestamp.fromMillis(Date.now() + dias * DIA) : null);
  const upd = { email: normEmail(email), atualizadoEm: FieldValue.serverTimestamp() };
  if (nome) upd.nome = nome;
  if (telefone) upd.telefone = telefone;
  const snap = await alunoRef.get();
  const atuais = (snap.exists && snap.data().acessos) || {};
  const ms = (t) => (t ? (t.toMillis ? t.toMillis() : new Date(t).getTime()) : null);
  for (const c of cursos) {
    let fim = fimPadrao;
    if (semPrazo.includes(c)) fim = null;
    if (atePorCurso && c in atePorCurso) fim = atePorCurso[c] ? Timestamp.fromMillis(atePorCurso[c]) : null;
    const ja = atuais[c];
    if (fim && origem !== "manual" && acessoValido(ja) && (!ja.ate || ms(ja.ate) >= fim.toMillis())) continue; // já tem acesso igual ou melhor
    upd[`acessos.${c}`] = { status: "ativo", origem, ofertaId: ofertaId || null, ref: ref || null, desde: Timestamp.now(), ate: fim };
  }
  if (!snap.exists) await alunoRef.set({ email: normEmail(email), criadoEm: FieldValue.serverTimestamp(), senhaDefinida: false, acessos: {} });
  await alunoRef.update(upd);
  return user;
}
async function revogarPorRef(ref, motivo) {
  const p = await db.doc(`app_pagamentos/${ref}`).get();
  if (!p.exists) return false;
  const { uid, cursos } = p.data();
  const upd = {};
  for (const c of cursos || []) upd[`acessos.${c}.status`] = "revogado", upd[`acessos.${c}.motivo`] = motivo;
  await db.doc(`app_alunos/${uid}`).update(upd);
  await p.ref.update({ status: motivo, atualizadoEm: FieldValue.serverTimestamp() });
  return true;
}
// ---------- e-mail de acesso (modelo do Firebase personalizado: boas-vindas + criar senha) ----------
const CHAVE_WEB = process.env.FIREBASE_WEB_KEY || "AIzaSyBiXhfxYwNeTIHuiklmptUSPSGt3HLfRTA"; // chave web pública (a mesma do app)
// E-mail próprio (Gmail do Magno com "senha de app", configurado no Painel). Sem ele, usa o e-mail padrão do Firebase.
let _smtp = null, _smtpChave = "";
async function smtp() {
  const c = await cfg(); const m = c.email || {};
  if (!m.usuario || !m.senha) return null;
  const chave = m.usuario + m.senha;
  if (!_smtp || _smtpChave !== chave) { _smtp = nodemailer.createTransport({ host: "smtp.gmail.com", port: 465, secure: true, auth: { user: m.usuario, pass: m.senha } }); _smtpChave = chave; }
  return { t: _smtp, de: `"${m.nome || "Shin Gi Tai"}" <${m.usuario}>` };
}
function htmlEmail({ titulo, texto, botao, link, rodape }) {
  return `<div style="font-family:Arial,Helvetica,sans-serif;max-width:520px;margin:0 auto;padding:24px 18px;color:#111318">
<p style="font-size:26px;font-weight:bold;letter-spacing:1px;margin:0 0 22px"><span style="color:#e10600">S</span>HIN GI TAI</p>
<p style="font-size:19px;font-weight:bold;margin:0 0 12px">${titulo}</p>${texto.map((t) => `<p style="font-size:15px;line-height:1.55;margin:0 0 12px">${t}</p>`).join("")}
<p style="margin:20px 0 24px"><a href="${link}" style="background:#e10600;color:#ffffff;text-decoration:none;font-weight:bold;font-size:16px;padding:15px 24px;border-radius:12px;display:inline-block">${botao}</a></p>
${rodape.map((t) => `<p style="font-size:13px;line-height:1.5;color:#6b7280;margin:0 0 8px">${t}</p>`).join("")}
<p style="font-size:13px;color:#6b7280;margin:20px 0 0">Bons treinos!<br>Magno Ribeiro · Shin Gi Tai</p></div>`;
}
async function enviarLinkAcesso(email, tipo = "boasvindas") {
  email = normEmail(email);
  const m = await smtp().catch(() => null);
  if (m) {
    try {
      const bruto = await auth.generatePasswordResetLink(email, { url: APP_URL });
      const codigo = new URL(bruto).searchParams.get("oobCode");
      const link = `${APP_URL}?mode=resetPassword&oobCode=${encodeURIComponent(codigo)}`;
      const bv = tipo === "boasvindas";
      await m.t.sendMail({
        from: m.de, to: email,
        subject: bv ? "Bem-vindo(a)! Seu acesso ao Shin Gi Tai está liberado 💪" : "Seu link para entrar no app Shin Gi Tai",
        html: htmlEmail({
          titulo: bv ? "Seja muito bem-vindo(a)! 💪" : "Criar ou trocar sua senha",
          texto: bv ? [`Seu pagamento foi aprovado e o seu acesso à <b>Área do Aluno Shin Gi Tai</b> já está liberado para o e-mail <b>${email}</b>.`, "Toque no botão abaixo para criar sua senha. Logo depois você já vê o treino de hoje, dia por dia, com a demonstração de cada exercício e as videoaulas."]
            : [`Recebemos um pedido de acesso para <b>${email}</b>.`, "Toque no botão abaixo para criar sua senha (ou uma nova) e entrar no app."],
          botao: bv ? "Criar minha senha e entrar" : "Criar senha e entrar", link,
          rodape: ["Por segurança, o botão vale por 1 hora. Se expirar, abra o app e toque em <b>\"Esqueci minha senha\"</b>: " + `<a href="${APP_URL}" style="color:#e10600">${APP_URL}</a>`, "Dica: depois de entrar, coloque o app na tela inicial do celular para abrir com um toque.", bv ? "" : "Não pediu? É só ignorar este e-mail."].filter(Boolean),
        }),
        text: (bv ? "Seu acesso ao Shin Gi Tai está liberado. " : "") + "Crie sua senha neste link (vale por 1 hora): " + link,
      });
      return true;
    } catch (e) { console.error("e-mail próprio falhou, usando o do Firebase:", e.message); }
  }
  try {
    const r = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key=${CHAVE_WEB}`, {
      method: "POST", headers: { "Content-Type": "application/json", Referer: APP_URL, "X-Firebase-Locale": "pt-BR" },
      body: JSON.stringify({ requestType: "PASSWORD_RESET", email, continueUrl: APP_URL }),
    });
    if (!r.ok) console.error("e-mail de acesso falhou", r.status, (await r.text()).slice(0, 300));
    return r.ok;
  } catch (e) { console.error("e-mail de acesso falhou", e.message); return false; }
}
const mascara = (e) => { const [u, d] = String(e).split("@"); return (u.length <= 2 ? u[0] + "*" : u.slice(0, 2) + "*".repeat(Math.min(6, u.length - 2))) + "@" + d; };
// A conta do e-mail antigo já foi usada? (entrou, criou senha ou assistiu aula) — então o e-mail existe e é de alguém
async function contaUsada(uid) {
  const a = (await db.doc(`app_alunos/${uid}`).get()).data() || {};
  let u = null; try { u = await auth.getUser(uid); } catch {}
  return !!(a.senhaDefinida || (a.concluidas || []).length || u?.metadata?.lastSignInTime);
}
// Passa o acesso de uma compra para outro e-mail (o e-mail antigo PERDE o acesso dessa compra — nunca duplica)
async function transferirPagamento(ref, novoEmail, motivo, quem) {
  novoEmail = normEmail(novoEmail);
  const pRef = db.doc(`app_pagamentos/${ref}`); const p = (await pRef.get()).data();
  if (!p || p.status !== "pago") throw new Error("Compra não está ativa.");
  if (p.email === novoEmail) throw new Error("Esse já é o e-mail da compra.");
  const antigoRef = db.doc(`app_alunos/${p.uid}`); const antigo = (await antigoRef.get()).data() || {};
  const atePorCurso = {}; const tirar = {};
  for (const c of p.cursos) {
    const a = antigo.acessos?.[c];
    if (a && (a.ref === ref || !a.ref)) { atePorCurso[c] = a.ate ? a.ate.toMillis() : null; tirar[`acessos.${c}.status`] = "transferido"; tirar[`acessos.${c}.transferidoPara`] = novoEmail; }
  }
  if (Object.keys(tirar).length) await antigoRef.update(tirar);
  const user = await liberar({ email: novoEmail, nome: antigo.nome, telefone: antigo.telefone, cursos: p.cursos, atePorCurso, origem: "stripe", ofertaId: p.oferta, ref });
  await pRef.update({ uid: user.uid, email: novoEmail, emailOriginal: p.emailOriginal || p.email, correcoes: FieldValue.increment(1),
    historicoEmails: FieldValue.arrayUnion({ de: p.email, para: novoEmail, quando: Timestamp.now(), motivo, quem }) });
  const novo = (await db.doc(`app_alunos/${user.uid}`).get()).data() || {};
  if (!novo.senhaDefinida) await enviarLinkAcesso(novoEmail);
  return { de: p.email, para: novoEmail };
}
async function ofertaPorId(id) {
  const d = await db.doc(`app_ofertas/${id}`).get();
  return d.exists ? { id: d.id, ...d.data() } : null;
}

// ---------- app ----------
const app = express();
app.disable("x-powered-by");
app.use((req, res, next) => {
  const o = req.headers.origin;
  if (o && ORIGENS.includes(o)) {
    res.set("Access-Control-Allow-Origin", o);
    res.set("Vary", "Origin");
    res.set("Access-Control-Allow-Headers", "Authorization, Content-Type");
    res.set("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS");
  }
  if (req.method === "OPTIONS") return res.sendStatus(204);
  next();
});

// Webhook da Stripe (corpo bruto para validar a assinatura)
app.post("/stripe/webhook", express.raw({ type: "application/json" }), async (req, res) => {
  let ev;
  try {
    const c = await cfg();
    ev = (await stripe()).webhooks.constructEvent(req.body, req.headers["stripe-signature"], c.stripeWebhookSecret);
  } catch (e) { console.error("assinatura inválida", e.message); return res.status(400).send("assinatura inválida"); }
  try { await tratarEvento(ev); res.json({ ok: true }); }
  catch (e) { console.error("erro no evento", ev.type, e); res.status(500).send("erro"); }
});

async function tratarEvento(ev) {
  const o = ev.data.object;
  const s = await stripe();
  if (ev.type === "checkout.session.completed" || ev.type === "checkout.session.async_payment_succeeded") {
    if (o.payment_status !== "paid" && o.payment_status !== "no_payment_required") return; // Pix/boleto: espera confirmar
    const oferta = await ofertaPorId(o.metadata?.oferta);
    if (!oferta) throw new Error("oferta não encontrada: " + o.metadata?.oferta);
    const email = o.customer_details?.email || o.customer_email;
    const ref = o.payment_intent || o.subscription || o.id;
    const ja = await db.doc(`app_pagamentos/${ref}`).get();
    if (ja.exists && ja.data().status === "pago") return;
    let ate = null;
    if (o.mode === "subscription" && o.subscription) {
      const sub = await s.subscriptions.retrieve(o.subscription);
      const fim = sub.items?.data?.[0]?.current_period_end || sub.current_period_end;
      ate = (fim + 3 * 86400) * 1000; // 3 dias de tolerância para a renovação
    }
    let cursos = [...oferta.cursos], bump = false; const semPrazo = [];
    if (oferta.bumpPrice && o.mode === "payment") {
      const itens = await s.checkout.sessions.listLineItems(o.id, { limit: 20 });
      if (itens.data.some((i) => i.price?.id === oferta.bumpPrice)) {
        bump = true;
        for (const c of oferta.bumpCursos || []) if (!cursos.includes(c)) { cursos.push(c); semPrazo.push(c); } // bump (Hipercalórico) é vitalício
      }
    }
    const user = await liberar({
      email, nome: o.customer_details?.name, telefone: o.customer_details?.phone,
      cursos, dias: oferta.tipo === "anual" ? (oferta.dias || 365) : null, ate, semPrazo,
      origem: "stripe", ofertaId: oferta.id, ref,
    });
    await db.doc(`app_pagamentos/${ref}`).set({
      status: "pago", uid: user.uid, email: normEmail(email), oferta: oferta.id, cursos, bump,
      tipoAcesso: oferta.tipo || "vitalicio", diasAcesso: oferta.tipo === "anual" ? (oferta.dias || 365) : null,
      valor: o.amount_total, moeda: o.currency, sessao: o.id, modo: o.mode, criadoEm: FieldValue.serverTimestamp(),
    }, { merge: true });
    await metaEvento("Purchase", { id: o.id, valor: (o.amount_total || 0) / 100, moeda: o.currency || "brl", email,
      nome: o.customer_details?.name, ip: o.metadata?.ip, ua: o.metadata?.ua, fbp: o.metadata?.fbp, fbc: o.metadata?.fbc, conteudo: oferta.id, url: oferta.paginaVenda || SITE_URL });
    const aluno = (await db.doc(`app_alunos/${user.uid}`).get()).data() || {};
    if (!aluno.senhaDefinida) await enviarLinkAcesso(email); // boas-vindas com o link para criar a senha
    return;
  }
  if (ev.type === "charge.refunded") return revogarPorRef(o.payment_intent, "reembolsado");
  if (ev.type === "charge.dispute.created") return revogarPorRef(o.payment_intent, "contestado");
  if (ev.type === "invoice.paid" && o.subscription && o.billing_reason !== "subscription_create") {
    const p = await db.doc(`app_pagamentos/${o.subscription}`).get();
    if (!p.exists) return;
    const fim = o.lines?.data?.[0]?.period?.end;
    const upd = {};
    for (const c of p.data().cursos) { upd[`acessos.${c}.ate`] = Timestamp.fromMillis((fim + 3 * 86400) * 1000); upd[`acessos.${c}.status`] = "ativo"; }
    await db.doc(`app_alunos/${p.data().uid}`).update(upd);
    return;
  }
  if (ev.type === "customer.subscription.deleted") return revogarPorRef(o.id, "assinatura_cancelada");
}

app.use(express.json({ limit: "2mb" }));

app.get("/", (req, res) => res.redirect(APP_URL));
app.get("/saude", (req, res) => res.json({ ok: true }));

// Link de compra curto: /comprar/iniciantes → checkout da Stripe
app.get("/comprar/:oferta", async (req, res) => {
  try {
    const oferta = await ofertaPorId(req.params.oferta);
    if (!oferta || !oferta.ativo || !oferta.stripePrice) return res.redirect(SITE_URL);
    const s = await stripe();
    const recorrente = oferta.tipo === "mensal";
    const base = {
      mode: recorrente ? "subscription" : "payment",
      line_items: [{ price: oferta.stripePrice, quantity: 1 }],
      locale: "pt-BR",
      success_url: `${APP_URL}?s={CHECKOUT_SESSION_ID}#/bem-vindo`,
      cancel_url: oferta.paginaVenda || SITE_URL,
      metadata: { oferta: oferta.id, ip: ipDe(req).slice(0, 60), ua: String(req.headers["user-agent"] || "").slice(0, 450), fbp: String(req.query.fbp || "").slice(0, 120), fbc: String(req.query.fbc || "").slice(0, 300), utm: String(req.query.utm_content || "").slice(0, 100) },
      allow_promotion_codes: true,
      custom_text: { submit: { message: (oferta.parcelasTexto && !recorrente
          ? `💳 ${String(oferta.parcelasTexto).replace(/^ou\s+/i, "Em até ").replace(/\s+no cartão$/i, "")} no cartão (as parcelas aparecem depois de digitar o cartão). `
          : "") + (oferta.tipo === "anual"
        ? `Acesso liberado na hora no app Shin Gi Tai, válido por 1 ano a partir da compra. Garantia de 7 dias.`
        : "Acesso vitalício, liberado na hora no app Shin Gi Tai. Garantia de 7 dias.") } },
    };
    if (!recorrente) {
      base.customer_creation = "always";
      base.payment_intent_data = { metadata: { oferta: oferta.id } };
    } else {
      base.subscription_data = { metadata: { oferta: oferta.id } };
    }
    if (req.query.email) base.customer_email = normEmail(req.query.email);
    // Order bump (ex.: Hipercalóricos no Força): item opcional que o cliente marca no próprio checkout
    const bump = !recorrente && oferta.bumpPrice ? { optional_items: [{ price: oferta.bumpPrice, quantity: 1 }] } : {};
    const parcelas = recorrente ? {} : { payment_method_options: { card: { installments: { enabled: true } } } };
    const tentativas = [{ ...base, ...bump, ...parcelas }, { ...base, ...bump }, { ...base, ...parcelas }, base];
    let sessao, erro;
    for (const t of tentativas) {
      try { sessao = await s.checkout.sessions.create(t); break; }
      catch (e) { erro = e; console.warn("checkout: tentando sem um recurso:", e.message); }
    }
    if (!sessao) throw erro;
    metaEvento("InitiateCheckout", { id: "ic_" + sessao.id, valor: (oferta.precoCentavos || 0) / 100, ip: ipDe(req), ua: req.headers["user-agent"], fbp: req.query.fbp, fbc: req.query.fbc, conteudo: oferta.id, url: oferta.paginaVenda || SITE_URL });
    res.redirect(303, sessao.url);
  } catch (e) { console.error(e); res.status(500).send("Não foi possível abrir o pagamento agora. Tente de novo em instantes."); }
});

// Ofertas públicas (para mostrar cursos bloqueados com botão de compra)
app.get("/api/ofertas", async (req, res) => {
  const q = await db.collection("app_ofertas").where("ativo", "==", true).get();
  res.json(q.docs.map((d) => { const o = d.data(); return { id: d.id, nome: o.nome, cursos: o.cursos, tipo: o.tipo, dias: o.tipo === "anual" ? (o.dias || 365) : null, preco: o.precoCentavos, parcelas: o.parcelasTexto || null }; }));
});

// Primeiro acesso logo após a compra: confere a sessão paga e deixa criar a senha
async function sessaoPaga(id) {
  if (!/^cs_(live|test)_[A-Za-z0-9]+$/.test(id || "")) return null;
  const s = await (await stripe()).checkout.sessions.retrieve(id);
  if (s.status !== "complete") return null;
  if (s.payment_status !== "paid" && s.payment_status !== "no_payment_required") return { pendente: true, email: s.customer_details?.email };
  return { email: normEmail(s.customer_details?.email || s.customer_email), sessao: s };
}
async function compraDaSessao(r) {
  const ref = r.sessao.payment_intent || r.sessao.subscription;
  for (let i = 0; i < 8; i++) { // o webhook pode chegar alguns segundos depois
    const p = await db.doc(`app_pagamentos/${ref}`).get();
    if (p.exists) return { ref, ...p.data() };
    await new Promise((ok) => setTimeout(ok, 1500));
  }
  return null;
}
app.get("/api/primeiro-acesso", async (req, res) => {
  try {
    const r = await sessaoPaga(req.query.s);
    if (!r) return res.status(404).json({ erro: "Compra não encontrada." });
    if (r.pendente) return res.json({ pendente: true });
    const p = await compraDaSessao(r);
    if (!p) return res.json({ processando: true, email: r.email });
    const aluno = (await db.doc(`app_alunos/${p.uid}`).get()).data();
    if (!aluno) return res.json({ processando: true, email: p.email });
    res.json({ email: p.email, precisaSenha: !aluno.senhaDefinida, podeCorrigir: !(p.correcoes > 0) });
  } catch (e) { console.error(e); res.status(500).json({ erro: "Erro ao conferir a compra." }); }
});
app.post("/api/primeiro-acesso", async (req, res) => {
  try {
    const { s, senha } = req.body || {};
    if (typeof senha !== "string" || senha.length < 8 || senha.length > 100) return res.status(400).json({ erro: "A senha precisa ter pelo menos 8 caracteres." });
    const r = await sessaoPaga(s);
    if (!r || r.pendente) return res.status(404).json({ erro: "Compra não encontrada ou ainda não aprovada." });
    const p = await compraDaSessao(r);
    if (!p) return res.status(409).json({ erro: "Seu acesso ainda está sendo liberado. Tente de novo em alguns segundos." });
    const ref = db.doc(`app_alunos/${p.uid}`);
    const aluno = (await ref.get()).data();
    if (!aluno) return res.status(409).json({ erro: "Seu acesso ainda está sendo liberado. Tente de novo em alguns segundos." });
    if (aluno.senhaDefinida) return res.status(409).json({ erro: "Você já criou sua senha. Entre com ela ou use 'Esqueci minha senha'." });
    await auth.updateUser(p.uid, { password: senha });
    await ref.update({ senhaDefinida: true });
    res.json({ ok: true, email: p.email });
  } catch (e) { console.error(e); res.status(500).json({ erro: "Não foi possível criar a senha." }); }
});

const tentativas = new Map();
function limite(ip, max = 6) {
  const agora = Date.now(); const t = (tentativas.get(ip) || []).filter((x) => agora - x < 3600000);
  t.push(agora); tentativas.set(ip, t); return t.length > max;
}
const emailOk = (e) => /^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(e) && e.length < 120;
app.post("/api/enviar-link", async (req, res) => {
  const ip = (req.headers["x-forwarded-for"] || req.ip || "").split(",")[0].trim();
  const email = normEmail(req.body?.email);
  if (!emailOk(email)) return res.status(400).json({ erro: "E-mail inválido." });
  if (limite("link:" + ip, 8) || limite("link:" + email, 3)) return res.status(429).json({ erro: "Muitos pedidos. Espere alguns minutos e olhe também o spam." });
  try { await auth.getUserByEmail(email); await enviarLinkAcesso(email, "senha"); } catch {}
  res.json({ ok: true });
});

// ---------- correção de e-mail digitado errado na compra ----------
// Regras de segurança: o acesso é TRANSFERIDO (o e-mail antigo perde), cada compra só pode ser corrigida 1 vez sozinha,
// e só se a conta do e-mail antigo nunca foi usada. Fora disso, vai para análise do administrador.
async function acharCompraPorCartao(oferta, data, final) {
  const dia = new Date(data + "T00:00:00-03:00").getTime();
  if (!dia || !/^\d{4}$/.test(final)) return [];
  const q = await db.collection("app_pagamentos").where("criadoEm", ">=", Timestamp.fromMillis(dia - DIA)).where("criadoEm", "<", Timestamp.fromMillis(dia + 2 * DIA)).limit(300).get();
  const s = await stripe(); const achados = [];
  for (const d of q.docs) {
    const p = d.data();
    if (p.status !== "pago" || p.oferta !== oferta || !d.id.startsWith("pi_")) continue;
    try {
      const pi = await s.paymentIntents.retrieve(d.id, { expand: ["latest_charge"] });
      const card = pi.latest_charge?.payment_method_details?.card;
      if (card && (card.last4 === final || card.wallet?.dynamic_last4 === final)) achados.push({ ref: d.id, ...p });
    } catch (e) { console.warn("pi", d.id, e.message); }
  }
  return achados;
}
app.post("/api/corrigir-email", async (req, res) => {
  try {
    const ip = (req.headers["x-forwarded-for"] || req.ip || "").split(",")[0].trim();
    const { s: sessao, oferta, data, final, novoEmail: ne, whatsapp } = req.body || {};
    const novoEmail = normEmail(ne);
    if (!emailOk(novoEmail)) return res.status(400).json({ erro: "Digite um e-mail válido." });
    if (limite(ip, sessao ? 10 : 6)) return res.status(429).json({ erro: "Muitas tentativas. Espere 1 hora ou fale com a gente no WhatsApp." });
    let compra = null, prova = "";
    if (sessao) { // ainda na página da compra: o link da sessão só existe no navegador de quem pagou
      const r = await sessaoPaga(sessao);
      if (!r || r.pendente) return res.status(404).json({ erro: "Compra não encontrada ou ainda não aprovada." });
      compra = await compraDaSessao(r); prova = "sessao";
    } else {
      const achados = await acharCompraPorCartao(String(oferta || ""), String(data || ""), String(final || ""));
      if (limite("falhas-global", 60)) return res.status(429).json({ erro: "Muitas tentativas agora. Fale com a gente no WhatsApp." });
      if (achados.length !== 1) return res.status(404).json({ erro: "Não encontramos uma compra com esses dados. Confira o curso, a data e os 4 últimos números do cartão." });
      compra = achados[0]; prova = "cartao";
    }
    if (!compra) return res.status(409).json({ erro: "Seu pagamento ainda está sendo processado. Tente de novo em 1 minuto." });
    if (compra.email === novoEmail) return res.json({ ok: true, mesmo: true, emailCompra: mascara(compra.email) });
    const motivos = [];
    if (compra.correcoes > 0) motivos.push("compra já teve o e-mail corrigido antes");
    if (await contaUsada(compra.uid)) motivos.push("a conta do e-mail da compra já foi acessada");
    const criado = compra.criadoEm?.toMillis?.() || 0;
    if (Date.now() - criado > 30 * DIA) motivos.push("compra com mais de 30 dias");
    if (motivos.length) {
      await db.collection("app_correcoes").add({ status: "pendente", ref: compra.ref, de: compra.email, para: novoEmail, oferta: compra.oferta, valor: compra.valor || null,
        compraEm: compra.criadoEm || null, motivos, prova, whatsapp: String(whatsapp || "").slice(0, 30), ip, criadoEm: FieldValue.serverTimestamp() });
      return res.json({ analise: true, emailCompra: mascara(compra.email) });
    }
    await transferirPagamento(compra.ref, novoEmail, "aluno corrigiu (" + prova + ")", "aluno");
    await db.collection("app_correcoes").add({ status: "automatica", ref: compra.ref, de: compra.email, para: novoEmail, oferta: compra.oferta, prova, ip, criadoEm: FieldValue.serverTimestamp() });
    res.json({ ok: true, emailCompra: mascara(compra.email), novoEmail });
  } catch (e) { console.error(e); res.status(500).json({ erro: "Não foi possível corrigir agora. Fale com a gente no WhatsApp." }); }
});

// ---------- rotas do aluno (precisam de login) ----------
async function exigeLogin(req, res, next) {
  try {
    const t = (req.headers.authorization || "").replace(/^Bearer /, "");
    req.user = await auth.verifyIdToken(t, true);
    const c = await cfg();
    req.admin = (c.admins || []).map(normEmail).includes(normEmail(req.user.email));
    next();
  } catch { res.status(401).json({ erro: "Faça login novamente." }); }
}
function exigeAdmin(req, res, next) { req.admin ? next() : res.status(403).json({ erro: "Somente o administrador." }); }

app.get("/api/eu", exigeLogin, async (req, res) => {
  const ref = db.doc(`app_alunos/${req.user.uid}`);
  let aluno = (await ref.get()).data();
  if (!aluno) { aluno = { email: normEmail(req.user.email), acessos: {}, senhaDefinida: true }; await ref.set({ ...aluno, criadoEm: FieldValue.serverTimestamp() }); }
  else if (!aluno.senhaDefinida && req.user.firebase?.sign_in_provider === "password") await ref.update({ senhaDefinida: true });
  const cursos = (await db.collection("app_cursos").where("ativo", "==", true).get()).docs
    .map((d) => ({ id: d.id, ...d.data() })).sort((a, b) => (a.ordem || 0) - (b.ordem || 0));
  const lista = cursos.map((c) => {
    const ok = req.admin || acessoValido(aluno.acessos?.[c.id]);
    const base = { id: c.id, titulo: c.titulo, descricao: c.descricao || "", capa: c.capa || null, cor: c.cor || null, liberado: ok, ofertaVenda: c.ofertaVenda || null, emBreve: !!c.emBreve };
    const a = aluno.acessos?.[c.id];
    if (a?.ate) base.acessoAte = a.ate.toMillis();
    if (!ok) return { ...base, totalAulas: (c.modulos || []).reduce((n, m) => n + (m.aulas || []).length, 0) };
    return { ...base, programa: c.programa || null, modulos: (c.modulos || []).map((m) => ({ id: m.id, titulo: m.titulo, aulas: (m.aulas || []).map((x) => ({ id: x.id, titulo: x.titulo, tipo: x.tipo, duracao: x.duracao || null, descricao: x.descricao || "" })) })) };
  });
  res.json({ email: aluno.email, nome: aluno.nome || req.user.name || "", admin: req.admin, concluidas: aluno.concluidas || [], cursos: lista });
});

app.get("/api/arquivo/:curso/:aula", exigeLogin, async (req, res) => {
  try {
    const c = (await db.doc(`app_cursos/${req.params.curso}`).get()).data();
    if (!c) return res.status(404).json({ erro: "Curso não encontrado." });
    if (!req.admin) {
      const aluno = (await db.doc(`app_alunos/${req.user.uid}`).get()).data();
      if (!acessoValido(aluno?.acessos?.[req.params.curso])) return res.status(403).json({ erro: "Você não tem acesso a este curso." });
    }
    const aula = (c.modulos || []).flatMap((m) => m.aulas || []).find((a) => a.id === req.params.aula);
    if (!aula?.arquivo) return res.status(404).json({ erro: "Aula sem arquivo." });
    res.set("Cache-Control", "no-store");
    res.json({ url: await urlArquivo(aula.arquivo), tipo: aula.tipo, provedor: aula.arquivo.provedor || "gcs" });
  } catch (e) { console.error(e); res.status(500).json({ erro: "Erro ao abrir a aula." }); }
});

app.post("/api/progresso", exigeLogin, async (req, res) => {
  const { aula, feito } = req.body || {};
  if (typeof aula !== "string" || aula.length > 120) return res.status(400).end();
  await db.doc(`app_alunos/${req.user.uid}`).set({ concluidas: feito ? FieldValue.arrayUnion(aula) : FieldValue.arrayRemove(aula) }, { merge: true });
  res.json({ ok: true });
});

// ---------- painel do administrador ----------
const adm = express.Router();
adm.use(exigeLogin, exigeAdmin);

adm.get("/catalogo", async (req, res) => {
  const [c, o] = await Promise.all([db.collection("app_cursos").get(), db.collection("app_ofertas").get()]);
  res.json({ cursos: c.docs.map((d) => ({ id: d.id, ...d.data() })), ofertas: o.docs.map((d) => ({ id: d.id, ...d.data() })) });
});
const slugOk = (s) => /^[a-z0-9][a-z0-9-]{1,40}$/.test(s);
adm.put("/curso/:id", async (req, res) => {
  if (!slugOk(req.params.id)) return res.status(400).json({ erro: "Identificador inválido (use letras minúsculas, números e hífen)." });
  const b = req.body || {};
  const curso = {
    titulo: String(b.titulo || "").slice(0, 120), descricao: String(b.descricao || "").slice(0, 2000),
    capa: b.capa || null, cor: b.cor || null, ordem: Number(b.ordem) || 0, ativo: b.ativo !== false, emBreve: !!b.emBreve,
    ofertaVenda: b.ofertaVenda || null,
    modulos: (b.modulos || []).map((m) => ({
      id: String(m.id), titulo: String(m.titulo || "").slice(0, 120),
      aulas: (m.aulas || []).map((a) => ({ id: String(a.id), titulo: String(a.titulo || "").slice(0, 160), tipo: a.tipo === "pdf" ? "pdf" : "video", descricao: String(a.descricao || "").slice(0, 2000), duracao: a.duracao || null, arquivo: a.arquivo || null })),
    })),
    atualizadoEm: FieldValue.serverTimestamp(),
  };
  if (!curso.titulo) return res.status(400).json({ erro: "Dê um título ao curso." });
  await db.doc(`app_cursos/${req.params.id}`).set(curso, { merge: false });
  res.json({ ok: true });
});
adm.delete("/curso/:id", async (req, res) => { // não apaga: só esconde
  await db.doc(`app_cursos/${req.params.id}`).update({ ativo: false });
  res.json({ ok: true });
});
adm.post("/upload", async (req, res) => {
  const { curso, nome, tipo } = req.body || {};
  if (!slugOk(curso || "")) return res.status(400).json({ erro: "curso inválido" });
  const ext = tipo === "application/pdf" ? "pdf" : (String(nome).split(".").pop() || "mp4").toLowerCase().replace(/[^a-z0-9]/g, "");
  const caminho = `cursos/${curso}/${Date.now()}-${String(nome).replace(/\.[^.]+$/, "").normalize("NFD").replace(/[^\w-]+/g, "-").slice(0, 60)}.${ext}`;
  const [url] = await storage.bucket(BUCKET).file(caminho).getSignedUrl({ version: "v4", action: "write", expires: Date.now() + 2 * 3600000, contentType: tipo });
  res.json({ url, arquivo: { provedor: "gcs", bucket: BUCKET, caminho } });
});
adm.put("/oferta/:id", async (req, res) => {
  if (!slugOk(req.params.id)) return res.status(400).json({ erro: "Identificador inválido." });
  const b = req.body || {};
  const ref = db.doc(`app_ofertas/${req.params.id}`);
  const atual = (await ref.get()).data() || {};
  const of = {
    nome: String(b.nome || atual.nome || "").slice(0, 120), cursos: b.cursos || atual.cursos || [],
    tipo: ["vitalicio", "anual", "mensal"].includes(b.tipo) ? b.tipo : (atual.tipo || "vitalicio"),
    dias: (["vitalicio", "anual", "mensal"].includes(b.tipo) ? b.tipo : atual.tipo) === "anual" ? (Number(b.dias) || atual.dias || 365) : null,
    precoCentavos: Number(b.precoCentavos ?? atual.precoCentavos), ativo: b.ativo ?? atual.ativo ?? false,
    paginaVenda: b.paginaVenda ?? atual.paginaVenda ?? null, parcelasTexto: b.parcelasTexto ?? atual.parcelasTexto ?? null,
    stripeProduto: atual.stripeProduto || b.stripeProduto || null, stripePrice: atual.stripePrice || b.stripePrice || null,
    bumpPrice: atual.bumpPrice || null, bumpCursos: atual.bumpCursos || [],
  };
  if (!of.nome || !of.cursos.length || !(of.precoCentavos > 0)) return res.status(400).json({ erro: "Oferta precisa de nome, cursos e preço." });
  const s = await stripe();
  if (!of.stripeProduto) of.stripeProduto = (await s.products.create({ name: of.nome, metadata: { oferta: req.params.id } })).id;
  let precisaPreco = !of.stripePrice;
  if (!precisaPreco) {
    const p = await s.prices.retrieve(of.stripePrice);
    const recorrente = !!p.recurring;
    if (p.unit_amount !== of.precoCentavos || recorrente !== (of.tipo === "mensal")) precisaPreco = true;
  }
  if (precisaPreco) {
    of.stripePrice = (await s.prices.create({
      product: of.stripeProduto, currency: "brl", unit_amount: of.precoCentavos,
      ...(of.tipo === "mensal" ? { recurring: { interval: "month" } } : {}), metadata: { oferta: req.params.id },
    })).id;
  }
  await ref.set({ ...of, atualizadoEm: FieldValue.serverTimestamp() });
  res.json({ ok: true, oferta: of, link: `${req.protocol}://${req.get("host")}/comprar/${req.params.id}` });
});
adm.get("/alunos", async (req, res) => {
  const q = normEmail(req.query.q);
  let docs;
  if (q) docs = (await db.collection("app_alunos").where("email", ">=", q).where("email", "<=", q + "").limit(50).get()).docs;
  else docs = (await db.collection("app_alunos").orderBy("criadoEm", "desc").limit(100).get()).docs;
  res.json(docs.map((d) => { const a = d.data(); return { uid: d.id, email: a.email, nome: a.nome || "", senhaDefinida: !!a.senhaDefinida, acessos: Object.fromEntries(Object.entries(a.acessos || {}).map(([k, v]) => [k, { status: v.status, origem: v.origem, ate: v.ate?.toMillis?.() || null, valido: acessoValido(v) }])) }; }));
});
adm.post("/acesso", async (req, res) => {
  const { email, cursos, dias, acao } = req.body || {};
  if (!/^\S+@\S+\.\S+$/.test(normEmail(email)) || !Array.isArray(cursos) || !cursos.length) return res.status(400).json({ erro: "Informe e-mail e cursos." });
  if (acao === "revogar") {
    const u = await auth.getUserByEmail(normEmail(email));
    const upd = {}; for (const c of cursos) upd[`acessos.${c}.status`] = "revogado";
    await db.doc(`app_alunos/${u.uid}`).update(upd);
    return res.json({ ok: true });
  }
  await liberar({ email, cursos, dias: Number(dias) || null, origem: "manual" });
  res.json({ ok: true });
});
adm.post("/importar", async (req, res) => { // alunos antigos (Hotmart): [{email, nome, cursos:[...]}]
  const linhas = (req.body?.linhas || []).slice(0, 2000);
  let ok = 0; const erros = [];
  for (const l of linhas) {
    try { await liberar({ email: l.email, nome: l.nome, cursos: l.cursos, origem: "hotmart" }); ok++; }
    catch (e) { erros.push({ email: l.email, erro: e.message }); }
  }
  res.json({ ok, erros });
});
adm.get("/vendas", async (req, res) => {
  const q = await db.collection("app_pagamentos").orderBy("criadoEm", "desc").limit(100).get();
  res.json(q.docs.map((d) => { const p = d.data(); return { id: d.id, email: p.email, oferta: p.oferta, valor: p.valor, status: p.status, quando: p.criadoEm?.toMillis?.() || null }; }));
});
adm.get("/correcoes", async (req, res) => {
  const q = await db.collection("app_correcoes").orderBy("criadoEm", "desc").limit(100).get();
  const lista = [];
  for (const d of q.docs) {
    const c = d.data(); let antiga = null;
    if (c.status === "pendente") { try { const u = await auth.getUserByEmail(c.de); antiga = { ultimoLogin: u.metadata.lastSignInTime || null, criada: u.metadata.creationTime }; } catch {} }
    lista.push({ id: d.id, ...c, criadoEm: c.criadoEm?.toMillis?.() || null, compraEm: c.compraEm?.toMillis?.() || null, antiga });
  }
  res.json(lista);
});
adm.post("/correcoes/:id", async (req, res) => {
  try {
    const ref = db.doc(`app_correcoes/${req.params.id}`); const c = (await ref.get()).data();
    if (!c || c.status !== "pendente") return res.status(400).json({ erro: "Pedido já resolvido." });
    if (req.body?.acao === "aprovar") await transferirPagamento(c.ref, c.para, "aprovado pelo administrador", req.user.email);
    await ref.update({ status: req.body?.acao === "aprovar" ? "aprovada" : "recusada", resolvidoPor: req.user.email, resolvidoEm: FieldValue.serverTimestamp() });
    res.json({ ok: true });
  } catch (e) { res.status(400).json({ erro: e.message }); }
});
adm.post("/trocar-email", async (req, res) => { // pelo painel: aluno pede pelo WhatsApp e o Magno confere
  try {
    const de = normEmail(req.body?.de), para = normEmail(req.body?.para);
    if (!emailOk(para)) return res.status(400).json({ erro: "E-mail novo inválido." });
    const q = await db.collection("app_pagamentos").where("email", "==", de).get();
    const ativos = q.docs.filter((d) => d.data().status === "pago");
    if (!ativos.length) return res.status(404).json({ erro: "Nenhuma compra ativa nesse e-mail." });
    for (const d of ativos) await transferirPagamento(d.id, para, "trocado pelo administrador", req.user.email);
    res.json({ ok: true, compras: ativos.length });
  } catch (e) { res.status(400).json({ erro: e.message }); }
});
adm.post("/reenviar-acesso", async (req, res) => {
  const e = normEmail(req.body?.email); if (!emailOk(e)) return res.status(400).json({ erro: "E-mail inválido." });
  res.json({ ok: await enviarLinkAcesso(e) });
});
adm.get("/email", async (req, res) => { const m = (await cfg()).email || {}; res.json({ configurado: !!(m.usuario && m.senha), usuario: m.usuario || "", nome: m.nome || "Shin Gi Tai" }); });
adm.post("/email", async (req, res) => {
  const usuario = normEmail(req.body?.usuario), senha = String(req.body?.senha || "").replace(/\s+/g, ""), nome = String(req.body?.nome || "Shin Gi Tai").slice(0, 60);
  if (!emailOk(usuario) || senha.length < 16) return res.status(400).json({ erro: "Informe o Gmail e a senha de app de 16 letras." });
  try {
    const t = nodemailer.createTransport({ host: "smtp.gmail.com", port: 465, secure: true, auth: { user: usuario, pass: senha } });
    await t.verify();
  } catch (e) { return res.status(400).json({ erro: "O Gmail recusou o login. Confira o e-mail e a senha de app. (" + e.message.slice(0, 80) + ")" }); }
  await db.doc("config_privada/app").set({ email: { usuario, senha, nome } }, { merge: true }); _cfg = null;
  res.json({ ok: true });
});
adm.post("/email-teste", async (req, res) => { _cfg = null; res.json({ ok: await enviarLinkAcesso(req.user.email, "boasvindas") }); });
app.use("/api/admin", adm);

const porta = process.env.PORT || 8080;
app.listen(porta, () => console.log("app-cursos ouvindo na porta", porta));
