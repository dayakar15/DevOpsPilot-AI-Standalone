from typing import Literal
from pydantic import BaseModel, Field

class Account(BaseModel):
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=10,max_length=128)
class Register(Account):
    full_name: str = Field(min_length=1,max_length=120)
class ProjectInput(BaseModel):
    name: str = Field(min_length=1,max_length=150)
    description: str = Field(default="",max_length=2000)
class MemberInput(BaseModel):
    email: str = Field(max_length=254)
    role: Literal["admin","devops","developer"]="developer"
class AnalyzeInput(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    text: str = Field(min_length=1,max_length=250000)
    ai: bool = False
class SnapshotInput(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    kind: Literal["docker","aws","github"]
    payload: dict
class GithubInput(BaseModel):
    repository: str = Field(max_length=201)
class IncidentInput(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    service: str = Field(min_length=1,max_length=150)
    severity: Literal["low","medium","high","critical"]="medium"
    evidence_ids: list[str] = Field(default_factory=list,max_length=20)
class IncidentUpdate(BaseModel):
    status: Literal["open","investigating","resolved"]
class InvestigateInput(BaseModel):
    ai: bool = False
class DecisionInput(BaseModel):
    status: Literal["approved","rejected"]
class Question(BaseModel):
    question: str = Field(min_length=1,max_length=4000)
