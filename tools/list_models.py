"""Liste les modèles Gemini disponibles pour ta clé (les noms changent avec le temps).
Usage : python tools/list_models.py"""
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("=== MODELES DE GENERATION (generateContent) ===")
for m in client.models.list():
    if "generateContent" in (m.supported_actions or []):
        print(m.name)

print("\n=== MODELES D'EMBEDDING (embedContent) ===")
for m in client.models.list():
    if "embedContent" in (m.supported_actions or []):
        print(m.name)
