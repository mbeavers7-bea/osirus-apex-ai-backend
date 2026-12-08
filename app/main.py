import os
import secrets
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from openai import OpenAI
from pydantic import BaseModel, Field

app = FastAPI(title="OSIRUS APEX AI", version="0.1.1")

class EngineeringRequest(BaseModel):
    project: str = Field(default="OSIRUS GT", max_length=120)
    task: str = Field(min_length=10, max_length=12000)
    systems: list[Literal["vehicle", "battery_graphene", "propulsion", "mechanical_chassis", "electrical_controls", "software_embedded", "materials_manufacturing", "safety_validation", "aerospace_evtol", "research_knowledge"]] = Field(default_factory=lambda: ["research_knowledge"])

class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=500)

class EngineeringResponse(BaseModel):
    project: str
    assigned_specialists: list[str]
    status: str
    analysis: str
    approval_notice: str


SESSION_COOKIE = "osirus_apex_session"
SESSION_MAX_AGE = 43200

def _session_signature(payload: str, secret: str) -> str:
    import hmac
    import hashlib
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()

def _valid_session(cookie: str | None) -> bool:
    secret = os.getenv("SESSION_SECRET")
    if not secret or not cookie:
        return False
    try:
        timestamp, nonce, signature = cookie.split(".", 2)
        issued = int(timestamp)
        now = int(__import__("time").time())
        if issued > now or now - issued > SESSION_MAX_AGE:
            return False
        payload = timestamp + "." + nonce
        return secrets.compare_digest(signature, _session_signature(payload, secret))
    except (ValueError, TypeError):
        return False

def authorize(request: Request, authorization: str | None = Header(default=None)):
    expected = os.getenv("APEX_API_TOKEN")
    scheme, _, token = (authorization or "").partition(" ")
    bearer_ok = bool(expected and scheme.lower() == "bearer" and secrets.compare_digest(token, expected))
    if bearer_ok or _valid_session(request.cookies.get(SESSION_COOKIE)):
        return
    if not expected:
        raise HTTPException(status_code=503, detail="API authentication is not configured")
    raise HTTPException(status_code=401, detail="Unauthorized")

