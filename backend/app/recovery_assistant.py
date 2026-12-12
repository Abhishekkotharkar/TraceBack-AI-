"""Evidence-bound recovery assistant with an optional local intent classifier."""
import json
from datetime import datetime, timezone

import httpx

from .config import settings

INTENTS = {
    "latest_status", "last_location", "history", "accuracy",
    "offline_help", "official_help", "safe_recovery", "suspected_person", "general",
}


def rule_intent(question: str) -> str:
    text = question.casefold()
    if any(term in text for term in ("thief", "who took", "who stole", "identify", "suspect", "face", "cctv")):
        return "suspected_person"
    if any(term in text for term in ("police", "law enforcement", "ceir", "official report", "authorities")):
        return "official_help"
    if any(term in text for term in ("offline", "not connect", "not online", "no update", "battery saver", "gps off")):
        return "offline_help"
    if any(term in text for term in ("accuracy", "accurate", "radius", "±", "uncertainty")):
        return "accuracy"
    if any(term in text for term in ("history", "movement", "route", "where did", "timeline", "locations")):
        return "history"
    if any(term in text for term in ("where", "last location", "last seen", "location", "find my phone", "phone's location")):
        return "last_location"
    if any(term in text for term in ("what should i do", "next step", "recover", "lost phone", "phone is missing", "stolen phone", "can't find my phone", "cannot find my phone")):
        return "safe_recovery"
    if any(term in text for term in ("status", "battery", "registered", "connection", "device")):
        return "latest_status"
    return "general"


async def classify_intent(question: str, requested: bool) -> tuple[str, str, str | None]:
    fallback = rule_intent(question)
    if not requested:
        return fallback, "rules", None
    if not settings.recovery_assistant_ollama_enabled or not settings.recovery_assistant_ollama_url:
        return fallback, "rules", "Local Ollama is not enabled; deterministic recovery guidance was used."

    # Only the question text is sent to the configured local service. No device,
    # ownership, coordinate, telemetry or authentication data is included.
    prompt = (
        "Classify this recovery question into exactly one intent from this list: "
        "latest_status, last_location, history, accuracy, offline_help, official_help, "
        "safe_recovery, suspected_person, general. Return JSON only as {\"intent\": \"...\"}. "
        "Do not answer the question.\nQuestion: " + question[:800]
    )
    try:
        async with httpx.AsyncClient(timeout=settings.recovery_assistant_ollama_timeout_seconds,
                                     follow_redirects=False) as client:
            response = await client.post(
                f"{settings.recovery_assistant_ollama_url}/api/generate",
                json={"model": settings.recovery_assistant_ollama_model,
                      "prompt": prompt, "format": "json", "stream": False,
                      "options": {"temperature": 0, "num_predict": 40}},
            )
            response.raise_for_status()
            body = response.json()
            parsed = json.loads(body.get("response", ""))
            intent = parsed.get("intent") if isinstance(parsed, dict) else None
            if intent in INTENTS:
                return intent, "local_ollama_intent", None
    except (httpx.HTTPError, ValueError, TypeError, AttributeError, json.JSONDecodeError):
        pass
    return fallback, "rules_fallback", "Local Ollama was unavailable or returned an unsupported intent; deterministic recovery guidance was used."


def _readable_time(value: str | None) -> str:
    if not value:
        return "Not available"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return "Timestamp unavailable"
        return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (ValueError, AttributeError):
        return "Timestamp unavailable"


