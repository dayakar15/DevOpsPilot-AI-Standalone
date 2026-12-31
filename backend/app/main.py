"""REST API. Run: uvicorn app.main:app --host 127.0.0.1 --port 8000."""
from datetime import datetime, timezone
from contextlib import asynccontextmanager
import json
import logging
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text, func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db, engine, Base
from .models import User, Project, Member, Evidence, Incident, Report, Action, Chat, Audit
from .security import current_user, require_project, normalize_email, hasher, verify_password, token, throttle
from .schemas import Account, Register, ProjectInput, MemberInput, AnalyzeInput, SnapshotInput, GithubInput, IncidentInput, IncidentUpdate, InvestigateInput, DecisionInput, Question
from .analysis import parse_logs, analyze_code, hints, ask_model, redact, sanitize, model_status
from .integrations import github_runs

log=logging.getLogger("devopspilot")
@asynccontextmanager
async def lifespan(app):
    # SQLite quick start only; PostgreSQL uses Alembic before server startup.
    if settings.database_url.startswith("sqlite"): Base.metadata.create_all(engine)
    yield
    engine.dispose()

app=FastAPI(title="DevOpsPilot AI",version="1.0.0",lifespan=lifespan)
if settings.local_dev:
    app.add_middleware(CORSMiddleware,allow_origins=[settings.frontend_origin,"http://127.0.0.1:5173"],allow_methods=["GET","POST","PATCH","OPTIONS"],allow_headers=["Authorization","Content-Type"])
@app.middleware("http")
async def safety_headers(request: Request, call_next):
    length=request.headers.get("content-length")
    if length:
        try: too_large=int(length)>1_500_000
        except ValueError: return JSONResponse({"detail":"Invalid content length"},400)
        if too_large: return JSONResponse({"detail":"Request too large"},413)
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    if request.url.path.startswith("/api/"): response.headers["Cache-Control"]="no-store"
    return response

@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    return JSONResponse({"detail":"Invalid request fields"},422)

@app.exception_handler(SQLAlchemyError)
async def db_error(request, exc):
    log.warning("Database operation failed: %s", type(exc).__name__)
    return JSONResponse({"detail":"Database operation failed"},503)

def iso(value): return value.isoformat() if value else None
def user_out(u): return {"id":u.id,"email":u.email,"full_name":u.full_name}
def audit(db,u,action,p=None): db.add(Audit(user_id=u.id,project_id=p,action=action))
def evidence_out(e): return {"id":e.id,"title":e.title,"kind":e.kind,"payload":e.payload,"created_at":iso(e.created_at)}
def incident_out(i): return {"id":i.id,"title":i.title,"service":i.service,"severity":i.severity,"status":i.status,"evidence_ids":i.evidence_ids,"created_at":iso(i.created_at),"resolved_at":iso(i.resolved_at)}
def report_out(r): return {"id":r.id,"version":r.version,"body":r.body,"created_at":iso(r.created_at)}
def action_out(a): return {"id":a.id,"suggestion":a.suggestion,"status":a.status,"decided_by":a.decided_by}
def project_incident(db,p,i):
    row=db.scalar(select(Incident).where(Incident.project_id==p,Incident.id==i))
    if not row: raise HTTPException(404,"Incident not found")
    return row
def evidence_rows(db,p,ids=None):
    q=select(Evidence).where(Evidence.project_id==p)
    if ids is not None: q=q.where(Evidence.id.in_(ids))
    return db.scalars(q.order_by(Evidence.created_at.desc()).limit(100)).all()
def add_evidence(db,u,p,kind,title,payload):
    e=Evidence(project_id=p,created_by=u.id,kind=kind,title=redact(title),payload=sanitize(payload))
    db.add(e); audit(db,u,f"evidence.{kind}",p); db.commit()
    return evidence_out(e)
P="/api/v1"
@app.get("/")
def root(): return {"message":"Welcome to DevOpsPilot AI","version":"1.0.0","status":"running"}
@app.get(P+"/health")
def health(): return {"status":"healthy","service":"DevOpsPilot AI Backend","version":"1.0.0"}
@app.get(P+"/health/database")
def database_health():
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        return {"status":"healthy","connection":"available","database":"sqlite" if settings.database_url.startswith("sqlite") else "postgresql"}
    except SQLAlchemyError: return JSONResponse({"status":"unhealthy","connection":"unavailable"},503)
