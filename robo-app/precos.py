"""Preços pós-Black Friday (01/12/2026, pedido do Magno) + order bump do Hipercalórico no checkout do Força.
Força R$ 67 · Iniciantes R$ 47 · Nutrição (20 Hipercalóricos) R$ 17 · bump no Força R$ 9,90.
Pode rodar de novo sem estragar: só cria preço novo na Stripe quando o valor muda."""
import os, requests, google.auth
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"]); cred.refresh(Request())
FS = f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents"
H = {"Authorization": "Bearer " + cred.token}
SK = requests.get(f"{FS}/config_privada/app", headers=H, timeout=60).json()["fields"]["stripeSecret"]["stringValue"]
def S(m, u, **kw):
    r = requests.request(m, "https://api.stripe.com/v1/" + u, auth=(SK, ""), timeout=60, **kw)
    if not r.ok: raise SystemExit(f"ERRO Stripe {u}: {r.text[:400]}")
    return r.json()
def aviso(msg): print("::notice::" + msg)
def fs_get(doc): return requests.get(f"{FS}/{doc}", headers=H, timeout=60).json().get("fields", {})
def fs_patch(doc, campos):
    fields = {}
    for k, v in campos.items():
        if isinstance(v, int): fields[k] = {"integerValue": str(v)}
        elif isinstance(v, list): fields[k] = {"arrayValue": {"values": [{"stringValue": x} for x in v]}}
        else: fields[k] = {"stringValue": v}
    q = "&".join(f"updateMask.fieldPaths={k}" for k in campos)
    r = requests.patch(f"{FS}/{doc}?{q}", headers=H, json={"fields": fields}, timeout=60)
    if not r.ok: raise SystemExit(f"ERRO Firestore {doc}: {r.text[:400]}")

NOVOS = {"forca": 6700, "iniciantes": 4700, "nutricao": 1700}
for oid, centavos in NOVOS.items():
    f = fs_get(f"app_ofertas/{oid}")
    prod = f["stripeProduto"]["stringValue"]; price = f.get("stripePrice", {}).get("stringValue")
    atual = S("GET", f"prices/{price}") if price else None
    if not atual or atual["unit_amount"] != centavos:
        novo = S("POST", "prices", data={"product": prod, "currency": "brl", "unit_amount": centavos, "metadata[oferta]": oid})
        S("POST", f"products/{prod}", data={"default_price": novo["id"]})
        if price: S("POST", f"prices/{price}", data={"active": "false"})
        price = novo["id"]
    fs_patch(f"app_ofertas/{oid}", {"precoCentavos": centavos, "stripePrice": price})
    aviso(f"{oid}: R$ {centavos/100:.2f} price={price}")

# Order bump: produto próprio (nome/descrição aparecem no checkout do Força)
NOME = "Leve junto: 20 Hipercalóricos Naturais"
DESC = ("Só aqui, por R$ 9,90 (preço normal R$ 17): as 20 receitas de hipercalórico natural que eu uso no meu ganho de massa, "
        "com comida de verdade e sem industrializados. Liberado no mesmo app.")
IMG = "https://magnoribeiro-fisic.github.io/shingitai/nutricao/img/capa-nutricao.jpg"
achados = S("GET", "products/search", params={"query": "metadata['bump']:'nutricao-forca'"})["data"]
if achados:
    bp = achados[0]["id"]; S("POST", f"products/{bp}", data={"name": NOME, "description": DESC, "images[0]": IMG, "active": "true"})
else:
    bp = S("POST", "products", data={"name": NOME, "description": DESC, "images[0]": IMG, "metadata[bump]": "nutricao-forca"})["id"]
precos = S("GET", "prices", params={"product": bp, "active": "true"})["data"]
bprice = next((x["id"] for x in precos if x["unit_amount"] == 990 and x["currency"] == "brl"), None)
if not bprice:
    bprice = S("POST", "prices", data={"product": bp, "currency": "brl", "unit_amount": 990, "metadata[bump]": "nutricao-forca"})["id"]
fs_patch("app_ofertas/forca", {"bumpPrice": bprice, "bumpCursos": ["nutricao"]})
aviso(f"bump forca: produto={bp} price={bprice} (R$ 9,90 -> libera nutricao)")

# Conferência: abre os 3 links de compra, lê a sessão na Stripe e expira (não fica checkout pendurado)
import re, time
time.sleep(5)
for oid in NOVOS:
    r = requests.get(f"https://app-cursos-348938527666.us-central1.run.app/comprar/{oid}", allow_redirects=False, timeout=60)
    m = re.search(r"(cs_(?:live|test)_[A-Za-z0-9]+)", r.headers.get("location", ""))
    if not m: aviso(f"conferencia {oid}: sem sessao ({r.status_code})"); continue
    s = S("GET", f"checkout/sessions/{m.group(1)}")
    aviso(f"conferencia {oid}: total={s['amount_total']} opcionais={[(i['price'], i['quantity']) for i in (s.get('optional_items') or [])]} "
          f"parcelas={((s.get('payment_method_options') or {}).get('card') or {}).get('installments')} metodos={s.get('payment_method_types')}")
    S("POST", f"checkout/sessions/{m.group(1)}/expire")

# Diagnóstico do order bump: cria a sessão direto na Stripe e mostra o erro, se houver
f = fs_get("app_ofertas/forca")
base = {"mode": "payment", "line_items[0][price]": f["stripePrice"]["stringValue"], "line_items[0][quantity]": 1,
        "optional_items[0][price]": f["bumpPrice"]["stringValue"], "optional_items[0][quantity]": 1,
        "success_url": "https://magnoribeiro-fisic.github.io/shingitai/app/", "locale": "pt-BR"}
for nome, extra in [("so-bump", {}), ("bump+parcelas", {"payment_method_options[card][installments][enabled]": "true"})]:
    r = requests.post("https://api.stripe.com/v1/checkout/sessions", auth=(SK, ""), data={**base, **extra}, timeout=60)
    j = r.json()
    aviso(f"diag {nome}: {r.status_code} {j.get('error', {}).get('message') if not r.ok else ('opcionais=' + str(j.get('optional_items')))}")
    if r.ok: requests.post(f"https://api.stripe.com/v1/checkout/sessions/{j['id']}/expire", auth=(SK, ""), timeout=60)
