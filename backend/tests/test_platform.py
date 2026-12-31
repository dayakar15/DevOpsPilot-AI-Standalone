import uuid
import pytest
from app.security import limits

@pytest.fixture(autouse=True)
def reset_rate_limits():
    limits.clear()

from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.db import SessionLocal
from app.models import User
from app.analysis import analyze_code,parse_logs,redact

def make_account(c):
    email=f"{uuid.uuid4().hex}@example.test"
    payload={"email":email,"password":"Only-for-test!123","full_name":"Test Engineer"}
    r=c.post("/api/v1/auth/register",json=payload)
    assert r.status_code==201, r.text
    return {"Authorization":"Bearer "+r.json()["access_token"]},payload
def create_project(c,h):
    r=c.post("/api/v1/projects",headers=h,json={"name":"Order API","description":"test"})
    assert r.status_code==201,r.text
    return "/api/v1/projects/"+r.json()["id"]
def test_health():
    with TestClient(app) as c:
        assert c.get("/api/v1/health").status_code==200
        assert c.get("/api/v1/health/database").json()["connection"]=="available"
        assert c.get("/api/v1/projects").status_code==401
def test_auth_hash_and_duplicate():
    with TestClient(app) as c:
        h,p=make_account(c)
        assert c.get("/api/v1/auth/me",headers=h).json()["email"]==p["email"]
        assert c.post("/api/v1/auth/login",json={"email":p["email"],"password":p["password"]}).status_code==200
        assert c.post("/api/v1/auth/login",json={"email":p["email"],"password":"incorrect password"}).status_code==401
        assert c.post("/api/v1/auth/register",json=p).status_code==409
        with SessionLocal() as db:
            u=db.scalar(select(User).where(User.email==p["email"]))
            assert u.password_hash.startswith("$argon2id$") and p["password"] not in u.password_hash
def test_log_patterns_and_redaction():
    value="2026-12-30 10:00:00 ERROR order db connection refused\nERROR order db connection refused\nWARNING password=secret123\nINFO ok"
    result=parse_logs(value)
    assert result["counts"]["ERROR"]==2 and result["counts"]["WARNING"]==1
    assert "secret123" not in result["excerpt"]
    assert result["patterns"][0]["count"]==2
    assert redact("token=abc123").endswith("[REDACTED]")
def test_code_does_not_execute():
    result=analyze_code("def test(items=[]):\n return 5 / 0")
    assert len(result["findings"])==2
    assert "Syntax error" in analyze_code("def x(")["findings"][0]["message"]
def test_isolation_and_roles():
    with TestClient(app) as c:
        admin,_=make_account(c); outsider,payload=make_account(c)
        path=create_project(c,admin)
        assert c.get(path+"/evidence",headers=outsider).status_code==404
        r=c.post(path+"/members",headers=admin,json={"email":payload["email"],"role":"developer"})
        assert r.status_code==201,r.text
        assert c.get(path+"/evidence",headers=outsider).status_code==200
        assert c.post(path+"/snapshots",headers=outsider,json={"title":"x","kind":"docker","payload":{"containers":[]}}).status_code==403
        assert c.get(path+"/members",headers=outsider).status_code==403
def test_full_investigation_and_analytics():
    with TestClient(app) as c:
        h,_=make_account(c); path=create_project(c,h)
        r=c.post(path+"/analyze/logs",headers=h,json={"title":"demo log","text":"ERROR database connection refused\nCRITICAL service failed"})
        assert r.status_code==201,r.text; evidence=r.json()
        r=c.post(path+"/incidents",headers=h,json={"title":"Order failure","service":"Order API","severity":"high","evidence_ids":[evidence["id"]]})
        assert r.status_code==201,r.text; incident=path+"/incidents/"+r.json()["id"]
        for version in [1,2]:
            r=c.post(incident+"/investigate",headers=h,json={"ai":False})
            assert r.status_code==201,r.text
            assert r.json()["version"]==version
            assert r.json()["body"]["evidence"][0]["id"]==evidence["id"]
        reports=c.get(incident+"/reports",headers=h).json()
        assert [r["version"] for r in reports["reports"]]==[2,1]
        aid=reports["actions"][0]["id"]
        assert c.patch(incident+"/actions/"+aid,headers=h,json={"status":"approved"}).json()["status"]=="approved"
        assert c.patch(incident+"/actions/"+aid,headers=h,json={"status":"rejected"}).status_code==409
        assert c.patch(incident,headers=h,json={"status":"resolved"}).status_code==200
        a=c.get(path+"/analytics",headers=h).json()
        assert a["total"]==1 and a["resolved"]==1 and a["open"]==0
        assert a["critical_log_lines_recent"]==1
        assert a["build_success_rate"] is None
def test_external_evidence_reference_rejected():
    with TestClient(app) as c:
        h,_=make_account(c); a=create_project(c,h); b=create_project(c,h)
        e=c.post(a+"/analyze/logs",headers=h,json={"title":"x","text":"ERROR demo"}).json()
        assert c.post(b+"/incidents",headers=h,json={"title":"x","service":"x","evidence_ids":[e["id"]]}).status_code==404
def test_snapshot_metrics():
    with TestClient(app) as c:
        h,_=make_account(c)
        path=create_project(c,h)
        assert c.post(path+"/snapshots",headers=h,json={"kind":"github","title":"x","payload":{"runs":[{"name":"build","conclusion":"success"},{"name":"test","conclusion":"failure"}]}}).status_code==201
        assert c.post(path+"/snapshots",headers=h,json={"kind":"docker","title":"x","payload":{"containers":[{"name":"demo","status":"running"}]}}).status_code==201
        assert c.post(path+"/snapshots",headers=h,json={"kind":"docker","title":"bad","payload":{"containers":5}}).status_code==422
        data=c.get(path+"/analytics",headers=h).json()
        assert data["build_success_rate"]==50.0 and data["containers"][0]["name"]=="demo"
def test_ai_fallback():
    from app.analysis import ask_model
    import httpx
    with patch("app.analysis.httpx.post",side_effect=httpx.ConnectError("test offline")):
        assert ask_model("why?",[])["mode"]=="rules_only"
def test_ai_success_mocked():
    from app.analysis import ask_model
    import httpx
    response=httpx.Response(200,json={"message":{"content":"Investigate the evidence."}},request=httpx.Request("POST","http://localhost"))
    with patch("app.analysis.httpx.post",return_value=response):
        assert ask_model("why?",[])["mode"]=="ollama"
def test_github_query_mocked():
    from app.integrations import github_runs
    from unittest.mock import MagicMock
    result=MagicMock();result.status_code=200;result.json.return_value={"workflow_runs":[{"id":1,"name":"Build","conclusion":"success"}]}
    with patch("app.integrations.httpx.Client") as mock:
        mock.return_value.__enter__.return_value.get.return_value=result
        assert github_runs("example/repo")["runs"][0]["id"]==1
