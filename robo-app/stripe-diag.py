"""Diagnóstico da Stripe (sem mostrar segredos): Pix, parcelamento e formas de pagamento."""
import os, json, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"]); cred.refresh(Request())
d = requests.get(f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/config_privada/app", headers={"Authorization": "Bearer " + cred.token}).json()
SK = d["fields"]["stripeSecret"]["stringValue"]
print("modo:", "LIVE" if SK.startswith("sk_live") or SK.startswith("rk_live") else "TESTE")
S = lambda m, u, **kw: requests.request(m, "https://api.stripe.com/v1/" + u, auth=(SK, ""), timeout=60, **kw)
a = S("GET", "account").json()
print("pais:", a.get("country"), "| moeda:", a.get("default_currency"))
caps = a.get("capabilities", {}); print("capacidades:", json.dumps({k: v for k, v in caps.items()}, ensure_ascii=False))
for c in S("GET", "payment_method_configurations", params={"limit": 10}).json().get("data", []):
    print("config", c.get("name"), "default" if c.get("is_default") else "", "| ativo:", c.get("active"))
    for k in ["card", "pix", "boleto", "link", "apple_pay", "google_pay"]:
        v = c.get(k)
        if v: print("   ", k, "disponivel:", v.get("available"), "| preferencia:", v.get("display_preference", {}).get("value"), "| efetiva:", v.get("display_preference", {}).get("preference"))
if os.environ.get("DESLIGAR_LINK") == "1":
    for c in S("GET", "payment_method_configurations", params={"limit": 10}).json().get("data", []):
        if c.get("is_default"):
            r = S("POST", f"payment_method_configurations/{c['id']}", data={"link[display_preference][preference]": "off"})
            print("desligar Link:", r.status_code, r.json().get("link", {}).get("display_preference") if r.ok else r.json().get("error", {}).get("message"))
pr = None
for o in ["nutricao"]:
    r = requests.get(f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/app_ofertas/{o}", headers={"Authorization": "Bearer " + cred.token}).json()
    pr = r["fields"]["stripePrice"]["stringValue"]
base = {"mode": "payment", "line_items[0][price]": pr, "line_items[0][quantity]": 1, "success_url": "https://example.com/ok", "locale": "pt-BR"}
def teste(nome, extra):
    r = S("POST", "checkout/sessions", data={**base, **extra}); j = r.json()
    if r.ok:
        print("TESTE", nome, "OK | metodos:", j.get("payment_method_types"), "| parcelas:", json.dumps(j.get("payment_method_options", {}))[:200]); S("POST", f"checkout/sessions/{j['id']}/expire")
    else: print("TESTE", nome, "ERRO:", j.get("error", {}).get("message"))
teste("padrao", {})
teste("parcelas", {"payment_method_options[card][installments][enabled]": "true"})
teste("igual ao servidor", {"customer_creation": "always", "payment_method_options[card][installments][enabled]": "true", "allow_promotion_codes": "true"})
