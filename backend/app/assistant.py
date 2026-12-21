"""Bounded transit tools and a safe no-provider assistant fallback."""
from __future__ import annotations

import difflib
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from .crowd import estimate_crowd
from .models import Alert, Fare, Route, RouteStop, Stop
from .seed import STOP_TRANSLATIONS

TOOL_SCHEMAS = [
    {"name": "find_stops_near", "description": "Find sample transit stops near a coordinate.", "input_schema": {"type": "object", "properties": {"lat": {"type": "number"}, "lon": {"type": "number"}, "radius_km": {"type": "number"}}, "required": []}},
    {"name": "search_stops", "description": "Search stop names in English, Kannada, Hindi, or common Latin spellings.", "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "plan_journey", "description": "Find direct sample bus options between two stop IDs.", "input_schema": {"type": "object", "properties": {"from_stop": {"type": "integer"}, "to_stop": {"type": "integer"}, "preference": {"type": "string"}}, "required": ["from_stop", "to_stop"]}},
    {"name": "get_departures", "description": "Get scheduled departures for a stop ID.", "input_schema": {"type": "object", "properties": {"stop_id": {"type": "integer"}}, "required": ["stop_id"]}},
    {"name": "get_route", "description": "Get an existing route by ID.", "input_schema": {"type": "object", "properties": {"route_id": {"type": "integer"}}, "required": ["route_id"]}},
    {"name": "calculate_fare", "description": "Calculate a sample fare for a route.", "input_schema": {"type": "object", "properties": {"route_id": {"type": "integer"}, "category": {"type": "string"}, "stages": {"type": "integer"}}, "required": ["route_id"]}},
    {"name": "get_alerts", "description": "Get published transit alerts; an empty list means no alert data is available.", "input_schema": {"type": "object", "properties": {"route_id": {"type": "integer"}}, "required": []}},
    {"name": "predict_eta", "description": "Get an explicitly labelled schedule-based ETA estimate.", "input_schema": {"type": "object", "properties": {"route_id": {"type": "integer"}, "stop_id": {"type": "integer"}}, "required": ["route_id", "stop_id"]}},
    {"name": "get_crowd_level", "description": "Get an estimated (not live) crowd level for a route and stop.", "input_schema": {"type": "object", "properties": {"route_id": {"type": "integer"}, "stop_id": {"type": "integer"}, "hour": {"type": "integer"}}, "required": ["route_id", "stop_id"]}},
]

LATIN_ALIASES = {"vidyanagara": "vidyanagar", "vidya nagara": "vidyanagar", "ksrtc": "ksrtc", "bijapur road": "bijapur"}


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return re.sub(r"[^\w]+", "", value, flags=re.UNICODE)


def search_stops(db: Session, query: str, limit: int = 20) -> list[dict[str, Any]]:
    q = query.strip()
    if not q:
        return []
    normalized = _normalize(LATIN_ALIASES.get(q.casefold(), q))
    stops = db.scalars(select(Stop)).all()
    scored: list[tuple[float, Stop]] = []
    for stop in stops:
        names = [stop.name_en or stop.name, stop.name_kn or "", stop.name_hi or ""]
        names.extend(STOP_TRANSLATIONS.get(stop.name, ()))
        names.extend(("Vidyanagar", "Vidyanagar Bus Stop") if stop.name.casefold() == "vidyanagar" else ())
        candidates = [_normalize(name) for name in names if name]
        score = max((1.0 if normalized in candidate or candidate in normalized else difflib.SequenceMatcher(None, normalized, candidate).ratio() for candidate in candidates), default=0.0)
        if score >= 0.62:
            scored.append((score, stop))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [stop_payload(stop) for _, stop in scored[:limit]]


def stop_payload(stop: Stop) -> dict[str, Any]:
    kn, hi = STOP_TRANSLATIONS.get(stop.name, (stop.name, stop.name))
    return {"id": stop.id, "name": stop.name_en or stop.name, "name_en": stop.name_en or stop.name, "name_kn": stop.name_kn or kn, "name_hi": stop.name_hi or hi, "lat": stop.lat, "lon": stop.lon, "wheelchair_accessible": stop.wheelchair_accessible, "data_source": "sample"}


def _direct_options(db: Session, from_stop: int, to_stop: int, preference: str = "fastest") -> list[dict[str, Any]]:
    start_routes = db.scalars(select(RouteStop).where(RouteStop.stop_id == from_stop)).all()
    end_routes = db.scalars(select(RouteStop).where(RouteStop.stop_id == to_stop)).all()
    options: dict[int, dict[str, Any]] = {}
    for start in start_routes:
        for end in end_routes:
            if start.route_id != end.route_id:
                continue
            route = db.get(Route, start.route_id)
            if route is None:
                continue
            fare = db.scalar(select(Fare).where(Fare.route_id == route.id, Fare.category == "ordinary"))
            count = abs(end.sequence - start.sequence)
            crowd = estimate_crowd(db, route.id, end.sequence, db.get(Stop, to_stop).name, datetime.now().hour)
            localized_route = {"route_name_kn": route.long_name_kn or route.long_name, "route_name_hi": route.long_name_hi or route.long_name}
            options[route.id] = {"route_id": route.id, "route": route.short_name, "route_name": route.long_name_en or route.long_name, **localized_route, "colour": route.colour, "duration_minutes": max(8, count * 8), "fare": round((fare.amount if fare else 10) * max(1, count) / 5, 2), "transfers": 0, "walking_minutes": 4, "crowd_level": crowd["crowd_level"], "crowd_confidence": crowd["crowd_confidence"], "crowd_score": crowd["crowd_score"], "source": "Scheduled", "data_source": "sample"}
    found = list(options.values())
    if preference == "less_crowded":
        found.sort(key=lambda option: (option["crowd_score"], -option["crowd_confidence"], option["duration_minutes"]))
    elif preference == "cheapest":
        found.sort(key=lambda option: (option["fare"], option["duration_minutes"]))
    else:
        found.sort(key=lambda option: (option["duration_minutes"], option["fare"]))
    return found[:4]


def execute_tool(name: str, arguments: dict[str, Any], db: Session) -> dict[str, Any]:
    """Run only an allow-listed, bounded transit lookup; never evaluate model/user code."""
    if name == "search_stops":
        return {"stops": search_stops(db, str(arguments.get("query", ""))[:80])}
    if name == "find_stops_near":
        lat = float(arguments.get("lat", 14.4644)); lon = float(arguments.get("lon", 75.9218)); radius = min(50.0, max(0.1, float(arguments.get("radius_km", 5))))
        from .main import distance_km
        items = [{**stop_payload(stop), "distance_km": round(distance_km(lat, lon, stop.lat, stop.lon), 2)} for stop in db.scalars(select(Stop)).all()]
        return {"stops": sorted((item for item in items if item["distance_km"] <= radius), key=lambda item: item["distance_km"])[:10]}
    if name == "plan_journey":
        origin, destination = int(arguments["from_stop"]), int(arguments["to_stop"])
        if origin == destination or not db.get(Stop, origin) or not db.get(Stop, destination):
            return {"options": [], "status": "no_data"}
        return {"options": _direct_options(db, origin, destination, str(arguments.get("preference", "fastest"))[:24]), "source": "Scheduled sample routes"}
    if name == "get_departures":
        stop_id = int(arguments["stop_id"]); stop = db.get(Stop, stop_id)
        if not stop:
            return {"departures": [], "status": "no_data"}
        now = datetime.now().replace(second=0, microsecond=0)
        items = []
        for row in db.scalars(select(RouteStop).where(RouteStop.stop_id == stop_id)).all():
            route = db.get(Route, row.route_id)
            if route:
                minutes = (route.frequency_minutes - now.minute % route.frequency_minutes) % route.frequency_minutes
                items.append({"route_id": route.id, "route": route.short_name, "scheduled_at": (now + timedelta(minutes=minutes)).strftime("%H:%M"), "status": "Scheduled", "source": "Scheduled sample timetable"})
        return {"stop": stop_payload(stop), "departures": sorted(items, key=lambda item: item["scheduled_at"])}
    if name == "get_route":
        route = db.get(Route, int(arguments["route_id"]))
        if not route:
            return {"route": None, "status": "no_data"}
        rows = db.scalars(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence)).all()
        return {"route": {"id": route.id, "short_name": route.short_name, "name_en": route.long_name_en or route.long_name, "name_kn": route.long_name_kn or route.long_name, "name_hi": route.long_name_hi or route.long_name, "stops": [stop_payload(stop) for row in rows if (stop := db.get(Stop, row.stop_id))], "source": "Scheduled sample route"}}
    if name == "calculate_fare":
        route_id = int(arguments["route_id"]); category = str(arguments.get("category", "ordinary"))[:24]
        fare = db.scalar(select(Fare).where(Fare.route_id == route_id, Fare.category == category))
        if not fare:
            return {"fare": None, "status": "no_data"}
        stages = max(1, min(10, int(arguments.get("stages", 1))))
        return {"route_id": route_id, "amount": round(fare.amount * stages / 2, 2), "currency": "INR", "source": "Sample fare"}
    if name == "get_alerts":
        query = select(Alert).order_by(Alert.created_at.desc()).limit(10)
        if arguments.get("route_id") is not None:
            query = query.where((Alert.route_id == int(arguments["route_id"])) | (Alert.route_id.is_(None)))
        rows = db.scalars(query).all()
        return {"alerts": [{"id": row.id, "name_en": row.name_en, "name_kn": row.name_kn or row.name_en, "name_hi": row.name_hi or row.name_en, "message_en": row.message_en, "message_kn": row.message_kn or row.message_en, "message_hi": row.message_hi or row.message_en, "source": "Published alert"} for row in rows], "status": "ok" if rows else "no_data"}
    if name == "predict_eta":
        route_id, stop_id = int(arguments["route_id"]), int(arguments["stop_id"])
        route = db.get(Route, route_id); row = db.scalar(select(RouteStop).where(RouteStop.route_id == route_id, RouteStop.stop_id == stop_id))
        if not route or not row:
            return {"eta": None, "status": "no_data"}
        now = datetime.now(); wait = (route.frequency_minutes - now.minute % route.frequency_minutes) % route.frequency_minutes
        return {"eta": (now + timedelta(minutes=wait)).strftime("%H:%M"), "status": "Estimated", "source": "Schedule estimate; not live"}
    if name == "get_crowd_level":
        route_id, stop_id = int(arguments["route_id"]), int(arguments["stop_id"])
        route = db.get(Route, route_id); row = db.scalar(select(RouteStop).where(RouteStop.route_id == route_id, RouteStop.stop_id == stop_id)); stop = db.get(Stop, stop_id)
        if not route or not row or not stop:
            return {"crowd_level": None, "status": "no_data"}
        return {**estimate_crowd(db, route_id, row.sequence, stop.name, int(arguments.get("hour", datetime.now().hour))), "status": "Estimated"}
    return {"status": "no_data"}


