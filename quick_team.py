"""Local desktop team. Only the two pinned, public model files can be fetched."""
import hashlib
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
from urllib.request import build_opener, ProxyHandler

import local_team

FILES = {
    '0.5': ('9217f5db79a29953eb74d5343926648285ec7e67',491400032,
            '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'),
    '1.5': ('91cad51170dc346986eccefdc2dd33a9da36ead9',1117320736,
            '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e')
}


def ollama_ready():
    try:
        with build_opener(ProxyHandler({}),local_team.LocalOnly()).open(local_team.OLLAMA+'tags',timeout=2) as r:
            return local_team.available(json.load(r)['models'])
    except (OSError, ValueError, KeyError, TypeError):
        return False


class Engine:
    models = ('Qwen2.5 0.5B','Qwen2.5 1.5B')

    def __init__(self, folder):
        self.folder = folder
        self.exe = Path(sys.executable).parent/'engine'/('llama-completion.exe' if os.name=='nt' else 'llama-completion')

    def path(self, size):
        return self.folder/f'qwen2.5-{size}b-instruct-q4_k_m.gguf'

    def missing(self):
        return sum(n for size,(_,n,_) in FILES.items() if not self.path(size).is_file())

    def prepare(self, progress):
        import certifi
        from urllib.request import urlopen
        self.folder.mkdir(parents=True,exist_ok=True)
        for size,(revision,length,digest) in FILES.items():
            path = self.path(size)
            if path.exists():
                progress('verify')
                with path.open('rb') as f:
                    if hashlib.file_digest(f,'sha256').hexdigest()==digest:
                        continue
                raise ValueError('Damaged cached model')
            url = f'https://huggingface.co/Qwen/Qwen2.5-{size}B-Instruct-GGUF/resolve/{revision}/{path.name}'
            temp = None
            try:
                progress('download '+size+'B 0%')
                with urlopen(url,timeout=120,context=ssl.create_default_context(cafile=certifi.where())) as r, tempfile.NamedTemporaryFile(dir=self.folder,delete=False) as f:
                    temp = Path(f.name)
                    h = hashlib.sha256()
                    while chunk := r.read(1024*1024):
                        f.write(chunk)
                        h.update(chunk)
                        if f.tell()>length:
                            raise ValueError('Oversized model')
                        progress(f'download {size}B {100*f.tell()//length}%')
                if h.hexdigest()!=digest:
                    raise ValueError('Model checksum failed')
                temp.replace(path)
            finally:
                if temp:
                    temp.unlink(missing_ok=True)

    def generate(self, model, prompt):
        size = model.split()[1][:-1]
        text = ('<|im_start|>system\nAnswer in the language of the user task.<|im_end|>\n'
                '<|im_start|>user\n'+prompt+'<|im_end|>\n<|im_start|>assistant\n')
        env = {k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_','GGML_','DYLD_'))}
        if sys.platform.startswith('linux'):
            env['LD_LIBRARY_PATH'] = str(self.exe.parent)
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory)/'prompt.txt'
            file.write_text(text,encoding='utf-8')
            result = subprocess.run([str(self.exe),'-m',str(self.path(size)),'-f',str(file),
                '-n','384','-c','8192','--temp','0','--no-display-prompt','--no-conversation',
                '--no-warmup','--no-escape','--no-perf'],env=env,cwd=self.exe.parent,
                stdin=subprocess.DEVNULL,capture_output=True,timeout=300,check=True,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        body = result.stdout.decode('utf-8').strip()
        if not body:
            raise ValueError('Empty local answer')
        return dict(done=True,message=dict(content=body))


def launch(room, goal, engine, use_ollama, extra=()):
    if not isinstance(goal,str) or not 1 <= len(goal.strip()) <= 4000:
        raise ValueError('Enter a task of 1–4000 characters')
    with room.lock:
        if room.run and room.run['status']=='running':
            raise ValueError('Another run is active')
        room.cancel.clear()
        job = dict(status='running', model='Qwen + Gemma' if use_ollama else 'Qwen2.5',
                   step=0,limit=2+len(extra),stage='prepare',team=True)
        if hasattr(engine,'routes'):
            job.update(model=' → '.join(engine.models), external=any(p!='ollama' for p,_,_ in engine.routes.values()))
        room.run = job

    def progress(stage):
        with room.lock:
            if room.cancel.is_set():
                raise InterruptedError()
            job.update(stage=stage,step=job['step']+int(stage=='review'))

    def work():
        try:
            if not use_ollama:
                engine.prepare(progress)
            result = local_team.run(goal,engine=None if use_ollama else engine,progress=progress,extra=extra)
            with room.lock, room.db:
                progress('save')
                db = room.db
                import time
                db.execute('INSERT INTO messages(author,body,created) VALUES(?,?,?)',('You',goal,time.time()))
                task = db.execute("INSERT INTO tasks(title,owner,status) VALUES(?,'You','review')",(goal[:200],)).lastrowid
                for row in result['artifacts']:
                    db.execute('INSERT INTO artifacts(title,body,author,created,task_id,sha256) VALUES(?,?,?,?,?,?)',
                               (row['title'],row['body'],row['author'],row['created'],task,row['sha256']))
                    db.execute('INSERT INTO messages(author,body,created) VALUES(?,?,?)',
                               (row['author'],row['body'],row['created']))
                job.update(status='complete',stage='complete',step=job['limit'],task_id=task)
        except Exception as error:
            with room.lock:
                job.update(status='stopped' if room.cancel.is_set() else 'failed',
                           error=type(error).__name__+' at '+job['stage'])
                if job.get('external'):
                    code=str(error)
                    job['error']=code if code in ('400','401','403','404','429','incomplete') else 'request failed'
        finally:
            if hasattr(engine,'routes'):
                engine.routes.clear()
    threading.Thread(target=work,daemon=True).start()
    return {'ok':True}
