from core.config import settings


def get_welcome_email_template(user_name: str) -> tuple[str, str]:
  """Returns the subject and HTML body for a default user welcome email."""
  subject = f"Welcome to {settings.app_name}! 🚀"

  html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f4f4f7; color: #333; margin: 0; padding: 0; }}
            .container {{ max-width: 600px; margin: 20px auto; background: #ffffff; padding: 30px; border-radius: 8px; box-shadow: 0 4px 10px rgba(0,0,0,0.05); }}
            .header {{ font-size: 24px; font-weight: bold; color: #4F46E5; margin-bottom: 20px; }}
            .content {{ font-size: 16px; line-height: 1.6; margin-bottom: 30px; }}
            .button {{ background-color: #4F46E5; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block; }}
            .footer {{ font-size: 12px; color: #888; text-align: center; margin-top: 30px; border-top: 1px solid #eee; padding-top: 15px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">Welcome, {user_name}! 👋</div>
            <div class="content">
                <p>We are thrilled to have you on board. Your account has been successfully created.</p>
                <p>Click the button below to log in and start exploring your dashboard:</p>
                <a href="/login" class="button">Get Started</a>
            </div>
            <div class="footer">
                <p>&copy; 2026 {settings.app_name}. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
  return subject, html_body


def get_admin_notification_template(user_type: str, user_email: str) -> tuple[str, str]:
  """Returns the subject and text body for admin alerts."""
  subject = f"🔔 New {user_type} Registration Alert"
  text_body = f"Hello Admin,\n\nA new user has just registered on the platform:\nEmail: {user_email}\n\nCheck the admin dashboard for details."
  return subject, text_body