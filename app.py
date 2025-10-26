# app.py
from flask import Flask, request
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
os.makedirs("data", exist_ok=True)

def init_db():
    conn = sqlite3.connect('data/sessions.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            phone TEXT,
            language TEXT,
            symptom TEXT,
            advice TEXT,
            timestamp TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Language prompts
PROMPTS = {
    "en": {
        "welcome": "CON TeleMed Rural\nChoose language:\n1. English\n2. ChiShona",
        "symptom_menu": "CON Report your symptom:\n1. Fever\n2. Cough\n3. Headache\n4. Stomach pain",
        "fever": "HOME CARE: Rest, drink water, take paracetamol. If fever >3 days or with convulsions, go to clinic.",
        "cough": "HOME CARE: Drink warm fluids. If cough >2 weeks or with blood, visit clinic.",
        "headache": "HOME CARE: Rest quietly. If severe or with vomiting, go to clinic.",
        "stomach": "CLINIC VISIT: Could be serious. See a health worker today.",
        "invalid": "END Invalid option. Dial *123# to try again.",
        "thank_you": "END Thank you.\n{}\n\nThis is not a doctor. In emergency, go to hospital."
    },
    "sn": {
        "welcome": "CON TeleMed Rural\nSarudza rimi:\n1. English\n2. ChiShona",
        "symptom_menu": "CON Taura chinhu chako:\n1. Kutsiva\n2. Kurwadza\n3. Kurwadza kwehanda\n4. Kurwadza kwebhenda",
        "fever": "ZVAKAREMA: Dzidza, nywadza mvura, taka paracetamol. Kana kutsiva kurema mazuva 3 kana kukura, pinda kune kliniki.",
        "cough": "ZVAKAREMA: Nywadza mvura yakanyanya. Kana kurwadza kurema mazuva 14 kana unorwadza mukati, pinda kune kliniki.",
        "headache": "ZVAKAREMA: Dzidza pazvo. Kana kurwadza kwehanda kunyanya kana kukura, pinda kune kliniki.",
        "stomach": "PINDA KUNE KLINIKI: Ichi kunogona kunge chikwadi. Ona murume wekunyanya.",
        "invalid": "END Sarudzo isina kunyanya. Dzombera *123# uye uvezese zvakare.",
        "thank_you": "END Tinokutendai.\n{}\n\nIyi haisi murume wekunyanya. Mune chikwadi, pinda kune hospitali."
    }
}

@app.route('/ussd', methods=['POST'])
def ussd_callback():
    session_id = request.values.get("sessionId", "")
    phone = request.values.get("phoneNumber", "")
    text = request.values.get("text", "").strip()

    # Split user input (e.g., "1" or "1*1")
    inputs = text.split('*') if text else []

    if not text:
        # First screen: language selection
        response = PROMPTS["en"]["welcome"]
    elif len(inputs) == 1:
        # Language chosen
        lang = "en" if inputs[0] == "1" else "sn" if inputs[0] == "2" else None
        if not lang:
            response = PROMPTS["en"]["invalid"]
        else:
            # Save language choice in session logic (simplified)
            # In real system, store in DB or cache
            response = PROMPTS[lang]["symptom_menu"]
    elif len(inputs) == 2:
        # Language and symptom selected
        lang = "en" if inputs[0] == "1" else "sn"
        symptom_key = inputs[1]

        advice_map = {
            "1": PROMPTS[lang]["fever"],
            "2": PROMPTS[lang]["cough"],
            "3": PROMPTS[lang]["headache"],
            "4": PROMPTS[lang]["stomach"]
        }

        if symptom_key in advice_map:
            advice = advice_map[symptom_key]
            symptom_name = {
                "1": "Fever", "2": "Cough", "3": "Headache", "4": "Stomach pain"
            }[symptom_key]

            # Save to DB
            conn = sqlite3.connect('data/sessions.db')
            c = conn.cursor()
            c.execute('''
                INSERT INTO sessions (session_id, phone, language, symptom, advice, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, phone, lang, symptom_name, advice, datetime.now().isoformat()))
            conn.commit()
            conn.close()

            response = PROMPTS[lang]["thank_you"].format(advice)
        else:
            response = PROMPTS[lang]["invalid"]
    else:
        response = PROMPTS["en"]["invalid"]

    return response, 200, {'Content-Type': 'text/plain'}

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
