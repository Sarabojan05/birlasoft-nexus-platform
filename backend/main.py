import os
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

try:
    from backend.services.sla_service import evaluate_incident, sla_summary
    from backend.services.ai_service import generate, safe_json_object
    from backend.utils.json_store import load, save
except ModuleNotFoundError:
    from services.sla_service import evaluate_incident, sla_summary
    from services.ai_service import generate, safe_json_object
    from utils.json_store import load, save

app = FastAPI(title="NEXUS AI", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

class IncidentInput(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    customerName: str = Field(min_length=2, max_length=120)
    application: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=10, max_length=3000)
    impact: str
    urgency: str
    priority: str

class AssistantInput(BaseModel):
    customerId: str
    role: str = "customer"
    question: str = Field(min_length=3, max_length=1000)

class ReportInput(BaseModel):
    period: str = Field(pattern="^(daily|weekly)$")

@app.get("/api/dashboard")
def dashboard():
    incidents = load("incidents")
    open_statuses = {"Open", "Investigating", "Monitoring"}
    metrics = {
        "total": len(incidents),
        "open": sum(i["status"] in open_statuses for i in incidents),
        "critical": sum(i["priority"] == "P1" for i in incidents),
        "resolved": sum(i["status"] in {"Resolved", "Closed"} for i in incidents),
        "highRisk": sum(evaluate_incident(i)["riskLevel"] in {"High", "Critical"} for i in incidents)
    }
    sla = sla_summary(incidents)
    priorities = {p: sum(i["priority"] == p for i in incidents) for p in ["P1", "P2", "P3", "P4"]}
    return {"metrics": {**metrics, "slaCompliance": sla["compliancePercent"]}, "sla": sla, "priorities": priorities,
            "recent": sorted(incidents, key=lambda i: i["createdAt"], reverse=True)[:6]}

@app.get("/api/incidents")
def incidents(priority: str | None = None, status: str | None = None):
    items = load("incidents")
    if priority:
        items = [i for i in items if i["priority"] == priority]
    if status:
        items = [i for i in items if i["status"] == status]
    return {"items": [evaluate_incident(i) for i in items], "count": len(items)}

@app.post("/api/incidents/analyze")
async def analyze_incident(payload: IncidentInput):
    prompt = f'''Analyze this IT service incident and return strict JSON with keys: category, severity, rootCause, technicalExplanation, troubleshootingSteps, customerExplanation, nextAction.\nIncident title: {payload.title}\nCustomer: {payload.customerName}\nApplication: {payload.application}\nDescription: {payload.description}\nImpact: {payload.impact}\nUrgency: {payload.urgency}\nPriority: {payload.priority}\ntroubleshootingSteps must be an array of strings.'''
    text, source = await generate(prompt)
    if source == "gemini" and text:
        parsed = safe_json_object(text)
        if parsed:
            return {"source": "gemini", "analysis": parsed}
        return {"source": "gemini", "analysis": {"rawResponse": text}, "warning": "Gemini returned text that could not be parsed as structured JSON."}
    if source == "missing_api_key":
        return {"source": "demo_fallback", "analysis": {
            "category": "Needs assessment",
            "severity": payload.priority,
            "rootCause": "Unable to determine without Gemini; validate recent changes and dependencies.",
            "technicalExplanation": "This is a clearly labeled demo result because no Gemini API key is configured.",
            "troubleshootingSteps": ["Verify service availability", "Check application and infrastructure logs", "Review recent deployments", "Confirm downstream dependencies", "Escalate if impact persists"],
            "customerExplanation": "Our team is investigating the reported issue and has gathered enough context to begin a structured troubleshooting process.",
            "nextAction": "Assign to the appropriate technical resolver and establish an update cadence."
        }}
    raise HTTPException(status_code=502, detail="Gemini analysis is temporarily unavailable.")

@app.post("/api/incidents")
def create_incident(payload: IncidentInput):
    customers = load("customers")
    customer = next((item for item in customers if item["name"] == payload.customerName), None)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    policies = load("sla_policies")
    policy = next((item for item in policies if item["priority"] == payload.priority), None)
    if not policy:
        raise HTTPException(status_code=400, detail="Invalid priority")

    incidents = load("incidents")
    numeric_ids = [int(item["id"].split("-")[-1]) for item in incidents if item["id"].startswith("INC-")]
    incident_id = f"INC-{max(numeric_ids, default=1000) + 1}"
    created_at = datetime.now().astimezone()

    incident = {
        "id": incident_id,
        "title": payload.title,
        "customerId": customer["id"],
        "customer": customer["name"],
        "application": payload.application,
        "priority": payload.priority,
        "status": "Open",
        "impact": payload.impact,
        "urgency": payload.urgency,
        "createdAt": created_at.isoformat(timespec="seconds"),
        "responseDeadline": (created_at + timedelta(minutes=policy["responseMinutes"])).isoformat(timespec="seconds"),
        "resolutionDeadline": (created_at + timedelta(minutes=policy["resolutionMinutes"])).isoformat(timespec="seconds"),
        "category": "Submitted",
        "description": payload.description,
    }
    incidents.append(incident)
    save("incidents", incidents)
    return {"created": True, "incident": evaluate_incident(incident)}

@app.get("/api/sla")
def sla():
    incidents = load("incidents")
    return {"summary": sla_summary(incidents), "incidents": [evaluate_incident(i) for i in incidents], "policies": load("sla_policies")}

@app.get("/api/health")
def health(application: str | None = None):
    rows = load("monitoring")
    if application:
        rows = [r for r in rows if r["application"] == application]
    latest = {}
    for row in rows:
        latest[row["application"]] = row if row["application"] not in latest or row["timestamp"] > latest[row["application"]]["timestamp"] else latest[row["application"]]
    return {"demoData": True, "latest": list(latest.values()), "history": rows, "applications": sorted(set(r["application"] for r in load("monitoring")))}

@app.post("/api/assistant")
async def assistant(payload: AssistantInput):
    customer = next((c for c in load("customers") if c["id"] == payload.customerId), None)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    incidents = [i for i in load("incidents") if i["customerId"] == payload.customerId]
    health = [r for r in load("monitoring") if r["application"] in customer["applicationIds"] or r["application"] in {"Core Banking API", "Patient Portal", "Payments Gateway"}]
    sla = {"summary": sla_summary(incidents), "openIncidents": len([i for i in incidents if i["status"] != "Resolved"])}
    context = {"customer": customer, "incidents": incidents, "sla": sla, "health": health}
    prompt = f'''You are a customer support assistant. Answer only from this JSON context. Do not invent facts or mention other customers. Be concise and customer-friendly. Context: {context}. Question: {payload.question}'''
    text, source = await generate(prompt)
    if source == "gemini" and text:
        return {"source": "gemini", "answer": text}
    return {"source": "demo_fallback", "answer": "This demo response is based on the supplied customer data. " + (f"There are {sla['openIncidents']} open or investigating incidents and SLA compliance is {sla['summary']['compliancePercent']}%." if incidents else "No incidents are recorded for this customer.")}

@app.post("/api/reports")
async def reports(payload: ReportInput):
    incidents = load("incidents")
    if payload.period == "daily":
        period_incidents = [i for i in incidents if i["createdAt"][:10] == "2026-12-20"]
    else:
        period_incidents = incidents
    resolved = sum(i["status"] in {"Resolved", "Closed"} for i in period_incidents)
    pending = len(period_incidents) - resolved
    categories = {}
    for i in period_incidents:
        categories[i["category"]] = categories.get(i["category"], 0) + 1
    metrics = {"total": len(period_incidents), "resolved": resolved, "pending": pending,
               "critical": sum(i["priority"] == "P1" for i in period_incidents),
               "sla": sla_summary(incidents), "topRecurringIssues": sorted(categories.items(), key=lambda x: x[1], reverse=True)[:5]}
    prompt = f'''Create concise executive recommendations in JSON with keys executiveSummary and recommendations (array). Use only these calculated metrics: {metrics}.'''
    text, source = await generate(prompt)
    commentary = safe_json_object(text) if text else None
    if source != "gemini" or not commentary:
        commentary = {"executiveSummary": "Calculated metrics are available; Gemini commentary was not generated.", "recommendations": ["Review P1 incidents first", "Track resolution deadlines", "Investigate recurring performance patterns"]}
        source = "demo_fallback"
    report = {"id": f"RPT-{datetime.now().strftime('%Y%m%d%H%M%S')}", "period": payload.period, "generatedAt": datetime.now().isoformat(), "calculatedMetrics": metrics, "aiCommentary": commentary, "commentarySource": source}
    return report

frontend = Path(__file__).resolve().parents[1] / "frontend"
if frontend.exists():
    app.mount("/", StaticFiles(directory=str(frontend), html=True), name="frontend")
