import os,sys,time,json,requests
env=dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.sec/cred.env')) if '=' in l and not l.startswith('#'))
TK=env['META_ACCESS_TOKEN'].strip().strip('"');IG=env['INSTAGRAM_ACCOUNT_ID'].strip().strip('"')
G='https://graph.facebook.com/v24.0'
url=sys.argv[1];cap=open(sys.argv[2]).read()
r=requests.post(f'{G}/{IG}/media',data={'media_type':'REELS','video_url':url,'caption':cap,'trial_params':json.dumps({'graduation_strategy':'MANUAL'}),'access_token':TK}).json();print(r)
cid=r['id']
for _ in range(60):
    s=requests.get(f'{G}/{cid}',params={'fields':'status_code,status','access_token':TK}).json()
    if s.get('status_code') in('FINISHED','ERROR'):break
    time.sleep(6)
print(s)
p=requests.post(f'{G}/{IG}/media_publish',data={'creation_id':cid,'access_token':TK}).json();print(p)
m=requests.get(f"{G}/{p['id']}",params={'fields':'permalink,is_shared_to_feed','access_token':TK}).json();print(m)