def create_response(question: str, intent: str, provider: str, provider_note: str | None,
                    context: dict, include_incident_report: bool = False) -> dict:
    device = context["device"]
    location_access = context["location_access"]
    rows = context["locations"]
    history = context["history_summary"]
    latest = rows[0] if rows else None
    telemetry = context["telemetry"]
    as_of = context["as_of"]
    facts = [
        {"label": "Device", "value": f"{device['label']} ({device['platform']})"},
        {"label": "TraceBack status", "value": device["passport_status"]},
        {"label": "Current connection", "value": "Unknown — no live heartbeat is available."},
    ]
    estimates = []
    recommendations = []

    if not location_access["allowed"]:
        facts.append({"label": "Location data", "value": location_access["reason"]})
    elif latest:
        state = "Recent report" if latest["fresh"] else "Last seen"
        facts.extend([
            {"label": "Latest server-saved location", "value": f"{latest['latitude']:.6f}, {latest['longitude']:.6f}" if intent == "last_location" else "A saved point is available on the owner recovery map."},
            {"label": "Location state", "value": state},
            {"label": "Observed on phone", "value": _readable_time(latest["observed_at"])},
            {"label": "Received by server", "value": _readable_time(latest["received_at"])},
            {"label": "Location source", "value": latest["source"] or "Not reported"},
            {"label": "Reported accuracy", "value": f"±{round(latest['accuracy_m'])} m"},
            {"label": "History in retained window", "value": f"{history['count']} saved reports"},
            {"label": "Location permission", "value": "The server has an active grant record; current OS permission may have changed since the last report."},
        ])
        estimates.append({"label": "Accuracy interpretation", "value": f"±{round(latest['accuracy_m'])} m is the phone-reported uncertainty estimate for this observation; it is not a guaranteed boundary."})
    else:
        facts.append({"label": "Latest server-saved location", "value": "No location report is saved on the server."})
        if location_access["allowed"]:
            facts.append({"label": "Location permission", "value": "An active server grant record exists; this does not confirm current OS permission or phone connectivity."})

    if telemetry:
        if telemetry.get("battery_percent") is not None:
            facts.append({"label": "Battery snapshot", "value": f"{telemetry['battery_percent']}% at {_readable_time(telemetry['observed_at'])}"})
        if telemetry.get("charging") is not None:
            facts.append({"label": "Charging snapshot", "value": f"{'Charging' if telemetry['charging'] else 'Not charging'} at {_readable_time(telemetry['observed_at'])}"})
        if telemetry.get("network_type") and telemetry["network_type"] != "unknown":
            facts.append({"label": "Network snapshot", "value": f"{telemetry['network_type']} at {_readable_time(telemetry['observed_at'])}"})
    else:
        facts.append({"label": "Battery and network", "value": "No current-epoch telemetry is available."})

    recovery_cases = context["recovery_cases"]
    if recovery_cases:
        case_counts = {state: sum(1 for item in recovery_cases if item["state"] == state)
                       for state in {item["state"] for item in recovery_cases}}
        case_summary = ", ".join(f"{count} {state}" for state, count in sorted(case_counts.items()))
        facts.append({"label": "Recovery cases", "value": case_summary})
    else:
        facts.append({"label": "Recovery cases", "value": "No current-owner case record is available."})

    label = device["label"]
    if intent == "last_location":
        answer = (f"The latest authorized server report for {label} is marked {('Recent report' if latest['fresh'] else 'Last seen')}, "
                  f"observed {_readable_time(latest['observed_at'])} with reported accuracy ±{round(latest['accuracy_m'])} m. "
                  "It is a saved observation, not a live position.") if latest and location_access["allowed"] else location_access["reason"] if not location_access["allowed"] else "No location report has been saved on the server, so there is no remote point to show."
        recommendations = ["Use the owner recovery map to view the saved point and its uncertainty circle.", "If the point is old, treat it only as the phone's last reported location."] if latest else ["Check that location consent and the app's location permission are active on the enrolled phone, then open the app with network access."]
    elif intent == "history":
        if history["count"] and location_access["allowed"]:
            accuracy_range = ""
            if history["min_accuracy_m"] is not None and history["max_accuracy_m"] is not None:
                accuracy_range = f" Reported accuracy ranged from ±{round(history['min_accuracy_m'])} m to ±{round(history['max_accuracy_m'])} m."
            answer = f"The server has {history['count']} retained location report(s) for {label}, from {_readable_time(history['oldest_observed_at'])} through {_readable_time(history['newest_observed_at'])}.{accuracy_range} These are separate observations, not a continuous route; TraceBack does not infer the path between them."
            recommendations = ["Open Location history to review each observation time and accuracy.", "Use the date range controls to inspect a smaller period."]
        else:
            answer = location_access["reason"] if not location_access["allowed"] else "No server-saved location history is available for this device."
            recommendations = ["A point stored only on the phone is not remotely available."]
    elif intent == "accuracy":
        answer = (f"The latest report has phone-reported accuracy ±{round(latest['accuracy_m'])} m, captured {_readable_time(latest['observed_at'])}. "
                  "This is an uncertainty estimate from that fix, not a guarantee that the phone is inside an exact circle.") if latest and location_access["allowed"] else location_access["reason"] if not location_access["allowed"] else "There is no saved location fix whose accuracy can be explained."
        recommendations = ["Use the accuracy circle as context, and confirm the observation time before acting."] if latest else ["Wait for an authorized location report from the enrolled phone."]
    elif intent == "offline_help":
        answer = (f"TraceBack received a location report at {_readable_time(latest['received_at'])}, but it cannot confirm whether {label} is connected now. No new report can indicate missing connectivity, disabled location, background limits or a closed app; it does not prove the phone is offline.") if latest and location_access["allowed"] else location_access["reason"] if not location_access["allowed"] else "No server report is available, and the phone's current connection is unknown."
        recommendations = ["If you have the phone, check its power, location services, app location permission, battery restrictions and Wi-Fi or mobile data.", "If you do not have the phone, use the last saved report and follow official reporting guidance; TraceBack cannot wake a disconnected phone."]
    elif intent == "official_help":
        answer = "TraceBack can prepare an owner-held evidence summary, but it does not submit a report to police, CEIR, a carrier or an emergency service. Contact the relevant official service directly and follow its current instructions."
        recommendations = ["Download the recovery incident summary and provide it only to the official service handling your report.", "Do not approach or confront a person based on a location estimate."]
    elif intent == "safe_recovery":
        answer = "I can help you organize safe next steps. A saved phone location is approximate evidence about the device at the observation time; it does not identify a person or establish who currently has it. TraceBack cannot dispatch help or submit reports for you."
        recommendations = ["Preserve the last server-saved observation, timestamp and reported accuracy in the owner-held incident summary.", "Contact local police and official device/carrier recovery channels directly, following their current instructions.", "Secure important accounts and contact your carrier through its official support channel if the SIM or number may be at risk.", "Do not confront anyone or visit a location based only on a device marker."]
    elif intent == "suspected_person":
        answer = "TraceBack cannot identify a person, infer who took a phone, perform facial recognition or access CCTV. A device location is not evidence of a person's identity."
        recommendations = ["Preserve the server-saved timestamps and accuracy, and share the incident summary with the appropriate authorities.", "Do not confront anyone based on a device marker."]
    elif intent == "latest_status":
        location_phrase = (f"The last authorized report was {_readable_time(latest['observed_at'])} ({'Recent report' if latest['fresh'] else 'Last seen'}). " if latest and location_access["allowed"] else "Location reporting is not currently available to this assistant. ")
        battery_phrase = (f"The latest reported battery snapshot was {telemetry['battery_percent']}% at {_readable_time(telemetry['observed_at'])}. " if telemetry and telemetry.get("battery_percent") is not None else "Battery status is not reported. ")
        answer = f"{label} is registered to your account with TraceBack status '{device['passport_status']}'. Current connectivity is unknown. {location_phrase}{battery_phrase}"
        recommendations = ["Use the recovery map and check the observation time before treating a point as useful."]
    else:
        answer = f"I can summarize the server-saved status, last location, history and accuracy for {label}, or give offline and official-reporting guidance. I cannot identify a person or cause the phone to report if the app cannot connect."
        recommendations = ["Ask a specific question such as ‘When was the last report?’ or ‘What does the accuracy mean?’"]

    report_location = None
    if latest and location_access["allowed"]:
        report_location = {
            "latitude": latest["latitude"], "longitude": latest["longitude"],
            "accuracy_m": latest["accuracy_m"], "observed_at": latest["observed_at"],
            "received_at": latest["received_at"],
            "state": "recent_report" if latest["fresh"] else "last_seen",
            "source": latest["source"],
        }
    report = None
    if include_incident_report:
        report = {
            "title": "TraceBack AI recovery incident summary",
            "generated_at": as_of,
            "device": {"traceback_device_id": device["id"], "label": device["label"], "platform": device["platform"], "passport_status": device["passport_status"]},
            "latest_server_location": report_location,
            "latest_telemetry": telemetry if location_access["allowed"] else None,
            "retained_report_count": history["count"] if location_access["allowed"] else None,
            "recovery_case_states": [item["state"] for item in recovery_cases],
            "data_basis": "Only current-owner, current-ownership-epoch, consented server records are included.",
            "limitations": ["Location is a saved observation, not live GPS.", "Accuracy is phone-reported uncertainty, not a guarantee.", "The summary has not been submitted to police, CEIR, a carrier or an emergency service."],
        }
    return {
        "question": question,
        "intent": intent,
        "provider_used": provider,
        "provider_note": provider_note,
        "answer": answer,
        "facts": facts,
        "estimates": estimates,
        "recommendations": recommendations,
        "as_of": as_of,
        "incident_report": report,
    }
