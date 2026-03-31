import random, smtplib, os

OTP_STORE = {}
EMAIL = os.environ.get("EMAIL_USER")
PASS = os.environ.get("EMAIL_PASS")

def send_otp(email, username):
    otp = str(random.randint(100000,999999))
    OTP_STORE[username] = otp

    subject = "OTP for Secure DB Login"
    body = f"Hello {username},\nYour OTP is: {otp}"
    msg = f"Subject: {subject}\n\n{body}"

    with smtplib.SMTP("smtp.gmail.com",587) as server:
        server.starttls()
        server.login(EMAIL,PASS)
        server.sendmail(EMAIL,email,msg)

def verify_otp(username, otp):
    return OTP_STORE.get(username) == otp
