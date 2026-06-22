import os
from google import genai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Sizning ishlayotgan kalitlaringizdan biri
API_KEY = os.getenv("GCP_API_KEY")

try:
    client = genai.Client(api_key=API_KEY)
    print("Sizning kalitingiz orqali ishlaydigan modellar ro'yxati:")
    print("-" * 40)
    for m in client.models.list():
        print(m.name)
    print("-" * 40)
except Exception as e:
    print("Xato:", e)