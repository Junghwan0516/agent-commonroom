"""Bundle only the pinned llama.cpp completion runtime and accompanying notices."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.request import urlopen

TAG = 'b13729'
ASSETS = {
    'macOS': ('macos-arm64.tar.gz', '3b8458cfc42f940fd9d13c442674900f20f5c143701e153ab706698689225bbf'),
    'Linux': ('ubuntu-x64.tar.gz', '13beb4f4e63e957da0488131eaf19358097f2870ecb690e42eac845575c65d9e'),
    'Windows': ('win-cpu-x64.zip', '3b6294cce190079e62d8d331557991d0ce88108451f1d34b4b187679eb6e1f4a'),
}


def bundle(folder, system):
    suffix, digest = ASSETS[system]
    name = f'llama-{TAG}-bin-{suffix}'
    url = f'https://github.com/ggml-org/llama.cpp/releases/download/{TAG}/{name}'
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        archive = Path(work)/name
        with urlopen(url, timeout=120) as response, archive.open('wb') as out:
            shutil.copyfileobj(response, out)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise RuntimeError('Engine checksum mismatch')
        root = Path(work)/'unpacked'
        shutil.unpack_archive(archive, root)
        for f in root.rglob('*'):
            if f.is_file() and (f.name in ('llama-completion','llama-completion.exe') or
                    f.suffix in ('.dll','.dylib') or '.so' in f.name or
                    f.name.lower().startswith(('license','notice'))):
                shutil.copy2(f, folder/f.name)
    exe = folder/('llama-completion.exe' if system == 'Windows' else 'llama-completion')
    exe.chmod(0o755)
    subprocess.run([str(exe),'--version'],check=True,timeout=30)
    (folder/'SOURCE.txt').write_text(url+'\nSHA256 '+digest+'\n')
