import smtplib
from email.message import EmailMessage

SENDER_EMAIL = "amritrajyadav06@gmail.com"
APP_PASSWORD = "abcd efgh ijkl mnop"


def send_email_alert(to_email, subject, body):

    try:
        msg = EmailMessage()

        msg["Subject"] = subject
        msg["From"] = SENDER_EMAIL
        msg["To"] = to_email

        msg.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_EMAIL, APP_PASSWORD)
            smtp.send_message(msg)

        print("Email sent successfully.")

        return True

    except Exception as e:
        print("Email sending failed:", e)

        return False


def check_low_sales(total_sales):

    if total_sales < 100000:

        send_email_alert(
            "YOUR_GMAIL@gmail.com",
            "RetailVision Alert - Low Sales",
            f"Warning: Total sales dropped below target.\nCurrent Sales: ₹{total_sales}"
        )

        print("Low sales alert email sent.")