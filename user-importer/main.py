import os
import pandas as pd
import secrets
import string
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pymongo import MongoClient
from dotenv import load_dotenv

# Tải cấu hình từ file .env
load_dotenv()

# Lấy thông tin từ .env
MONGO_URI = os.getenv("MONGO_URI")
SENDER_EMAIL = os.getenv("EMAIL_SENDER")
SENDER_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Kiểm tra nếu chưa cấu hình .env
if not MONGO_URI or "localhost" in MONGO_URI:
    print("❌ Lỗi: Chưa tìm thấy file .env hoặc MONGO_URI chưa đúng!")
    exit()

# Kết nối MongoDB Atlas
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client['CompanyDB']
    user_coll = db['users']
    client.admin.command('ping')
    print("✅ Kết nối MongoDB Atlas thành công!")
except Exception as e:
    print(f"❌ Lỗi kết nối MongoDB: {e}")
    exit()

def generate_pwd():
    chars = string.ascii_letters + string.digits + "!@#$%"
    return ''.join(secrets.choice(chars) for _ in range(16))

def send_mail(to_email, username, pwd):
    msg = MIMEMultipart()
    msg['From'] = SENDER_EMAIL
    msg['To'] = to_email
    msg['Subject'] = f"Account Created: {username}"
    
    body = f"Chào {username},\n\nTK của bạn đã tạo:\nUser: {username}\nPass: {pwd}"
    msg.attach(MIMEText(body, 'plain'))
    
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"📧 Lỗi gửi mail cho {username}: {e}")
        return False

def start():
    try:
        # Sử dụng raw string r'' để tránh lỗi \s
        df = pd.read_csv('users.txt', sep=r'\s+', engine='python')
    except Exception as e:
        print(f"❌ Lỗi file users.txt: {e}")
        return

    print(f"🚀 Đang xử lý {len(df)} users...")

    for _, row in df.iterrows():
        name, mail = str(row['username']), str(row['email'])
        password = generate_pwd()

        if user_coll.find_one({"username": name}):
            print(f"⏩ {name} đã tồn tại. Bỏ qua.")
            continue

        try:
            user_coll.insert_one({
                "username": name, "email": mail, "password": password, "role": "user"
            })
            if send_mail(mail, name, password):
                print(f"✅ Thành công: {name}")
            else:
                print(f"⚠️ Tạo {name} xong nhưng lỗi gửi mail.")
            time.sleep(1)
        except Exception as e:
            print(f"❌ Lỗi: {e}")

if __name__ == "__main__":
    start()