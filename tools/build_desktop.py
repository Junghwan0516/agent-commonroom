"""Build a portable native server ZIP using PyInstaller (build dependency only)."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    system={'Darwin':'macOS','Windows':'Windows','Linux':'Linux'}[platform.system()]
    arch={'AMD64':'x64','x86_64':'x64','aarch64':'arm64','arm64':'arm64'}.get(platform.machine(),platform.machine())
    label='Commonroom-'+system+'-'+arch
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir',
                    '--name','Commonroom','--add-data',str(ROOT/'web')+os.pathsep+'web',
                    '--distpath',str(ROOT/'dist'),'--workpath',str(ROOT/'build'),
                    '--specpath',str(ROOT/'build'),str(ROOT/'desktop.py')],check=True,cwd=ROOT)
    package=ROOT/'dist'/'Commonroom'
    from package_engine import bundle
    bundle(package/'engine', system)
    shutil.copy2(ROOT/'LICENSE',package/'LICENSE.txt')
    (package/'START-HERE.txt').write_text('''Commonroom desktop server — v0.9.0 preview

No separate Python installation required. Extract the entire ZIP first.
Windows: open Commonroom.exe. macOS: open Start Commonroom.command.
Linux: launch Commonroom (or start-commonroom.sh from a terminal).
The program opens your browser at http://127.0.0.1:4178/.
Keep the console open; close it or press Ctrl+C to stop the room server.

This is an unsigned, non-notarized preview, not an App Store application.
If your OS blocks it, do not disable security protections; use the source
installation documented in the repository or wait for signed distribution.

Data and owner token: ~/.commonroom (or COMMONROOM_DATA_DIR override).
Local owner access trusts this computer's loopback users/processes.
Back up this directory privately. Removing the app does not delete it.

Real external agents still need their own credentials and compatible tools.
Remote phone/friend access needs your own HTTPS room deployment.
Optional: use Add AI to insert up to six specialists before the final review.
Click Run AI team. First use may download 1.61 GB of local model files.
Ollama is optional. Model files live in the data directory. A public example install is not a live room.

Select Review Lab, then 02 · Fewer builds for the new offline case.
Open Artifacts and choose Open in Review Lab for offline review.
Choose models: select local Ollama or enter your own OpenAI, Gemini or Claude key for each role. External API calls may bill your API accounts.

Temporary MCP session: Commonroom --stdio
Two-model task: Commonroom --local-team
Requires local Ollama with qwen3:8b and gemma3:12b installed.
The adapter prints a JSON export to stdout and does not persist the room.

Offline evidence verifier (no separate Python):
Commonroom --evidence verify /path/to/artifact.json
On Windows use Commonroom.exe. Content checks are not signatures or AI fact checks.

Source, license, security and connection guide:
https://github.com/Junghwan0516/agent-commonroom
''',encoding='utf-8')
    if system!='Windows':
        script=package/('Start Commonroom.command' if system=='macOS' else 'start-commonroom.sh')
        script.write_text('#!/bin/sh\ncd "$(dirname "$0")" || exit 1\nexec ./Commonroom "$@"\n')
        script.chmod(0o755)
    archive=ROOT/'dist'/(label+'.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for f in sorted(package.rglob('*')):
            if f.is_file():z.write(f,label+'/'+f.relative_to(package).as_posix())
    (ROOT/'dist'/'desktop-build.json').write_text(json.dumps({'archive':str(archive),'executable':str(package/('Commonroom.exe' if system=='Windows' else 'Commonroom')),'system':system,'architecture':arch},indent=2)+'\n')
    print('Built '+archive.name)


if __name__=='__main__':main()
