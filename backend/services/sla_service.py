from datetime import datetime
try:
    from backend.utils.json_store import load
except ModuleNotFoundError:
    from utils.json_store import load


def parse(value):
    return datetime.fromisoformat(value)


def evaluate_incident(incident, now=None):
    now = now or datetime.now().astimezone()
    response_deadline = parse(incident["responseDeadline"])
    resolution_deadline = parse(incident["resolutionDeadline"])
    resolved = incident["status"] in {"Resolved", "Closed"}
    response_met = not resolved and now <= response_deadline
    if resolved:
        response_met = now <= response_deadline
    resolution_met = not resolved or now <= resolution_deadline
    response_remaining = int((response_deadline - now).total_seconds() / 60)
    resolution_remaining = int((resolution_deadline - now).total_seconds() / 60)
    breached = now > response_deadline or now > resolution_deadline
    if incident["status"] == "Resolved":
        breached = False
    at_risk = (0 < resolution_remaining <= 120) or (0 < response_remaining <= 30)
    return {
        **incident,
        "responseRemainingMinutes": response_remaining,
        "resolutionRemainingMinutes": resolution_remaining,
        "responseBreached": response_remaining < 0,
        "resolutionBreached": resolution_remaining < 0,
        "breached": breached,
        "atRisk": at_risk and not breached,
        "riskLevel": "Critical" if breached else ("High" if at_risk else "Normal")
    }


def sla_summary(incidents):
    evaluated = [evaluate_incident(item) for item in incidents]
    resolved = [item for item in evaluated if item["status"] in {"Resolved", "Closed"}]
    compliance = round(sum(1 for item in resolved if not item["breached"]) / len(resolved) * 100, 1) if resolved else 100.0
    return {"compliancePercent": compliance, "breached": sum(item["breached"] for item in evaluated), "atRisk": sum(item["atRisk"] for item in evaluated)}