@app.get(P+"/health/ai")
def ai_health(u:User=Depends(current_user)): return model_status()

@app.post(P+"/auth/register",status_code=201)
def register(body:Register,request:Request,db:Session=Depends(get_db)):
    throttle(request,"register",8,60)
    email=normalize_email(body.email)
    name=body.full_name.strip()
    if not name: raise HTTPException(422,"Name is required")
    u=User(email=email,full_name=name,password_hash=hasher.hash(body.password))
    db.add(u)
    try:
        db.flush(); audit(db,u,"account.register"); db.commit()
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Email is already registered")
    return {"access_token":token(u),"user":user_out(u)}

@app.post(P+"/auth/login")
def login(body:Account,request:Request,db:Session=Depends(get_db)):
    throttle(request,"login",12,60)
    u=db.scalar(select(User).where(User.email==normalize_email(body.email)))
    if not u or not verify_password(body.password,u.password_hash): raise HTTPException(401,"Invalid email or password")
    audit(db,u,"account.login"); db.commit()
    return {"access_token":token(u),"user":user_out(u)}

@app.get(P+"/auth/me")
def me(u:User=Depends(current_user)): return user_out(u)
@app.get(P+"/projects")
def projects(u:User=Depends(current_user),db:Session=Depends(get_db)):
    rows=db.execute(select(Project,Member.role).join(Member,Project.id==Member.project_id).where(Member.user_id==u.id).order_by(Project.created_at.desc())).all()
    return [{"id":p.id,"name":p.name,"description":p.description,"role":role,"created_at":iso(p.created_at)} for p,role in rows]
@app.post(P+"/projects",status_code=201)
def create_project(body:ProjectInput,u:User=Depends(current_user),db:Session=Depends(get_db)):
    name=body.name.strip()
    if not name: raise HTTPException(422,"Project name is required")
    p=Project(name=redact(name),description=redact(body.description),owner_id=u.id)
    db.add(p); db.flush(); db.add(Member(project_id=p.id,user_id=u.id,role="admin"))
    audit(db,u,"project.create",p.id); db.commit()
    return {"id":p.id,"name":p.name,"description":p.description,"role":"admin"}

