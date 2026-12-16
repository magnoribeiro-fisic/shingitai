"""Troca o index.js do robô do WhatsApp pela versão nova, que fica só criptografada no repositório público
(robo-app/whatsapp-index.enc + whatsapp-chave.enc, com a chave pública do robô; a privada está em config_privada/app.programaChave).
Versão 15/12/2026: mídia das boas-vindas sobe para a Meta e vai pelo ID (o link do site falhava sem avisar); falhas de entrega aparecem no log e no painel.
Versão 03/12/2026: acesso de 1 ano (Força e Iniciantes) / vitalício (Hipercalóricos) e valor em 12x junto do preço.
Versão 30/11/2026: benefícios dos cursos sempre em 1ª pessoa (experiência do Magno), nunca promessa ao cliente."""
import os, sys, subprocess, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; destino = sys.argv[1]
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); cred.refresh(Request())
r = requests.get(f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents/config_privada/app",
                 headers={"Authorization": "Bearer " + cred.token}, timeout=60); r.raise_for_status()
open("/tmp/robo.pem", "w").write(r.json()["fields"]["programaChave"]["stringValue"])
sh = lambda *a: subprocess.run(a, check=True)
sh("openssl", "pkeyutl", "-decrypt", "-inkey", "/tmp/robo.pem", "-pkeyopt", "rsa_padding_mode:oaep", "-pkeyopt", "rsa_oaep_md:sha256",
   "-in", "robo-app/whatsapp-chave.enc", "-out", "/tmp/k.txt")
sh("openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", "robo-app/whatsapp-index.enc", "-out", destino, "-pass", "file:/tmp/k.txt")
for f in ["/tmp/robo.pem", "/tmp/k.txt"]: os.remove(f)
print("index.js novo aplicado")
