from src.appointment_job import Appointment, event_for, notification_for


def test_cancelled_appointment_goes_to_scheduling_review_without_patient_message():
    appointment = Appointment("apt-9", "patient-4", "clinician-1", "cancelled")

    assert notification_for(appointment) == "scheduling_review"
    assert event_for(appointment)["context"]["notification"] == "scheduling_review"
