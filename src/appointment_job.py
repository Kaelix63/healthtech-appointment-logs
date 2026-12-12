"""Appointment completion workflow and patient-safe operational notice."""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from src.infrai_client import InfraiClient


@dataclass(frozen=True)
class Appointment:
    appointment_id: str
    patient_id: str
    clinician_id: str
    status: str


def notification_for(appointment: Appointment) -> str:
    if appointment.status == "completed":
        return "internal_follow_up"
    if appointment.status == "cancelled":
        return "scheduling_review"
    return "no_patient_message"


def event_for(appointment: Appointment) -> dict[str, Any]:
    return {
        "event_id": str(uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": "info",
        "message": "appointment workflow evaluated",
        "service": "appointment-job",
        "context": {
            "appointment_id": appointment.appointment_id,
            "clinician_id": appointment.clinician_id,
            "workflow_status": appointment.status,
            "notification": notification_for(appointment),
        },
    }


def run(appointment: Appointment, client: InfraiClient) -> dict[str, Any]:
    event = event_for(appointment)
    client.ingest_log(event)
    return {"appointment_id": appointment.appointment_id, "notification": notification_for(appointment)}


if __name__ == "__main__":
    appointment = Appointment("apt-100", "patient-7", "clinician-2", "completed")
    result = run(appointment, InfraiClient())
    print(result)
