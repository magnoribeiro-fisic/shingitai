"""Sobe para a Meta as mídias de robo-app/whatsapp-boasvindas.json e grava os IDs em config_privada/whatsapp_midias
(o robô usa esses IDs; renova sozinho a cada 20 dias). Não imprime segredos."""
import os, json, hashlib, time, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); cred.refresh(Request())
H = {"Authorization": "Bearer " + cred.token}
FS = f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/config_privada"
c = requests.get(f"{FS}/whatsapp", headers=H, timeout=60).json()["fields"]
tok, phone = c["META_TOKEN"]["stringValue"], c["PHONE_ID"]["stringValue"]
campos = {}
for i in json.load(open("robo-app/whatsapp-boasvindas.json")):
    if not i.get("link"): continue
    r = requests.get(i["link"], timeout=60); r.raise_for_status()
    mime = r.headers.get("content-type", "video/mp4").split(";")[0].strip()
    u = requests.post(f"https://graph.facebook.com/v21.0/{phone}/media", headers={"Authorization": "Bearer " + tok},
                      data={"messaging_product": "whatsapp", "type": mime},
                      files={"file": (i["link"].split("?")[0].rsplit("/", 1)[-1], r.content, mime)}, timeout=120).json()
    if "id" not in u:
        print(f"::error::{i.get('produto')} recusado pela Meta: {json.dumps(u.get('error', u))[:400]}"); continue
    info = requests.get(f"https://graph.facebook.com/v21.0/{u['id']}", headers={"Authorization": "Bearer " + tok}, timeout=60).json()
    print(f"::notice::{i.get('produto')} OK na Meta: {info.get('mime_type')} {info.get('file_size')} bytes")
    campos[hashlib.sha1(i["link"].encode()).hexdigest()] = {"mapValue": {"fields": {"id": {"stringValue": u["id"]}, "em": {"integerValue": str(int(time.time()*1000))}}}}
if campos:
    mask = "&".join(f"updateMask.fieldPaths=`{k}`" for k in campos)
    requests.patch(f"{FS}/whatsapp_midias?{mask}", headers=H, json={"fields": campos}, timeout=60).raise_for_status()
    print(f"::notice::{len(campos)} IDs gravados para o robo")
