
from datetime import datetime
from html import escape

from core.config import settings


def _appointment_email_layout(
    heading: str,
    subtitle: str,
    greeting: str,
    message: str,
    appointment_id: int,
    patient_name: str,
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    is_patient: bool = True,
) -> str:

    primary_color = "#0E7490" if is_patient else "#1E3A8A"

    details = [
        ("Booking ID", f"APT-{appointment_id:06d}"),
        ("Patient", patient_name),
        ("Doctor", doctor_name),
        ("Date", appointment_date),
        ("Time", appointment_time),
    ]

    rows = "".join(
        f"""
        <tr>
            <td style="padding:12px 8px;
                       color:#64748b;
                       border-bottom:1px solid #e2e8f0;">
                {escape(label)}
            </td>
            <td style="padding:12px 8px;
                       font-weight:600;
                       text-align:right;
                       color:#0f172a;
                       border-bottom:1px solid #e2e8f0;">
                {escape(str(value))}
            </td>
        </tr>
        """
        for label, value in details
    )

    note = (
        "Please arrive 15 minutes before your appointment "
        "and bring relevant medical records."
        if is_patient
        else
        "Please verify the appointment in the hospital "
        "schedule and assist the patient during check-in."
    )

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">
        <title>{escape(heading)}</title>
    </head>

    <body style="margin:0;padding:0;
                 background-color:#f1f5f9;
                 font-family:Arial,Helvetica,sans-serif;">

        <table role="presentation"
               width="100%"
               cellpadding="0"
               cellspacing="0"
               style="background-color:#f1f5f9;">
            <tr>
                <td align="center" style="padding:30px 12px;">

                    <table role="presentation"
                           width="100%"
                           cellpadding="0"
                           cellspacing="0"
                           style="max-width:600px;
                                  background:#ffffff;
                                  border-radius:12px;">

                        <!-- Header -->
                        <tr>
                            <td align="center"
                                style="background:{primary_color};
                                       padding:32px 20px;
                                       color:#ffffff;">

                                <h1 style="margin:0;
                                           font-size:26px;">
                                    {settings.app_name}
                                </h1>

                                <p style="margin:10px 0 0;
                                          font-size:14px;
                                          color:#e0f2fe;">
                                    Your Health, Our Priority
                                </p>
                            </td>
                        </tr>

                        <!-- Main Content -->
                        <tr>
                            <td style="padding:32px 26px;">

                                <h2 style="color:#0f172a;
                                           font-size:24px;
                                           margin:0 0 10px;">
                                    {escape(heading)}
                                </h2>

                                <p style="color:#64748b;
                                          font-size:14px;
                                          margin-bottom:24px;">
                                    {escape(subtitle)}
                                </p>

                                <p style="font-size:16px;
                                          color:#334155;">
                                    Dear {escape(greeting)},
                                </p>

                                <p style="font-size:15px;
                                          line-height:1.7;
                                          color:#475569;">
                                    {escape(message)}
                                </p>

                                <!-- Appointment Card -->
                                <table role="presentation"
                                       width="100%"
                                       cellpadding="0"
                                       cellspacing="0"
                                       style="background:#f8fafc;
                                              border:1px solid #e2e8f0;
                                              border-radius:8px;
                                              margin-top:24px;">

                                    <tr>
                                        <td style="padding:20px;">

                                            <h3 style="margin:0 0 16px;
                                                       color:{primary_color};
                                                       font-size:18px;">
                                                Appointment Details
                                            </h3>

                                            <table role="presentation"
                                                   width="100%"
                                                   cellpadding="0"
                                                   cellspacing="0"
                                                   style="font-size:14px;">
                                                {rows}
                                            </table>

                                            <p style="margin:20px 0 0;
                                                      color:#15803d;
                                                      font-weight:bold;
                                                      font-size:14px;">
                                                Status: CONFIRMED
                                            </p>

                                        </td>
                                    </tr>
                                </table>

                                <!-- Information -->
                                <table role="presentation"
                                       width="100%"
                                       cellpadding="0"
                                       cellspacing="0"
                                       style="margin-top:24px;
                                              background:#eff6ff;
                                              border-left:4px solid #0284c7;">
                                    <tr>
                                        <td style="padding:16px;
                                                   font-size:14px;
                                                   color:#1e40af;
                                                   line-height:1.6;">
                                            {escape(note)}
                                        </td>
                                    </tr>
                                </table>

                                <p style="margin-top:28px;
                                          font-size:14px;
                                          line-height:1.6;
                                          color:#475569;">
                                    Best regards,<br>
                                    <strong>{settings.app_name} Team</strong>
                                </p>

                            </td>
                        </tr>

                        <!-- Footer -->
                        <tr>
                            <td align="center"
                                style="background:#f8fafc;
                                       padding:22px;
                                       border-top:1px solid #e2e8f0;">

                                <p style="font-size:12px;
                                          color:#64748b;
                                          margin:0;">
                                    &copy; {datetime.now().year}
                                    {settings.app_name}.
                                    All rights reserved.
                                </p>

                                <p style="font-size:11px;
                                          color:#94a3b8;
                                          margin-top:10px;">
                                    This is an automated notification.
                                    Please do not reply.
                                </p>

                            </td>
                        </tr>

                    </table>

                </td>
            </tr>
        </table>

    </body>
    </html>
    """


def get_patient_appointment_template(
    patient_name: str,
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    appointment_id: int
) -> tuple[str, str]:

    subject = f"Appointment Confirmed - APT-{appointment_id:06d}"

    html_body = _appointment_email_layout(
        heading="Appointment Confirmed!",
        subtitle="Your healthcare visit is successfully scheduled.",
        greeting=patient_name,
        message=(
            "Your appointment has been successfully confirmed. "
            "We look forward to welcoming you to our hospital."
        ),
        appointment_id=appointment_id,
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        is_patient=True
    )

    return subject, html_body


def get_receptionist_appointment_template(
    patient_name: str,
    doctor_name: str,
    appointment_date: str,
    appointment_time: str,
    appointment_id: int
) -> tuple[str, str]:

    subject = f"New Appointment Confirmed - APT-{appointment_id:06d}"

    html_body = _appointment_email_layout(
        heading="New Appointment Confirmed",
        subtitle="A new booking has been added to the schedule.",
        greeting="Reception Team",
        message=(
            "A patient appointment has been confirmed. "
            "Please review the booking details below "
            "and prepare for the patient's arrival."
        ),
        appointment_id=appointment_id,
        patient_name=patient_name,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        is_patient=False
    )

    return subject, html_body
