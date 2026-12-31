"""Collect an authorized repository's real workflow metadata and failed-job logs."""
import argparse, datetime, json, os, re, sys
from pathlib import Path
import httpx
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--repo",required=True)
p.add_argument("--out",default="github-snapshot.json")
a=p.parse_args()
if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",a.repo): p.error("Use owner/repository")
token=os.getenv("GITHUB_TOKEN","")
headers={"Accept":"application/vnd.github+json","User-Agent":"DevOpsPilot-AI-Collector"}
if token: headers["Authorization"]="Bearer "+token
base="https://api.github.com/repos/"+a.repo+"/actions"
with httpx.Client(headers=headers,timeout=15,follow_redirects=False) as c:
    r=c.get(base+"/runs",params={"per_page":10});r.raise_for_status()
    runs=[{k:x.get(k) for k in ("id","name","status","conclusion","created_at","updated_at","html_url")} for x in r.json().get("workflow_runs",[])[:10]]
    failed=next((r for r in runs if r["conclusion"]=="failure"),None)
    jobs=[]
    if failed:
        r=c.get(base+f"/runs/{int(failed['id'])}/jobs",params={"per_page":20});r.raise_for_status()
        for j in r.json().get("jobs",[])[:20]:
            job={k:j.get(k) for k in ("id","name","status","conclusion")}
            job["steps"]=[{k:x.get(k) for k in ("name","status","conclusion","number")} for x in j.get("steps",[])[:30]]
            # For privacy, raw private CI logs are intentionally not downloaded automatically.
            jobs.append(job)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from app.analysis import sanitize
data=sanitize({"source":"GitHub Actions REST API (host observation)","repository":a.repo,"collected_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"runs":runs,"jobs":jobs})
Path(a.out).write_text(json.dumps(data,indent=2),encoding="utf-8")
print("Workflow snapshot saved. Paste authorized raw job logs into Log Analyzer separately if needed.")
