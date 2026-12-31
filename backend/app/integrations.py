"""Bounded public GitHub Actions queries. Private data can be imported from an authorized collector."""
import re
import httpx
from fastapi import HTTPException
from .analysis import sanitize

def github_runs(repo):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}",repo):
        raise HTTPException(422,"Use owner/repository")
    headers={"Accept":"application/vnd.github+json","User-Agent":"DevOpsPilot-AI"}
    base=f"https://api.github.com/repos/{repo}/actions"
    try:
        with httpx.Client(headers=headers, timeout=12, follow_redirects=False) as c:
            r=c.get(base+"/runs",params={"per_page":10})
            if r.status_code in (401,403,404,429):
                raise HTTPException(502,"GitHub repository is unavailable, private, or rate-limited")
            r.raise_for_status()
            runs=[]
            for row in r.json().get("workflow_runs",[])[:10]:
                runs.append({k:row.get(k) for k in ("id","name","status","conclusion","created_at","updated_at","head_sha","html_url","event")})
            failed=next((x for x in runs if x["conclusion"]=="failure"),None)
            jobs=[]
            if failed:
                j=c.get(base+f"/runs/{int(failed['id'])}/jobs",params={"per_page":20})
                j.raise_for_status()
                for job in j.json().get("jobs",[])[:20]:
                    jobs.append({**{k:job.get(k) for k in ("id","name","status","conclusion")}, "steps":[{k:s.get(k) for k in ("name","status","conclusion","number")} for s in job.get("steps",[])[:30]]})
            return sanitize({"repository":repo,"runs":runs,"failed_run_id":failed["id"] if failed else None,"jobs":jobs,"source":"GitHub Actions public REST API","note":"Job and step metadata; paste authorized raw failure logs in Log Analyzer for deeper analysis."})
    except (httpx.HTTPError,ValueError,TypeError,KeyError):
        raise HTTPException(502,"Unable to retrieve GitHub workflow data")