def detect_language(text: str, preferred: str = "en") -> str:
    if re.search(r"[\u0c80-\u0cff]", text):
        return "kn"
    if re.search(r"[\u0900-\u097f]", text):
        return "hi"
    return preferred if preferred in {"en", "kn", "hi"} else "en"


def fallback_reply(question: str, db: Session, language: str = "en") -> dict[str, Any]:
    """Rule-based, evidence-only response using the same API data tools."""
    lang = detect_language(question, language)
    q = question.casefold()
    data: dict[str, Any] = {}
    cards: list[dict[str, Any]] = []
    if any(word in q for word in ("vidyanagar", "vidyanagara", "ವಿದ್ಯಾನಗರ", "विद्यानगर")):
        found = execute_tool("search_stops", {"query": "Vidyanagar" if lang == "en" else ("ವಿದ್ಯಾನಗರ" if lang == "kn" else "विद्यानगर")}, db)
        stops = found["stops"]
        if stops:
            destination = stops[0]
            data = execute_tool("plan_journey", {"from_stop": 1, "to_stop": destination["id"], "preference": "fastest"}, db)
            options = data.get("options", [])
            if options:
                cards.append({"type": "trip", "title": {"en": "Trip options", "kn": "ಪ್ರಯಾಣದ ಆಯ್ಕೆಗಳು", "hi": "यात्रा विकल्प"}[lang], "data": {"from_stop": 1, "to_stop": destination["id"], "destination": destination, "options": options}})
                option = options[0]
                reply = {"en": f"Scheduled sample option: bus {option['route']} to {destination['name_en']}; about {option['duration_minutes']} minutes. This is not live.", "kn": f"ನಿಗದಿತ ಮಾದರಿ ಆಯ್ಕೆ: {destination['name_kn']}ಗೆ ಬಸ್ {option['route']}; ಸುಮಾರು {option['duration_minutes']} ನಿಮಿಷ. ಇದು ಲೈವ್ ಅಲ್ಲ.", "hi": f"निर्धारित नमूना विकल्प: {destination['name_hi']} के लिए बस {option['route']}; लगभग {option['duration_minutes']} मिनट। यह लाइव नहीं है।"}[lang]
                return {"reply": reply, "cards": cards, "used_tools": ["search_stops", "plan_journey"]}
    if any(word in q for word in ("fare", "price", "cost", "ಭಾಡೆ", "ದರ", "किराया", "कितना")):
        route = db.scalar(select(Route).order_by(Route.id))
        if route:
            data = execute_tool("calculate_fare", {"route_id": route.id}, db)
            if data.get("amount") is not None:
                cards.append({"type": "fare", "title": {"en": "Sample fare", "kn": "ಮಾದರಿ ಪ್ರಯಾಣ ದರ", "hi": "नमूना किराया"}[lang], "data": data})
                return {"reply": {"en": f"The sample fare for bus {route.short_name} is ₹{data['amount']}; confirm locally before travel.", "kn": f"ಬಸ್ {route.short_name}ಗೆ ಮಾದರಿ ದರ ₹{data['amount']}; ಪ್ರಯಾಣದ ಮೊದಲು ಸ್ಥಳೀಯವಾಗಿ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.", "hi": f"बस {route.short_name} का नमूना किराया ₹{data['amount']} है; यात्रा से पहले स्थानीय रूप से पुष्टि करें।"}[lang], "cards": cards, "used_tools": ["calculate_fare"]}
    if any(word in q for word in ("alert", "ಅಲರ್ಟ್", "ಎಚ್ಚರಿಕೆ", "अलर्ट", "चेतावनी")):
        data = execute_tool("get_alerts", {}, db)
        if data.get("alerts"):
            cards.append({"type": "alert", "title": "Alerts", "data": data})
            return {"reply": {"en": "Here are the published alerts.", "kn": "ಪ್ರಕಟಿತ ಎಚ್ಚರಿಕೆಗಳು ಇಲ್ಲಿವೆ.", "hi": "यहाँ प्रकाशित अलर्ट हैं।"}[lang], "cards": cards, "used_tools": ["get_alerts"]}
    crowd_question = any(word in q for word in ("crowd", "crowded", "ಜನಸಂದಣಿ", "भीड़"))
    if crowd_question:
        destination_query = "Bapuji Institute" if any(word in q for word in ("college", "ಕಾಲೇಜು", "कॉलेज")) else "Vidyanagar"
        found = execute_tool("search_stops", {"query": destination_query}, db)
        destination = next((stop for stop in found["stops"] if _normalize(stop["name_en"]) == _normalize(destination_query)), None)
        if destination:
            data = execute_tool("plan_journey", {"from_stop": 1, "to_stop": destination["id"], "preference": "less_crowded"}, db)
            options = data.get("options", [])
            if options:
                # Call the same crowd tool exposed to Claude rather than inventing a crowd result.
                for option in options:
                    result = execute_tool("get_crowd_level", {"route_id": option["route_id"], "stop_id": destination["id"]}, db)
                    option.update(result)
                best = options[0]
                cards.append({"type": "trip", "title": {"en": "Least-crowded estimate", "kn": "ಕಡಿಮೆ ಜನಸಂದಣಿಯ ಅಂದಾಜು", "hi": "कम भीड़ का अनुमान"}[lang], "data": {"from_stop": 1, "to_stop": destination["id"], "destination": destination, "options": options}})
                reply = {"en": f"Estimated crowd: bus {best['route']} is {best['crowd_level'].lower()} for this trip. Not live; departure times are Scheduled.", "kn": f"ಅಂದಾಜು ಜನಸಂದಣಿ: ಈ ಪ್ರಯಾಣಕ್ಕೆ ಬಸ್ {best['route']} ಜನಸಂದಣಿ {best['crowd_level']} ಇದೆ. ಲೈವ್ ಅಲ್ಲ; ನಿರ್ಗಮನ ಸಮಯ ನಿಗದಿತವಾಗಿದೆ.", "hi": f"अनुमानित भीड़: इस यात्रा के लिए बस {best['route']} में भीड़ {best['crowd_level']} है। लाइव नहीं; प्रस्थान समय निर्धारित है।"}[lang]
                return {"reply": reply, "cards": cards, "used_tools": ["search_stops", "plan_journey", "get_crowd_level"]}
    unrelated = not any(word in q for word in ("bus", "route", "stop", "depart", "trip", "college", "crowd", "bus", "ಬಸ್", "ನಿಲ್ದಾಣ", "ಮಾರ್ಗ", "ಪ್ರಯಾಣ", "ಕಾಲೇಜು", "ಜನಸಂದಣಿ", "कहाँ", "बस", "स्टॉप", "रूट", "यात्रा", "कॉलेज", "भीड़"))
    if unrelated:
        return {"reply": {"en": "I can help with BusSathi stops, routes, schedules, fares, and estimated crowd levels.", "kn": "ನಾನು BusSathi ನಿಲ್ದಾಣಗಳು, ಮಾರ್ಗಗಳು, ವೇಳಾಪಟ್ಟಿ, ದರಗಳು ಮತ್ತು ಅಂದಾಜು ಜನಸಂದಣಿ ಕುರಿತು ಸಹಾಯ ಮಾಡಬಹುದು.", "hi": "मैं BusSathi स्टॉप, रूट, समय-सारणी, किराया और अनुमानित भीड़ के बारे में मदद कर सकता हूँ।"}[lang], "cards": [], "used_tools": []}
    return {"reply": {"en": "I couldn't find matching transit information in the available sample data. No time, fare, or route is being guessed.", "kn": "ಲಭ್ಯವಿರುವ ಮಾದರಿ ಡೇಟಾದಲ್ಲಿ ಹೊಂದುವ ಸಾರಿಗೆ ಮಾಹಿತಿ ಸಿಗಲಿಲ್ಲ. ಸಮಯ, ದರ ಅಥವಾ ಮಾರ್ಗವನ್ನು ಊಹಿಸಲಾಗಿಲ್ಲ.", "hi": "उपलब्ध नमूना डेटा में संबंधित जानकारी नहीं मिली। समय, किराया या रूट का अनुमान नहीं लगाया गया है।"}[lang], "cards": [], "used_tools": []}
