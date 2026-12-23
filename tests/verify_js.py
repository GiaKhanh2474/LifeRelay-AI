"""Optional client contract tests, run from the package root with Node 22+."""
import subprocess,sys,re,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for f in ('web/app.js','web/map.js'):
    subprocess.run(['node','--check',f],cwd=root,check=True)
sample=subprocess.check_output([sys.executable,'-B','tests/fixture_states.py'],cwd=root)
subprocess.run(['node','tests/check_templates.js'],input=sample,check=True,cwd=root)
with tempfile.TemporaryDirectory() as d:
    server=subprocess.Popen([sys.executable,'-S','-B','app.py','--data',d,'--port','0','--no-browser'],cwd=root,
                            stdout=subprocess.PIPE,text=True)
    try:
        lines=[server.stdout.readline() for _ in range(4)]
        base=re.search(r'http://127\.0\.0\.1:\d+',lines[1]).group()
        subprocess.run(['node','tests/check_client.js',base],cwd=root,check=True,timeout=30)
    finally:
        server.terminate();server.wait(timeout=10)
