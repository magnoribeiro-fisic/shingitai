"""Monta os cursos do app (app_cursos) a partir dos manifestos da importação (app_importacao).
Não sobrescreve curso já existente (edições do painel ficam), a menos que FORCAR=1."""
import os, re, json, hashlib, requests, google.auth
from google.auth.transport.requests import Request

P = os.environ["GCP_PROJECT"]; FORCAR = os.environ.get("FORCAR") == "1"
cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"])
def call(m, u, **kw):
    if not cred.valid: cred.refresh(Request())
    r = requests.request(m, u, headers={"Authorization": "Bearer " + cred.token}, timeout=60, **kw)
    if r.status_code >= 300 and r.status_code != 404: raise RuntimeError(r.text[:500])
    return r
FS = f"https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents"
def enc(v):
    if v is None: return {"nullValue": None}
    if isinstance(v, bool): return {"booleanValue": v}
    if isinstance(v, int): return {"integerValue": str(v)}
    if isinstance(v, str): return {"stringValue": v}
    if isinstance(v, list): return {"arrayValue": {"values": [enc(x) for x in v]}}
    if isinstance(v, dict): return {"mapValue": {"fields": {k: enc(x) for k, x in v.items()}}}
def dec(v):
    k, x = next(iter(v.items()))
    if k == "nullValue": return None
    if k == "integerValue": return int(x)
    if k == "arrayValue": return [dec(i) for i in x.get("values", [])]
    if k == "mapValue": return {a: dec(b) for a, b in x.get("fields", {}).items()}
    return x

SITE = "https://magnoribeiro-fisic.github.io/shingitai/"
CURSOS = {
    "iniciantes": dict(titulo="Físico de Lutador: Iniciantes", ordem=1, ofertaVenda="iniciantes", capa=SITE + "img/capa-iniciantes.jpg",
        descricao="Do zero à primeira barra, flexão e paralela: a base de todo exercício livre, com progressões isométricas e negativas."),
    "forca": dict(titulo="Força de Lutador", ordem=2, ofertaVenda="forca", capa=SITE + "img/capa-forca.jpg",
        descricao="Força bruta com o peso do corpo: duas semanas de treino (força e força isométrica) com videoaula de cada exercício."),
    "nutricao": dict(titulo="Nutrição de Combate — 20 Hipercalóricos Naturais", ordem=3, ofertaVenda="nutricao", capa=SITE + "img/capa-nutricao.jpg",
        descricao="20 receitas de hipercalóricos naturais para ganhar peso e massa sem suplemento caro."),
}
EM_BREVE = {
    "muscle-up": dict(titulo="Muscle Up", ordem=10, descricao="Da barra ao muscle up, passo a passo. Em gravação."),
    "front-lever": dict(titulo="Front Lever", ordem=11, descricao="Progressões completas até o front lever. Em gravação."),
    "back-lever": dict(titulo="Back Lever", ordem=12, descricao="Progressões completas até o back lever. Em gravação."),
}
IGNORAR = re.compile(r"grava[cç][aã]o de tela|foto do", re.I)
limpa = lambda s: re.sub(r"^\s*\d+\s*[-–.]\s*", "", s).strip()
def titulo_aula(nome):
    t = limpa(os.path.splitext(nome)[0])
    return t[:1].upper() + t[1:]
def titulo_mod(p):
    t = limpa(p)
    t = re.sub(r"^aulas em v[ií]deo\s*\((.*)\)$", lambda m: "Aulas: " + m.group(1), t, flags=re.I)
    return t[:1].upper() + t[1:]

def existe(cid):
    r = call("GET", f"{FS}/app_cursos/{cid}")
    return r.status_code == 200

for cid, meta in CURSOS.items():
    r = call("GET", f"{FS}/app_importacao/{cid}")
    if r.status_code != 200: print("sem manifesto:", cid); continue
    if existe(cid) and not FORCAR: print("já existe (mantido):", cid); continue
    man = {k: dec(v) for k, v in r.json()["fields"].items()}
    modulos, ordem = [], []
    for it in man["itens"]:
        if IGNORAR.search(it["nome"]): continue
        pasta = it["pasta"] or meta["titulo"]
        if pasta not in ordem: ordem.append(pasta); modulos.append({"id": "m-" + hashlib.md5(pasta.encode()).hexdigest()[:8], "titulo": titulo_mod(pasta) if cid != "nutricao" else "Material", "aulas": []})
        m = modulos[ordem.index(pasta)]
        m["aulas"].append({"id": "a-" + hashlib.md5(it["caminho"].encode()).hexdigest()[:10], "titulo": titulo_aula(it["nome"]),
                           "tipo": it["tipo"], "descricao": "", "duracao": it.get("duracao"),
                           "arquivo": {"provedor": "gcs", "bucket": man["bucket"], "caminho": it["caminho"]}})
    doc = {**meta, "ativo": True, "emBreve": False, "cor": None, "modulos": modulos}
    call("PATCH", f"{FS}/app_cursos/{cid}", json={"fields": {k: enc(v) for k, v in doc.items()}}).raise_for_status()
    print(f"CURSO {cid}: {len(modulos)} módulos, {sum(len(m['aulas']) for m in modulos)} aulas")
    for m in modulos: print("   -", m["titulo"], f"({len(m['aulas'])})")

for cid, meta in EM_BREVE.items():
    if existe(cid): continue
    doc = {**meta, "ativo": True, "emBreve": True, "capa": None, "cor": None, "ofertaVenda": None, "modulos": []}
    call("PATCH", f"{FS}/app_cursos/{cid}", json={"fields": {k: enc(v) for k, v in doc.items()}}).raise_for_status()
    print("em breve:", cid)
print("CATALOGO OK")