@app.get(P+"/projects/{p}/members")
def members(p:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin"})
    rows=db.execute(select(User,Member.role).join(Member,User.id==Member.user_id).where(Member.project_id==p)).all()
    return [{**user_out(user),"role":role} for user,role in rows]
@app.post(P+"/projects/{p}/members",status_code=201)
def add_member(p:str,body:MemberInput,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin"})
    target=db.scalar(select(User).where(User.email==normalize_email(body.email)))
    if not target: raise HTTPException(404,"Registered account not found")
    db.add(Member(project_id=p,user_id=target.id,role=body.role))
    audit(db,u,"member.add",p)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,"Already a member")
    return {"user":user_out(target),"role":body.role}

@app.get(P+"/projects/{p}/evidence")
def list_evidence(p:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p); return [evidence_out(e) for e in evidence_rows(db,p)]

@app.post(P+"/projects/{p}/analyze/{kind}",status_code=201)
def analyze(p:str,kind:str,body:AnalyzeInput,request:Request,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p); throttle(request,"analyze",12,60)
    if kind not in ("logs","debug","code"): raise HTTPException(404,"Unknown analyzer")
    if kind=="code" and len(body.text)>100000: raise HTTPException(413,"Python source exceeds 100,000 characters")
    safe=redact(body.text)
    data=analyze_code(body.text) if kind=="code" else parse_logs(safe)
    data["rule_hints"]=hints(safe)
    if body.ai: data["ai"]=ask_model("Explain the evidence, potential root cause, safe investigation steps and possible code corrections if appropriate.",data)
    else: data["ai"]={"mode":"not_requested","answer":"Rule-based analysis only. Enable local AI for an interpretation."}
    return add_evidence(db,u,p,kind,body.title,data)

@app.post(P+"/projects/{p}/snapshots",status_code=201)
def import_snapshot(p:str,body:SnapshotInput,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin","devops"})
    if len(json.dumps(body.payload))>200000: raise HTTPException(413,"Snapshot too large")
    expected = {"docker":"containers","github":"runs","aws":"instances"}[body.kind]
    values=body.payload.get(expected)
    if not isinstance(values,list) or any(not isinstance(x,dict) for x in values):
        raise HTTPException(422,f"Snapshot must contain a {expected} array of objects")
    return add_evidence(db,u,p,body.kind,body.title,{"source":"User-imported snapshot (not independently verified)","data":body.payload})
@app.post(P+"/projects/{p}/github",status_code=201)
def github(p:str,body:GithubInput,request:Request,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin","devops"}); throttle(request,"github",5,60)
    return add_evidence(db,u,p,"github",body.repository,github_runs(body.repository))

@app.get(P+"/projects/{p}/incidents")
def incidents(p:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p)
    return [incident_out(i) for i in db.scalars(select(Incident).where(Incident.project_id==p).order_by(Incident.created_at.desc()).limit(100)).all()]

@app.post(P+"/projects/{p}/incidents",status_code=201)
def create_incident(p:str,body:IncidentInput,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p)
    ids=list(dict.fromkeys(body.evidence_ids))
    if len(evidence_rows(db,p,ids))!=len(ids): raise HTTPException(404,"One or more evidence records were not found in this project")
    i=Incident(project_id=p,title=redact(body.title),service=redact(body.service),severity=body.severity,evidence_ids=ids)
    db.add(i); audit(db,u,"incident.create",p); db.commit(); return incident_out(i)
@app.patch(P+"/projects/{p}/incidents/{iid}")
def update_incident(p:str,iid:str,body:IncidentUpdate,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin","devops"})
    i=project_incident(db,p,iid)
    if i.status!=body.status:
        i.status=body.status; i.resolved_at=datetime.now(timezone.utc) if body.status=="resolved" else None
        audit(db,u,"incident.status",p); db.commit()
    return incident_out(i)
@app.get(P+"/projects/{p}/incidents/{iid}/reports")
def reports(p:str,iid:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p); project_incident(db,p,iid)
    return {"reports":[report_out(r) for r in db.scalars(select(Report).where(Report.incident_id==iid).order_by(Report.version.desc()).limit(25)).all()],
      "actions":[action_out(a) for a in db.scalars(select(Action).where(Action.incident_id==iid).order_by(Action.created_at.desc())).all()]}

@app.post(P+"/projects/{p}/incidents/{iid}/investigate",status_code=201)
def investigate(p:str,iid:str,body:InvestigateInput,request:Request,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p); throttle(request,"investigate",8,60)
    i=project_incident(db,p,iid); rows=evidence_rows(db,p,i.evidence_ids)
    evidence=[evidence_out(e) for e in rows]
    # Take an immutable summary and release the database transaction before slow inference.
    snapshot=incident_out(i)
    facts=[{"id":e.id,"title":e.title,"kind":e.kind,"timestamp":iso(e.created_at)} for e in rows]
    rules=hints(json.dumps(evidence))
    db.commit()
    ai=ask_model("Investigate this incident: "+snapshot["title"]+". Provide a probable root cause, uncertainty and recommendations.",evidence) if body.ai else {"mode":"not_requested","answer":"No model interpretation requested."}
    report={"summary":snapshot["title"],"severity":snapshot["severity"],"affected_service":snapshot["service"],
      "timeline":[{"observed_at":f["timestamp"],"evidence_id":f["id"]} for f in facts],
      "evidence":facts,"probable_root_cause":"Not established. Review rule hints and model interpretation.",
      "confidence":"Unverified; no calibrated confidence score.","uncertainty":"Evidence may be incomplete; timestamps are collection times. Model output is advisory.",
      "investigation_steps":rules,"recovery_suggestions":["Verify the affected service and dependency health using authorized tools before taking action."],
      "approval_status":"Human review required; no infrastructure operation executed.","ai":ai}
    # serialize revision assignment on PostgreSQL; unique constraint protects SQLite concurrency.
    i=db.scalar(select(Incident).where(Incident.id==iid,Incident.project_id==p).with_for_update())
    if not i: raise HTTPException(404,"Incident not found")
    version=(db.scalar(select(func.max(Report.version)).where(Report.incident_id==iid)) or 0)+1
    r=Report(incident_id=iid,version=version,body=report); db.add(r)
    db.add(Action(incident_id=iid,suggestion=report["recovery_suggestions"][0]))
    if i.status=="open": i.status="investigating"
    audit(db,u,"incident.investigate",p)
    try: db.commit()
    except IntegrityError: db.rollback(); raise HTTPException(409,"Concurrent report creation; retry")
    return report_out(r)
@app.patch(P+"/projects/{p}/incidents/{iid}/actions/{aid}")
def decide(p:str,iid:str,aid:str,body:DecisionInput,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p,{"admin","devops"}); project_incident(db,p,iid)
    action=db.scalar(select(Action).where(Action.incident_id==iid,Action.id==aid).with_for_update())
    if not action: raise HTTPException(404,"Action not found")
    if action.status!="pending": raise HTTPException(409,"Decision already recorded")
    action.status=body.status; action.decided_by=u.id; audit(db,u,"recovery."+body.status,p); db.commit()
    return action_out(action)

@app.get(P+"/projects/{p}/chat")
def chat_history(p:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p)
    rows=db.scalars(select(Chat).where(Chat.project_id==p,Chat.user_id==u.id).order_by(Chat.created_at.desc()).limit(30)).all()
    return [{"question":x.question,"answer":x.answer,"evidence_ids":x.evidence_ids,"created_at":iso(x.created_at)} for x in reversed(rows)]
@app.post(P+"/projects/{p}/chat",status_code=201)
def chat(p:str,body:Question,request:Request,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p); throttle(request,"chat",8,60)
    terms=set(body.question.lower().split())
    candidates=evidence_rows(db,p)
    candidates=sorted(candidates,key=lambda e:sum(t in (e.title+" "+str(e.payload)[:3000]).lower() for t in terms if len(t)>3),reverse=True)[:5]
    evidence=[evidence_out(e) for e in candidates]
    ids=[e.id for e in candidates]
    db.commit()
    response=ask_model(body.question,evidence)
    db.add(Chat(project_id=p,user_id=u.id,question=redact(body.question),answer=response["answer"],evidence_ids=ids))
    audit(db,u,"chat.ask",p); db.commit()
    return {**response,"evidence_ids":ids}
@app.get(P+"/projects/{p}/analytics")
def analytics(p:str,u:User=Depends(current_user),db:Session=Depends(get_db)):
    require_project(db,u,p)
    items=db.scalars(select(Incident).where(Incident.project_id==p)).all()
    evidence=evidence_rows(db,p)
    severity={k:sum(x.severity==k for x in items) for k in ("low","medium","high","critical")}
    trend={}
    for x in items:
        day=x.created_at.date().isoformat(); trend[day]=trend.get(day,0)+1
    durations=[(i.resolved_at-i.created_at).total_seconds()/60 for i in items if i.resolved_at]
    # Latest snapshot per source avoids duplicate counts across repeated refreshes.
    latest=next((e for e in evidence if e.kind=="github"),None)
    runs=latest.payload.get("runs",latest.payload.get("data",{}).get("runs",[])) if latest else []
    runs=[r for r in runs if isinstance(r,dict)] if isinstance(runs,list) else []
    completed=[r for r in runs if r.get("conclusion") in ("success","failure")]
    docker=next((e for e in evidence if e.kind=="docker"),None)
    containers=docker.payload.get("data",{}).get("containers",[]) if docker else []
    containers=[r for r in containers if isinstance(r,dict)] if isinstance(containers,list) else []
    return {"total":len(items),"open":sum(i.status!="resolved" for i in items),"resolved":sum(i.status=="resolved" for i in items),
       "critical":severity["critical"],"severity":severity,"trend":[{"date":k,"count":v} for k,v in sorted(trend.items())[-30:]],
       "mttr_minutes":round(sum(durations)/len(durations),1) if durations else None,
       "critical_log_lines_recent":sum(e.payload.get("counts",{}).get("CRITICAL",0) for e in evidence if e.kind in ("logs","debug")),
       "recent_evidence_count":len(evidence),"build_success_rate":round(100*sum(r["conclusion"]=="success" for r in completed)/len(completed),1) if completed else None,
       "latest_workflows":runs[:5],"containers":containers[:20],"note":"Incident totals include all records. Evidence totals use latest 100 records; integration metrics use latest snapshot."}
@app.get(P+"/activity")
def activity(u:User=Depends(current_user),db:Session=Depends(get_db)):
    return [{"action":a.action,"project_id":a.project_id,"created_at":iso(a.created_at)} for a in db.scalars(select(Audit).where(Audit.user_id==u.id).order_by(Audit.created_at.desc()).limit(100)).all()]
