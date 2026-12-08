import os
import secrets
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException
from openai import OpenAI
from pydantic import BaseModel, Field

app = FastAPI(title="OSIRUS APEX AI", version="0.1.0")

class EngineeringRequest(BaseModel):
    project: str = Field(default="OSIRUS GT", max_length=120)
    task: str = Field(min_length=10, max_length=12000)
    systems: list[Literal["vehicle", "battery_graphene", "propulsion", "mechanical_chassis", "electrical_controls", "software_embedded", "materials_manufacturing", "safety_validation", "aerospace_evtol", "research_knowledge"]] = Field(default_factory=lambda: ["research_knowledge"])

class EngineeringResponse(BaseModel):
    project: str
    assigned_specialists: list[str]
    status: str
    analysis: str
    approval_notice: str


def authorize(authorization: str | None = Header(default=None)):
    expected = os.getenv("APEX_API_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail="API authentication is not configured")
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not secrets.compare_digest(token, expected):
        raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/health")
def health():
    return {"status": "ok", "service": "OSIRUS APEX AI", "version": "0.1.0"}

@app.post("/api/engineering/analyze", response_model=EngineeringResponse, dependencies=[Depends(authorize)])
def analyze(request: EngineeringRequest):
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    if not api_key or not model:
        raise HTTPException(status_code=503, detail="OpenAI server configuration is incomplete")
    client = OpenAI(api_key=api_key)
    specialists = ", ".join(request.systems)
    instructions = (
        "You are OSIRUS APEX AI, an engineering intelligence coordinator. "
        "Produce a structured preliminary engineering analysis. Separate verified facts, "
        "assumptions, unknowns, and recommendations. Never invent test results, performance, "
        "certification, supplier data, or compliance status. Treat graphene as a material, "
        "not an energy source. Water is not a fuel; electrolysis requires external energy. "
        "Distinguish hydrogen fuel cells from hydrogen combustion. Identify hazards, required "
        "verification, and applicable expert review. Do not provide instructions for hazardous "
        "high-voltage, hydrogen, or flight testing. All safety-critical design and release "
        "decisions require qualified human approval."
    )
    try:
        result = client.responses.create(
            model=model,
            instructions=instructions,
            input=f"Project: {request.project}\nAssigned specialist roles: {specialists}\nEngineering task: {request.task}\n\nReturn: executive summary; requirements and assumptions; system considerations; evidence needed; hazards and mitigations; validation plan; unresolved questions; human approval gates.",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"AI provider request failed: {type(exc).__name__}") from exc
    return EngineeringResponse(
        project=request.project,
        assigned_specialists=request.systems,
        status="preliminary_analysis_requires_review",
        analysis=result.output_text,
        approval_notice="Not a released engineering design. Qualified human review is mandatory before procurement, fabrication, testing, manufacturing, or flight activity.",
    )
