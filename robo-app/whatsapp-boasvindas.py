"""Grava robo-app/whatsapp-boasvindas.json em config_privada/whatsapp.boasVindas (mensagens que o robô manda
uma vez a cada contato novo). O robô relê a configuração a cada 5 min."""
import os, json, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); cred.refresh(Request())
def enc(v):
    if isinstance(v, str): return {"stringValue": v}
    if isinstance(v, list): return {"arrayValue": {"values": [enc(x) for x in v]}}
    if isinstance(v, dict): return {"mapValue": {"fields": {k: enc(x) for k, x in v.items()}}}
itens = json.load(open("robo-app/whatsapp-boasvindas.json"))
for i in itens:
    if i.get("link"):
        r = requests.head(i["link"], timeout=30, allow_redirects=True)
        print(f"::notice::{i['tipo']} {i['link']} -> {r.status_code} {r.headers.get('content-type')} {r.headers.get('content-length')}")
        assert r.status_code == 200, "mídia fora do ar"
u = f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/config_privada/whatsapp?updateMask.fieldPaths=boasVindas"
r = requests.patch(u, headers={"Authorization": "Bearer " + cred.token}, json={"fields": {"boasVindas": enc(itens)}}, timeout=60)
r.raise_for_status(); print(f"::notice::BOAS-VINDAS GRAVADAS: {len(itens)} itens ({', '.join(i['tipo'] for i in itens)})")
