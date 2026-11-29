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

def aviso(msg):
    print(msg); print("::notice::" + msg.replace("\n", " "))

alterados = 0
url, params = "products", {"limit": 100}
while True:
    j = S("GET", url, params=params).json()
    for p in j.get("data", []):
        oferta = (p.get("metadata") or {}).get("oferta")
        for campo in ("description", "name"):
            atual = p.get(campo) or ""
            novo = FIXOS[oferta] if (campo == "description" and oferta in FIXOS and re.search("calist", atual, re.I)) else limpar(atual)
            if novo != atual:
                r = S("POST", f"products/{p['id']}", data={campo: novo})
                alterados += 1
                aviso(f"{p['id']} ({oferta}) {campo}: '{atual}' -> '{novo}' | {'OK' if r.ok else 'ERRO ' + r.text[:200]}")
        aviso(f"produto {p['id']} oferta={oferta} ativo={p.get('active')} nome='{p.get('name')}' descricao='{S('GET', 'products/' + p['id']).json().get('description')}'")
    if not j.get("has_more"): break
    params = {"limit": 100, "starting_after": j["data"][-1]["id"]}
aviso(f"FIM: {alterados} campo(s) alterado(s)")
