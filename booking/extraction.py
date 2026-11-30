import json
import os
import re
from typing import Literal

import requests
from pydantic import BaseModel, ConfigDict, field_validator


class Details(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pickup: str | None = None
    drop: str | None = None
    time: str | None = None
    service_type: Literal["cab", "auto"] | None = None

    @field_validator("pickup", "drop", "time", mode="before")
    @classmethod
    def strip_text(cls, value):
        return (value.strip() or None) if isinstance(value, str) else value

    @field_validator("service_type", mode="before")
    @classmethod
    def normalize_service(cls, value):
        if isinstance(value, str):
            value = value.strip().lower()
            return {"taxi": "cab", "": None}.get(value, value)
        return value


def extract(message: str, waiting_for: str | None) -> Details:
    schema = Details.model_json_schema()
    schema["required"] = list(Details.model_fields)
    system = """Extract a ride-booking update from the current customer message.
Return exactly pickup, drop, time, service_type. Use null for information absent
from this message. Never invent a place, time or service. Taxi means cab.
For a bare answer, use the bot's requested field as context. Explicit wording
overrides that context: 'from' gives pickup, 'to' gives drop, and a correction
like 'change pickup to Indiranagar' gives pickup. Keep place names and time as said.
Example: waiting_for=drop, message=MG Road -> drop='MG Road', other fields null.
Example: message=Need a cab from Whitefield at 7 pm -> pickup='Whitefield',
time='7 pm', service_type='cab', drop=null."""
    response = requests.post(
        f"{os.getenv('OLLAMA_URL', 'http://localhost:11434').rstrip('/')}/api/chat",
        json={
            "model": "qwen2.5:3b",
            "stream": False,
            "format": schema,
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps({
                    "waiting_for": waiting_for, "message": message
                })},
            ],
        },
        timeout=(3, 60),
    )
    response.raise_for_status()
    details = Details.model_validate_json(response.json()["message"]["content"])
    # A service must be stated in the current turn. Small models can default
    # to the first allowed enum value even when answering an endpoint question.
    service_words = {"cab": r"\b(?:cab|taxi)\b", "auto": r"\b(?:auto|rickshaw)\b"}
    if details.service_type and not re.search(
        service_words[details.service_type], message, flags=re.IGNORECASE
    ):
        details.service_type = None
    return details
