"""Read-only host collector for one explicitly selected authorized container."""
import argparse, datetime, json, re, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--container",required=True)
p.add_argument("--out",default="docker-snapshot.json")
args=p.parse_args()
if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}",args.container): p.error("Invalid container identifier")
def read(*parts,optional=False):
    result=subprocess.run(["docker",*parts],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=30)
    if result.returncode and not optional: raise SystemExit("Docker operation failed; confirm Desktop and the named container.")
    return result.stdout[:40000] if not result.returncode else None
meta=json.loads(read("inspect","--format",'{"id":{{json .Id}},"name":{{json .Name}},"image":{{json .Config.Image}},"status":{{json .State.Status}},"health":{{if .State.Health}}{{json .State.Health.Status}}{{else}}null{{end}}}',args.container))
stats=read("stats","--no-stream","--format","{{json .}}",args.container,optional=True)
meta["stats"]=json.loads(stats.splitlines()[0]) if stats and stats.strip() else None
logs=subprocess.run(["docker","logs","--tail","100",args.container],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=20)
meta["logs"]=(logs.stdout+"\n"+logs.stderr)[-16000:] if logs.returncode==0 else None
# Best effort redaction using backend's tested routine, without importing its runtime.
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
try:
    from app.analysis import sanitize
    meta=sanitize(meta)
except ImportError:
    raise SystemExit("Install backend requirements first (see docs/DEPLOYMENT.md). Collector will not write unredacted output.")
snapshot={"source":"Docker CLI (host observation)","collected_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"containers":[meta]}
Path(args.out).write_text(json.dumps(snapshot,indent=2),encoding="utf-8")
print("Snapshot written. Inspect and remove sensitive values before importing into the Docker page.")
