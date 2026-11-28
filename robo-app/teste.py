"""Cria a conta do administrador (sem senha — ele cria pelo 'Primeiro acesso') e testa as rotas públicas do servidor."""
import os, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; API = "https://app-cursos-348938527666.us-central1.run.app"
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
cred.refresh(Request())
H = {"Authorization": "Bearer " + cred.token, "x-goog-user-project": P}
for email in ["magno.brap@gmail.com"]:
    r = requests.post(f"https://identitytoolkit.googleapis.com/v1/projects/{P}/accounts:lookup", headers=H, json={"email": [email]})
    if r.ok and r.json().get("users"): print("admin já existe:", email)
    else:
        r = requests.post(f"https://identitytoolkit.googleapis.com/v1/projects/{P}/accounts", headers=H, json={"email": email, "displayName": "Magno Ribeiro"})
        print("admin criado:", email, r.status_code, r.text[:200] if not r.ok else "")
print("saude:", requests.get(API + "/saude").text)
o = requests.get(API + "/api/ofertas").json(); print("ofertas:", [(x["id"], x["preco"]) for x in o])
for of in ["iniciantes", "forca", "nutricao"]:
    r = requests.get(f"{API}/comprar/{of}", allow_redirects=False)
    print("comprar", of, r.status_code, (r.headers.get("location") or "")[:40])
r = requests.get(API + "/api/eu"); print("sem login /api/eu:", r.status_code)
r = requests.post(API + "/stripe/webhook", data=b"{}", headers={"stripe-signature": "x"}); print("webhook sem assinatura:", r.status_code)
print("TESTE OK")
