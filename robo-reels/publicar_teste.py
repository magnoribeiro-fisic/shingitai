#!/usr/bin/env python3
"""Publica Reels de TESTE (trial reels) no @magno.riibeiro a partir da fila do branch fila-reels.
fila.json: [{id, quando (ISO UTC), legenda, status, ...}] ; videos/<id>.mp4 no mesmo branch (URL raw pública).
Campo opcional 'destino': teste (padrão) | feed_riibeiro | feed_brap.
Publica no máximo 1 por execução (o item vencido mais antigo) e atualiza métricas dos já publicados.
Token da Meta lido do Firestore (sem segredo no GitHub)."""
import os, json, time, datetime, requests, google.auth
from google.auth.transport.requests import Request
G = 'https://graph.facebook.com/v24.0'; REPO = os.environ['GITHUB_REPOSITORY']
RIIBEIRO = '17841461785918428'
cr, proj = google.auth.default(scopes=['https://www.googleapis.com/auth/datastore']); cr.refresh(Request())
FB = f"https://firestore.googleapis.com/v1/projects/{os.environ.get('GCP_PROJECT') or proj}/databases/(default)/documents"
FH = {'Authorization': 'Bearer ' + cr.token}
BRAP = None
r = requests.get(f'{FB}/config_privada/repost_brap', headers=FH, timeout=60)
if r.ok: BRAP = r.json().get('fields', {}).get('INSTAGRAM_BRAP_ID', {}).get('stringValue')
TOKENS = []
for doc, campo in [('config_privada/repost_brap', 'META_ACCESS_TOKEN'), ('config_privada/instagram', 'IG_TOKEN')]:
    r = requests.get(f'{FB}/{doc}', headers=FH, timeout=60)
    if r.ok and campo in r.json().get('fields', {}): TOKENS.append(r.json()['fields'][campo]['stringValue'])
print('tokens disponíveis:', len(TOKENS))
for i, t in enumerate(TOKENS):
    r = requests.get(f'{G}/{RIIBEIRO}', params={'fields': 'username', 'access_token': t}, timeout=60).json()
    print('token', i, '->', r.get('username') or r.get('error', {}).get('message', '')[:120])

def call(method, path, tok, **p):
    p['access_token'] = tok
    r = requests.request(method, f'{G}/{path}', params=p if method == 'GET' else None, data=p if method != 'GET' else None, timeout=120)
    j = r.json()
    if 'error' in j: raise RuntimeError(json.dumps(j['error'])[:400])
    return j

FILA = 'fila.json'; fila = json.load(open(FILA)); agora = datetime.datetime.now(datetime.timezone.utc)
SHA = os.popen('git rev-parse HEAD').read().strip()

def publicar(it):
    url = f'https://raw.githubusercontent.com/{REPO}/{SHA}/videos/{it["id"]}.mp4'
    erro = None
    # destino: 'teste' (padrão, Reel de teste no riibeiro), 'feed_riibeiro' ou 'feed_brap'
    dest = it.get('destino', 'teste')
    conta = BRAP if dest == 'feed_brap' else RIIBEIRO
    extra = {'share_to_feed': 'true'} if dest.startswith('feed') else {'trial_params': json.dumps({'graduation_strategy': 'MANUAL'})}
    if dest.startswith('feed'):
        # nunca duplicar no feed: confere legenda dos últimos posts da conta
        try:
            ult = call('GET', f'{conta}/media', TOKENS[0], fields='caption,is_shared_to_feed', limit=30).get('data', [])
            # Reel de TESTE (is_shared_to_feed=false) com a mesma legenda não conta como duplicado no feed
            if any((m.get('caption') or '')[:80] == it['legenda'][:80] and m.get('is_shared_to_feed') is not False for m in ult):
                it.update(status='ja_existia'); print('JA_EXISTIA no feed', it['id']); return
        except Exception as e: print('checagem de duplicado falhou:', e)
    for tok in TOKENS:
        try:
            cid = call('POST', f'{conta}/media', tok, media_type='REELS', video_url=url, caption=it['legenda'], **extra)['id']
            for _ in range(60):
                st = call('GET', cid, tok, fields='status_code,status')
                if st['status_code'] == 'FINISHED': break
                if st['status_code'] in ('ERROR', 'EXPIRED'): raise RuntimeError(json.dumps(st))
                time.sleep(8)
            mid = call('POST', f'{conta}/media_publish', tok, creation_id=cid)['id']
            info = call('GET', mid, tok, fields='permalink,is_shared_to_feed')
            it.update(status='publicado', media_id=mid, permalink=info.get('permalink', ''), no_feed=info.get('is_shared_to_feed'),
                      publicado_em=datetime.datetime.now(datetime.timezone.utc).isoformat(), tok=TOKENS.index(tok))
            print('PUBLICADO', it['id'], info); return
        except Exception as e:
            erro = str(e); print('falhou com um token:', erro)
    it['tentativas'] = it.get('tentativas', 0) + 1; it['erro'] = (erro or '')[:300]
    if it['tentativas'] >= 3: it['status'] = 'erro'

JANELA = int(os.environ.get('JANELA_MIN', '110'))
def salvar(msg):
    json.dump(fila, open(FILA, 'w'), ensure_ascii=False, indent=1)
    os.system(f'git -c user.name=robo -c user.email=robo@shingitai commit -qam "{msg}" && git push -q')
inicio = time.time()
while True:
    agora = datetime.datetime.now(datetime.timezone.utc)
    pend = sorted([i for i in fila if i.get('status', 'pendente') == 'pendente'], key=lambda i: i['quando'])
    if not pend: break
    quando = datetime.datetime.fromisoformat(pend[0]['quando'])
    espera = (quando - agora).total_seconds()
    if espera > 0:
        # espera dentro do próprio job (o cron do GitHub atrasa muito), até JANELA minutos desde o início
        if (time.time() - inicio) + espera > JANELA * 60: break
        print(f'aguardando {int(espera)} s para publicar {pend[0]["id"]}'); time.sleep(espera)
    publicar(pend[0]); salvar(f'fila: {pend[0]["id"]} {pend[0].get("status")}')
agora = datetime.datetime.now(datetime.timezone.utc)
# métricas dos publicados
for it in fila:
    if it.get('status') != 'publicado': continue
    tok = TOKENS[it.get('tok', 0)]
    try:
        f = call('GET', it['media_id'], tok, fields='like_count,comments_count')
        m = {'curtidas': f.get('like_count'), 'comentarios': f.get('comments_count')}
        try:
            ins = call('GET', f"{it['media_id']}/insights", tok, metric='views,reach,shares,saved,follows')
            for d in ins.get('data', []): m[d['name']] = d['values'][0]['value'] if d.get('values') else d.get('total_value', {}).get('value')
        except Exception as e:
            try:
                ins = call('GET', f"{it['media_id']}/insights", tok, metric='views,reach,shares,saved')
                for d in ins.get('data', []): m[d['name']] = d['values'][0]['value']
            except Exception as e2: m['insights_erro'] = str(e2)[:120]
        m['em'] = agora.isoformat(); it['metricas'] = m
    except Exception as e: it['metricas_erro'] = str(e)[:200]
json.dump(fila, open(FILA, 'w'), ensure_ascii=False, indent=1)
print(json.dumps([{k: i.get(k) for k in ('id', 'status', 'permalink', 'metricas')} for i in fila], ensure_ascii=False, indent=1))
