import smtplib
from email.message import EmailMessage
import ssl 

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
SENDER_EMAIL = "vinhshindo210720@gmail.com"
SENDER_APP_PASSWORD = "aooq ewrr yfiq jher" 

def send_email(receiver_email, subject, body, is_html=False):
    if not SENDER_EMAIL or not SENDER_APP_PASSWORD:
        return False
        
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = SENDER_EMAIL
    msg['To'] = receiver_email
    
    if is_html:
        msg.set_content("Vui lòng xem email này dưới dạng HTML.")
        msg.add_alternative(body, subtype='html')
    else:
        msg.set_content(body) 

    context = ssl.create_default_context()
    
    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, context=context) as server:
            server.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            server.send_message(msg)
            
        print(f"Email '{subject}' đã được gửi thành công đến {receiver_email}")
        return True
        
    except Exception as e:
        print(f"Lỗi khi gửi email: {e}")
        return False