@app.post("/auth/login")
def login(data: LoginRequest, response: Response):
    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD")
    secret = os.getenv("SESSION_SECRET")
    if not password or not secret:
        raise HTTPException(status_code=503, detail="Administrator login is not configured")
    if not secrets.compare_digest(data.username, username) or not secrets.compare_digest(data.password, password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    timestamp = str(int(__import__("time").time()))
    payload = timestamp + "." + secrets.token_urlsafe(24)
    cookie = payload + "." + _session_signature(payload, secret)
    response.set_cookie(key=SESSION_COOKIE, value=cookie, max_age=SESSION_MAX_AGE, httponly=True, secure=True, samesite="strict", path="/")
    return {"status": "authenticated", "expires_in_seconds": SESSION_MAX_AGE}

@app.get("/auth/status")
def auth_status(request: Request):
    return {"authenticated": _valid_session(request.cookies.get(SESSION_COOKIE))}

@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(key=SESSION_COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return {"status": "logged_out"}


@app.get("/health")
def health():
    return {"status": "ok", "service": "OSIRUS APEX AI", "version": "0.1.1"}


@app.get("/console", response_class=HTMLResponse)
def console():
    return HTMLResponse(r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OSIRUS APEX AI — Engineering Console</title>
<style>
:root{color-scheme:dark;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#0b0d12;color:#f4f5f7}
body{margin:0;padding:20px}.wrap{max-width:760px;margin:0 auto}.brand{color:#d6b66b;letter-spacing:.12em;font-size:.8rem;font-weight:700}
h1{font-size:1.7rem;margin:.4rem 0}.sub{color:#aeb5c2;margin-bottom:22px}
.panel{background:#151a23;border:1px solid #303847;border-radius:14px;padding:18px;margin:14px 0}
label{display:block;font-weight:650;margin:12px 0 6px}input,textarea{box-sizing:border-box;width:100%;border:1px solid #465164;border-radius:8px;background:#0e1219;color:#fff;padding:12px;font:inherit}
textarea{min-height:130px;resize:vertical}.hint{font-size:.85rem;color:#aeb5c2}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}.check{display:flex;gap:8px;align-items:center;font-weight:400;margin:4px 0}.check input{width:auto}
button{width:100%;border:0;border-radius:9px;padding:14px;background:#d6b66b;color:#111;font-weight:800;font-size:1rem;margin-top:16px}
button:disabled{opacity:.55}.status{white-space:pre-wrap;overflow-wrap:anywhere;background:#0e1219;border-radius:8px;padding:14px;min-height:50px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit}.warning{color:#e8c978}
@media(max-width:520px){body{padding:12px}.grid{grid-template-columns:1fr}}
</style>
</head>
<body><main class="wrap">
<div class="brand">OSIRUS AUTOMOTIVE &amp; AEROSPACE</div>
<h1>APEX AI Engineering Console</h1>
<p class="sub">Submit one structured engineering request directly to this OSIRUS server.</p>
<section class="panel">
<div id="loginPanel"><label for="username">Administrator username</label>
<input id="username" autocomplete="username" value="admin">
<label for="password">Administrator password</label>
<input id="password" type="password" autocomplete="current-password" placeholder="Enter your OSIRUS administrator password">
<button id="login" type="button">SECURE LOGIN</button></div>
<p id="sessionInfo" class="hint">Sign in to start a secure 12-hour session.</p>
<button id="logout" type="button" style="display:none;background:#465164;color:#fff">LOG OUT</button>
<label for="project">Project</label>
<input id="project" value="OSIRUS GT" maxlength="120">
<label for="task">Engineering task</label>
<textarea id="task">Analyze preliminary engineering requirements for the OSIRUS GT electric vehicle.</textarea>
<label>Engineering systems</label>
<div class="grid">
<label class="check"><input type="checkbox" value="vehicle" checked> Vehicle</label>
<label class="check"><input type="checkbox" value="battery_graphene"> Graphene battery</label>
<label class="check"><input type="checkbox" value="propulsion"> Propulsion</label>
<label class="check"><input type="checkbox" value="mechanical_chassis"> Mechanical chassis</label>
<label class="check"><input type="checkbox" value="electrical_controls"> Electrical controls</label>
<label class="check"><input type="checkbox" value="software_embedded"> Embedded software</label>
<label class="check"><input type="checkbox" value="materials_manufacturing"> Materials &amp; manufacturing</label>
<label class="check"><input type="checkbox" value="safety_validation"> Safety &amp; validation</label>
<label class="check"><input type="checkbox" value="aerospace_evtol"> Aerospace / eVTOL</label>
<label class="check"><input type="checkbox" value="research_knowledge"> Research knowledge</label>
</div>
<button id="run" type="button">RUN ENGINEERING ANALYSIS</button>
</section>
<section class="panel">
<div id="status" class="status" role="status">Ready. Enter your APEX API token and run the test.</div>
<div id="result"></div>
</section>
<p class="hint warning">Outputs are preliminary research assistance, not released engineering designs. Qualified human review is mandatory for safety-critical decisions.</p>
</main>
<script>
const runButton=document.getElementById("run");
const loginPanel=document.getElementById("loginPanel");
const sessionInfo=document.getElementById("sessionInfo");
const logoutButton=document.getElementById("logout");
async function refreshSession(){
 const r=await fetch("/auth/status",{credentials:"same-origin"});
 const d=await r.json();
 loginPanel.style.display=d.authenticated?"none":"block";
 logoutButton.style.display=d.authenticated?"block":"none";
 sessionInfo.textContent=d.authenticated?"Administrator session active.":"Sign in to start a secure 12-hour session."; 
 runButton.disabled=!d.authenticated;
}
document.getElementById("login").addEventListener("click",async()=>{
 const status=document.getElementById("status"); status.textContent="Signing in securely…";
 try{
  const r=await fetch("/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},credentials:"same-origin",body:JSON.stringify({username:document.getElementById("username").value,password:document.getElementById("password").value})});
  const d=await r.json();
  if(!r.ok){status.textContent="Login failed: "+(d.detail||r.status);return;}
  document.getElementById("password").value=""; status.textContent="Login successful."; await refreshSession();
 }catch(e){status.textContent="Login connection error: "+e.message;}
});
logoutButton.addEventListener("click",async()=>{
 await fetch("/auth/logout",{method:"POST",credentials:"same-origin"}); await refreshSession();
 document.getElementById("status").textContent="You are logged out.";
});
refreshSession();
runButton.addEventListener("click",async()=>{
 const project=document.getElementById("project").value.trim();
 const task=document.getElementById("task").value.trim();
 const systems=[...document.querySelectorAll('input[type="checkbox"]:checked')].map(x=>x.value);
 const status=document.getElementById("status");
 const resultBox=document.getElementById("result");
 resultBox.replaceChildren();
 if(task.length<10){status.textContent="Task must contain at least 10 characters.";return;}
 if(!systems.length){status.textContent="Select at least one engineering system.";return;}
 runButton.disabled=true;status.textContent="Sending one JSON request to OSIRUS APEX AI…";
 try{
  const payload={project:project||"OSIRUS GT",task,systems};
  const response=await fetch("/api/engineering/analyze",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(payload)});
  const data=await response.json();
  status.textContent="HTTP "+response.status+(response.ok?" — Request completed":" — Request failed");
  const pre=document.createElement("pre");pre.textContent=JSON.stringify(data,null,2);resultBox.appendChild(pre);
 }catch(error){status.textContent="Connection error: "+error.message;}
 finally{runButton.disabled=false;}
});
</script>
</body></html>""")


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
