"""Exercise a packaged executable without opening a browser or touching real data."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
meta=json.loads((ROOT/'dist/desktop-build.json').read_text())
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
with tempfile.TemporaryDirectory() as temp:
    env=dict(os.environ,COMMONROOM_DATA_DIR=str(Path(temp)/'data'))
    binary=meta['executable']
    listing=json.dumps(dict(jsonrpc='2.0', id=1, method='tools/list'))
    result=subprocess.run([binary,'--stdio'],input=listing+'\n',text=True,capture_output=True,check=True,timeout=20,env=env)
    assert len(json.loads(result.stdout)['result']['tools'])==8
    subprocess.run([binary,'--local-team','--help'],check=True,timeout=20,env=env)
    with (Path(temp)/'server.log').open('w') as log:
        process=subprocess.Popen([meta['executable'],'--no-browser','--port',str(port)],env=env,stdout=log,stderr=log,cwd=temp)
        try:
            base='http://127.0.0.1:'+str(port)
            for _ in range(120):
                if process.poll() is not None:raise RuntimeError('Packaged server exited before readiness')
                try:
                    with urlopen(base,timeout=1) as r:
                        html=r.read();cookie=r.headers.get('Set-Cookie','').split(';')[0]
                    break
                except OSError:time.sleep(.25)
            else:raise RuntimeError('Packaged server readiness timeout')
            assert b'commonroom-server' in html and cookie and b'providerDialog' in html
            with urlopen(Request(base+'/review.html',headers={'Cookie':cookie})) as r:
                assert b'Commonroom' in r.read() and 'nonce-' in r.headers['Content-Security-Policy']
            for case in ('build-events','ci-runs'):
                with urlopen(Request(base+'/review.html?case='+case,headers={'Cookie':cookie})) as r:
                    page=r.read()
                    assert b'id="sample"' in page and b'id="runs"' in page
                    assert b'suggesting possible runner failures or delays' in page
            for asset in ('app.js','style.css','install.js','manifest.webmanifest','icon-192.png','icon-512.png'):
                with urlopen(base+'/'+asset) as r:assert len(r.read())>0
            request=Request(base+'/api/message',json.dumps({'body':'Disposable native smoke test'}).encode(),{'Content-Type':'application/json','Cookie':cookie})
            with urlopen(request) as r:assert json.load(r)['ok']
            with urlopen(Request(base+'/api/state',headers={'Cookie':cookie})) as r:assert json.load(r)['messages'][0]['body']=='Disposable native smoke test'
            def post(action,data):
                request=Request(base+'/api/'+action,json.dumps(data).encode(),{'Content-Type':'application/json','Cookie':cookie})
                with urlopen(request) as r:return json.load(r)
            post('task',{'title':'Native linked task'})
            post('artifact',{'title':'Native result','body':'Native evidence','task_id':1})
            page=post('read',{'collection':'artifacts','limit':1})
            assert page['items'][0]['task_id']==1
            assert page['items'][0]['sha256']==hashlib.sha256(b'Native evidence').hexdigest()
            proof=Path(temp)/'artifact.json'
            proof.write_text(json.dumps({'format':'commonroom-artifact/1','artifact':page['items'][0]}),encoding='utf-8')
            checked=subprocess.run([meta['executable'],'--evidence','verify',str(proof)],capture_output=True,text=True,timeout=20)
            assert checked.returncode==0,checked.stderr
            changed=page['items'][0].copy();changed['body']='Changed after download'
            proof.write_text(json.dumps({'format':'commonroom-artifact/1','artifact':changed}),encoding='utf-8')
            assert subprocess.run([meta['executable'],'--evidence','verify',str(proof)],capture_output=True,timeout=20).returncode==1
            info=post('team-info',{})
            assert info['bundled'] and info['missing']==1608720768,info
            if os.environ.get('COMMONROOM_TEST_COMPACT')=='1':
                post('team-start',{'goal':'Say hello in English.', 'mode':'compact','download_bytes':info['missing']})
                for _ in range(360):
                    state=post('read',{})
                    if state['run']['status']!='running':break
                    time.sleep(2)
                assert state['run']['status']=='complete',state['run']
                assert len(state['artifacts'])==3
                for row in state['artifacts'][1:]:
                    assert row['task_id']==2 and row['body'].strip()
                    assert hashlib.sha256(row['body'].encode()).hexdigest()==row['sha256']
                assert post('team-info',{})['missing']==0
                assert len(post('review-pair',{'task':2})['artifacts'])==2
                print('Fresh download and two compact model generations passed')
            token=Path(temp)/'data/owner.token';assert token.exists()
            print(json.dumps({'system':meta['system'],'architecture':meta['architecture'],'native_http_assets_and_write':'passed','task_linked_fingerprint_and_history':'passed','separate_python_required':False}))
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill();process.wait()
