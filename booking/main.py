from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from uuid import uuid4

import requests
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from booking.extraction import Details, extract

STATIC = Path(__file__).with_name("static")
app = FastAPI(title="Bengaluru Ride Demo")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

ROUTES = {
    frozenset(("whitefield", "mg road")): 18,
    frozenset(("indiranagar", "mg road")): 5,
    frozenset(("koramangala", "mg road")): 7,
}
RATES = {"cab": (60, 18), "auto": (35, 13)}
QUESTIONS = {
    "pickup": "Where should the ride pick you up?",
    "drop": "Where are you going?",
    "time": "What time should the ride pick you up?",
    "service_type": "Would you like a cab or an auto?",
}


def place_key(place: str) -> str:
    return " ".join(place.lower().replace(".", "").split())


def quote(details: Details) -> dict | None:
    if None in (details.pickup, details.drop, details.service_type):
        return None
    km = ROUTES.get(frozenset(map(place_key, (details.pickup, details.drop))))
    if km is None:
        return None
    base, per_km = RATES[details.service_type]
    return {"distance_km": km, "fare_inr": base + km * per_km}


@dataclass
class Session:
    details: Details = field(default_factory=Details)
    waiting_for: str | None = None
    stage: str = "collecting"
    lock: Lock = field(default_factory=Lock)


sessions: dict[str, Session] = {}
sessions_lock = Lock()


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    session_id: str | None = Field(default=None, max_length=36)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
def chat(request: Message):
    with sessions_lock:
        session_id = request.session_id
        if session_id not in sessions:
            session_id = str(uuid4())
            sessions[session_id] = Session()
        session = sessions[session_id]

    with session.lock:
        message = request.message.strip()
        command = message.lower().rstrip(".!")
        extracted = None

        def reply(text, estimate=None):
            return {
                "session_id": session_id, "message": text,
                "stage": session.stage, "extracted": extracted,
                "details": session.details.model_dump(), "estimate": estimate,
            }

        if command in {"reset", "start over"}:
            session.details = Details()
            session.waiting_for = None
            session.stage = "collecting"
            return reply("Booking cleared. Where would you like to go?")
        if not command:
            return reply("Enter a ride request or answer the last question.")
        if command in {"confirm", "yes", "yes please", "confirm booking"}:
            if session.stage == "confirmed":
                return reply("This simulation is already confirmed. Type Reset to start over.")
            if session.stage != "awaiting_confirmation":
                return reply("There is no estimate to confirm yet. "
                             + QUESTIONS.get(session.waiting_for, "Send your ride details first."))
            session.stage = "confirmed"
            estimate = quote(session.details)
            details = session.details
            return reply(
                f"Simulation confirmed for a {details.service_type} from {details.pickup} "
                f"to {details.drop} at {details.time}. Demonstration estimate: "
                f"{estimate['distance_km']} km, ₹{estimate['fare_inr']}. No real ride was booked.",
                estimate,
            )
        if session.stage == "confirmed":
            return reply("Type Reset to start another simulation.")

        try:
            update = extract(message, session.waiting_for)
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            return reply("The local language model did not return usable details. "
                         "Check that Ollama is running with qwen2.5:3b, then retry.")

        extracted = update.model_dump()
        changes = update.model_dump(exclude_none=True)
        session.details = Details.model_validate(session.details.model_dump() | changes)
        for name, question in QUESTIONS.items():
            if getattr(session.details, name) is None:
                session.waiting_for = name
                session.stage = "collecting"
                return reply(question)

        session.waiting_for = None
        estimate = quote(session.details)
        if estimate is None:
            session.stage = "unsupported_route"
            return reply("This route has no demonstration distance. Try Whitefield, Indiranagar "
                         "or Koramangala paired with MG Road. Say which endpoint to change.")
        session.stage = "awaiting_confirmation" if changes else "collecting"
        details = session.details
        if not changes:
            return reply("I couldn't identify a ride update. Restate a detail to review the estimate again.")
        return reply(
            f"Review your {details.service_type} from {details.pickup} to {details.drop} "
            f"at {details.time}. Demonstration estimate: {estimate['distance_km']} km, "
            f"₹{estimate['fare_inr']}. Type Confirm or tell me what to change.",
            estimate,
        )
