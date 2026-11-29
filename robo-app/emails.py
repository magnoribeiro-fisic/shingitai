"""Personaliza o e-mail de acesso do Firebase (o mesmo modelo serve para boas-vindas e para "esqueci a senha")
e faz o link abrir dentro do app (tela própria de criar senha)."""
import os, json, requests, google.auth
from google.auth.transport.requests import Request
P = os.environ["GCP_PROJECT"]; APP = "https://magnoribeiro-fisic.github.io/shingitai/app/"
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"]); cred.refresh(Request())
H = {"Authorization": "Bearer " + cred.token, "X-Goog-User-Project": P}
IT = f"https://identitytoolkit.googleapis.com/admin/v2/projects/{P}/config"
CORPO = """<div style="font-family:Arial,Helvetica,sans-serif;max-width:520px;margin:0 auto;color:#111318">
<p style="font-size:26px;font-weight:bold;letter-spacing:1px;margin:0 0 18px"><span style="color:#e10600">S</span>HIN GI TAI</p>
<p style="font-size:17px;margin:0 0 12px"><b>Seja muito bem-vindo(a)! 💪</b></p>
<p style="font-size:15px;line-height:1.5;margin:0 0 12px">Seu acesso à <b>Área do Aluno Shin Gi Tai</b> está liberado para o e-mail <b>%EMAIL%</b>.</p>
<p style="font-size:15px;line-height:1.5;margin:0 0 20px">Toque no botão abaixo para criar sua senha e já ver o treino de hoje:</p>
<p style="margin:0 0 22px"><a href="%LINK%" style="background:#e10600;color:#ffffff;text-decoration:none;font-weight:bold;font-size:16px;padding:14px 22px;border-radius:12px;display:inline-block">Acessar minha área do aluno</a></p>
<p style="font-size:13px;line-height:1.5;color:#6b7280;margin:0 0 8px">Pediu para trocar a senha? Use o mesmo botão para criar uma nova.</p>
<p style="font-size:13px;line-height:1.5;color:#6b7280;margin:0 0 8px">Por segurança, o link vale por 1 hora. Se ele expirar, abra o app e toque em <b>"Primeiro acesso ou esqueci minha senha"</b>: <a href="APP" style="color:#e10600">APP</a></p>
<p style="font-size:13px;line-height:1.5;color:#6b7280;margin:18px 0 0">Bons treinos!<br>Magno Ribeiro · Shin Gi Tai</p></div>""".replace("APP", APP)
r = requests.patch(IT + "?updateMask=notification.sendEmail.callbackUri", headers=H, json={"notification": {"sendEmail": {"callbackUri": APP}}}, timeout=60)
print("callbackUri", r.status_code, r.text[:300] if r.status_code >= 300 else "ok")
c = requests.get(IT, headers=H, timeout=60).json().get("notification", {}).get("sendEmail", {})
print("callbackUri:", c.get("callbackUri")); t = c.get("resetPasswordTemplate", {}); print("assunto:", t.get("subject"), "| corpo personalizado:", bool(t.get("body")))
print(json.dumps({k: v for k, v in c.items() if k != "resetPasswordTemplate"}, ensure_ascii=False)[:800]); print(json.dumps(t, ensure_ascii=False)[:600])
