"""Acesso de 1 ano (03/12/2026, pedido do Magno): compras NOVAS do Força de Lutador e do Físico de Lutador: Iniciantes
valem 365 dias a partir da compra. Quem já comprou continua vitalício (o prazo só entra em pagamentos novos).
20 Hipercalóricos (inclusive como order bump do Força) continua vitalício.
Também grava o valor em 12x (preço / 12) em parcelasTexto e avisa o prazo na descrição do produto na Stripe.
Pode rodar de novo sem estragar."""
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
        if v is None: fields[k] = {"nullValue": None}
        elif isinstance(v, int): fields[k] = {"integerValue": str(v)}
        else: fields[k] = {"stringValue": v}
    q = "&".join(f"updateMask.fieldPaths={k}" for k in campos)
    r = requests.patch(f"{FS}/{doc}?{q}", headers=H, json={"fields": fields}, timeout=60)
    if not r.ok: raise SystemExit(f"ERRO Firestore {doc}: {r.text[:400]}")
def brl(c): return f"R$ {c/100:.2f}".replace(".", ",")

AVISO_1ANO = "Acesso por 1 ano a partir da data da compra."
for oid in ["iniciantes", "forca", "nutricao"]:
    f = fs_get(f"app_ofertas/{oid}")
    centavos = int(f["precoCentavos"]["integerValue"])
    parcela = -(-centavos // 12)  # arredonda para cima
    campos = {"parcelasTexto": f"ou 12x de {brl(parcela)} no cartão"}
    if oid in ("iniciantes", "forca"):
        campos.update({"tipo": "anual", "dias": 365})
    else:
        campos.update({"tipo": "vitalicio", "dias": None})
    fs_patch(f"app_ofertas/{oid}", campos)
    prod = f["stripeProduto"]["stringValue"]
    desc = S("GET", f"products/{prod}").get("description") or ""
    if oid in ("iniciantes", "forca") and "1 ano" not in desc:
        S("POST", f"products/{prod}", data={"description": (desc.rstrip() + " " + AVISO_1ANO).strip()})
    aviso(f"{oid}: {brl(centavos)} · {campos['parcelasTexto']} · tipo={campos['tipo']} dias={campos['dias']} · stripe='{S('GET', 'products/' + prod).get('description')}'")

r = requests.get("https://app-cursos-348938527666.us-central1.run.app/api/ofertas", timeout=60)
aviso("api/ofertas: " + r.text[:900])
