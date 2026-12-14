from sqlalchemy import select
from sqlalchemy.orm import joinedload

from core.celery_app import celery_app
from core.config import settings
from core.logging_config import get_logger
from db.database import SessionLocal
from email_templates.appointment_email_template import (
    get_patient_appointment_template,
    get_receptionist_appointment_template,
)
from models.appointments import Appointment
from schemas.appointments import AppointmentStatus
from services.emails.email_service import send_admin_email, send_user_email

logger = get_logger(__name__)

@celery_app.task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_admin_new_user_notification(email: str, subject: str, body: str, html: bool=False):
    send_admin_email(email, subject, body, html)
    logger.info("admin_notification_sent_of_new_user", email=email)

@celery_app.task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_welcome_user_email(email: str, subject: str, body: str, html: bool=False):
    send_user_email(email, subject, body, html)
    logger.info("user_notification_sent_of_new_user", email=email)

@celery_app.task(
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def appointment_booking_confirmation(ap_id: int):

    db = SessionLocal()

    try:
        stmt = select(Appointment).options(
            joinedload(Appointment.patient),
            joinedload(Appointment.doctor)
        ).where(Appointment.id == ap_id)

        appointment = db.scalars(stmt).first()

        if appointment is None:
            logger.warning(
                    "appointment_not_found",
                    appointment_id=ap_id
                )
            return
        
        if appointment.status != AppointmentStatus.CONFIRM:
            return

        patient_name = f"{appointment.patient.first_name} {appointment.patient.last_name}"

        doctor_name = f"{appointment.doctor.first_name} {appointment.doctor.last_name}"

        appointment_date = str(appointment.appointment_date)
        
        appointment_time = str(appointment.appointment_time)
        
        patient_email = appointment.patient.email

        patient_subject, patient_body = (
            get_patient_appointment_template(
                patient_name=patient_name,
                doctor_name=doctor_name,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                appointment_id=ap_id
            )
        )

        send_user_email(
            to_email=patient_email,
            subject=patient_subject,
            body=patient_body,
            is_html=True
        )

        receptionist_subject, receptionist_body = (
            get_receptionist_appointment_template(
                patient_name=patient_name,
                doctor_name=doctor_name,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
                appointment_id=ap_id
            )
        )

        send_admin_email(
            to_email=settings.admin_email_notification,
            subject=receptionist_subject,
            body=receptionist_body,
            is_html=True
        )

        logger.info(
            "appointment_confirmation_emails_sent",
            appointment_id=ap_id
        )
    finally:
        db.close()


    



