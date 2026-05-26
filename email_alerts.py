import smtplib
from email.message import EmailMessage


SENDER_EMAIL = "your_email@gmail.com"
APP_PASSWORD = "your_app_password"


def send_email_alert(receiver_email, subject, message):
    try:
        email = EmailMessage()
        email["From"] = SENDER_EMAIL
        email["To"] = receiver_email
        email["Subject"] = subject
        email.set_content(message)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_EMAIL, APP_PASSWORD)
            smtp.send_message(email)

        return True

    except Exception as e:
        print("Email sending failed:", e)
        return False


def send_upload_alert(username, file_name, dataset_type):
    subject = "RetailVision Analytics - New File Upload"

    message = f"""
Hello Admin,

A new file has been uploaded in RetailVision Analytics.

User: {username}
File Name: {file_name}
Dataset Type: {dataset_type}

Regards,
RetailVision Analytics
"""

    return send_email_alert(
        "admin_email@gmail.com",
        subject,
        message
    )


def send_low_sales_alert(total_sales):
    subject = "RetailVision Analytics - Low Sales Alert"

    message = f"""
Hello Admin,

Sales performance is below the expected threshold.

Current Total Sales: ₹{total_sales}

Please review the dashboard for details.

Regards,
RetailVision Analytics
"""

    return send_email_alert(
        "admin_email@gmail.com",
        subject,
        message
    )