"""Troca a chamada do Gemini (AI Studio, pré-pago) pelo Vertex AI (cobrado no Google Cloud → usa os créditos).
Mantém a chave antiga só como reserva: se o Vertex falhar numa chamada, aquela chamada usa o AI Studio.
Uso: python vertex.py <pasta_do_codigo>  (altera index.js no lugar)"""
import re, sys
P = "project-ca1348c0-fd1f-46bf-b8c"
arq = sys.argv[1] + "/index.js"
s = open(arq, encoding="utf-8").read()
if "__vertexFetch" in s:
    print("já migrado"); sys.exit(0)

padrao = re.compile(r"fetch\(\s*`https://generativelanguage\.googleapis\.com/v1beta/models/\$\{([^}]+)\}:generateContent\?key=\$\{([^}]+)\}`")
n = len(padrao.findall(s))
if n == 0: sys.exit("ERRO: chamada do Gemini não encontrada")
s = padrao.sub(lambda m: f"__vertexFetch({m.group(1)}, {m.group(2)}", s)
# o robô de comentários desistia sem chave do AI Studio; com o Vertex a chave não é mais obrigatória
s = s.replace("if (!c.GEMINI_API_KEY) return null;", "")

s += f"""

// ===== Gemini pelo Vertex AI (créditos do Google Cloud). Reserva: AI Studio com a chave antiga. =====
let __vt = null;
async function __vertexToken() {{
  if (__vt && __vt.exp > Date.now()) return __vt.t;
  const r = await fetch('http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token', {{ headers: {{ 'Metadata-Flavor': 'Google' }} }});
  const j = await r.json();
  __vt = {{ t: j.access_token, exp: Date.now() + (j.expires_in - 120) * 1000 }};
  return __vt.t;
}}
async function __vertexFetch(modelo, chaveReserva, opts = {{}}) {{
  modelo = String(modelo).trim();
  try {{
    const corpo = JSON.parse(opts.body || '{{}}');
    for (const c of corpo.contents || []) if (!c.role) c.role = 'user';
    const r = await fetch(`https://aiplatform.googleapis.com/v1/projects/{P}/locations/global/publishers/google/models/${{modelo}}:generateContent`, {{
      ...opts, body: JSON.stringify(corpo),
      headers: {{ ...(opts.headers || {{}}), 'Content-Type': 'application/json', Authorization: 'Bearer ' + (await __vertexToken()) }},
    }});
    if (r.ok) return r;
    console.warn('vertex falhou', modelo, r.status, (await r.text()).slice(0, 300));
  }} catch (e) {{ console.warn('vertex erro', modelo, e.message); }}
  if (!chaveReserva) return new Response('{{}}', {{ status: 503 }});
  return fetch(`https://generativelanguage.googleapis.com/v1beta/models/${{modelo}}:generateContent?key=${{chaveReserva}}`, opts);
}}
"""
open(arq, "w", encoding="utf-8").write(s)
print(f"migrado: {n} chamada(s) em {arq}")
