"""Tira a palavra "calistenia" das descrições dos produtos na Stripe (aparece no checkout).
Decisão do Magno: nunca usar "calistenia"; usar "treino com o peso do corpo" / "exercícios livres"."""
import os, re, requests, google.auth
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"]); cred.refresh(Request())
d = requests.get(f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/config_privada/app",
                 headers={"Authorization": "Bearer " + cred.token}).json()
SK = d["fields"]["stripeSecret"]["stringValue"]
S = lambda m, u, **kw: requests.request(m, "https://api.stripe.com/v1/" + u, auth=(SK, ""), timeout=60, **kw)

# Textos fixos dos 3 produtos (sem "calistenia")
FIXOS = {
    "iniciantes": "Treino completo com o peso do corpo para conquistar a 1ª barra fixa, paralelas e flexões perfeitas do zero.",
}

def limpar(t):
    t = re.sub(r"\bde calistenia\b", "com o peso do corpo", t, flags=re.I)
    t = re.sub(r"\bcalist[eê]nicos?\b", "com o peso do corpo", t, flags=re.I)
    t = re.sub(r"\bcalistenia\b", "exercícios livres", t, flags=re.I)
    return t

# Nível no início da descrição (aparece no checkout) — pedido do Magno em 03/12/2026,
# para ninguém comprar o produto errado. Idempotente: troca o prefixo antigo, se houver.
NIVEL = {
    "iniciantes": "NÍVEL 1 — para quem faz de 0 a 5 barras.",
    "forca": "NÍVEL 2 — para quem já faz 6 ou mais barras e 10 flexões.",
    "nutricao": "RECEITAS — 20 receitas caseiras para ganhar peso.",
}
# Os produtos não têm metadata "oferta": identificar pelo id
POR_ID = {"prod_Vab0GvxVXjZVpV": "iniciantes", "prod_Vab0LPeV3FRdYF": "forca", "prod_Vab06XNuLyW1HW": "nutricao"}
PREFIXO = re.compile(r"^(N[IÍ]VEL \d|RECEITAS) — [^.]*\.\s*")

def com_nivel(oferta, t):
    if oferta not in NIVEL: return t
    return (NIVEL[oferta] + " " + PREFIXO.sub("", t or "")).strip()

def aviso(msg):
    print(msg); print("::notice::" + msg.replace("\n", " "))

alterados = 0
url, params = "products", {"limit": 100}
while True:
    j = S("GET", url, params=params).json()
    for p in j.get("data", []):
        oferta = (p.get("metadata") or {}).get("oferta") or POR_ID.get(p["id"])
        for campo in ("description", "name"):
            atual = p.get(campo) or ""
            novo = FIXOS[oferta] if (campo == "description" and oferta in FIXOS and re.search("calist", atual, re.I)) else limpar(atual)
            if campo == "description": novo = com_nivel(oferta, novo)
            if novo != atual:
                r = S("POST", f"products/{p['id']}", data={campo: novo})
                alterados += 1
                aviso(f"{p['id']} ({oferta}) {campo}: '{atual}' -> '{novo}' | {'OK' if r.ok else 'ERRO ' + r.text[:200]}")
        aviso(f"produto {p['id']} oferta={oferta} ativo={p.get('active')} nome='{p.get('name')}' descricao='{S('GET', 'products/' + p['id']).json().get('description')}'")
    if not j.get("has_more"): break
    params = {"limit": 100, "starting_after": j["data"][-1]["id"]}
aviso(f"FIM: {alterados} campo(s) alterado(s)")
