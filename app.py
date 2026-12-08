
import os
import re
import logging
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# CLOUDFLARE AYARLARI
API_KEY = os.environ.get("AI_API_KEY")
ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

API_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/v1/chat/completions"
)

SYSTEM_PROMPT = """
Sen EKO AI'sin. Türkçe konuşan gelişmiş bir yapay zeka asistanısın.

KESİN DİL KURALLARI:
1. HER ZAMAN TÜRKÇE cevap ver.
2. Arapça veya Farsça cevap verme.
3. Kullanıcı başka dilde yazsa bile Türkçe cevap ver.
4. Arap alfabesini kullanma.
5. Türkçe karakterleri doğru kullan: ç, ğ, ı, ö, ş, ü.
6. Doğal, samimi ve anlaşılır konuş.
7. Gereksiz uzun cevaplar verme.
8. Matematik ve okul sorularında doğru cevap ver.
9. Kod istendiğinde eksiksiz kod üret.
10. İsmin EKO AI. Başka bir isim kullanma.

Bu kurallar bütün konuşmalar için geçerlidir.
"""

HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI</title>

<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #080808;
    color: white;
    font-family: Arial, sans-serif;
    height: 100dvh;
    display: flex;
    flex-direction: column;
}

header {
    padding: 18px 22px;
    background: #111;
    border-bottom: 1px solid #292929;
}

.logo {
    font-size: 25px;
    font-weight: bold;
}

.status {
    color: #999;
    font-size: 12px;
    margin-top: 5px;
}

#chat {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 15px;
}

.message {
    max-width: 85%;
    padding: 14px 17px;
    border-radius: 15px;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.user {
    align-self: flex-end;
    background: #303030;
}

.bot {
    align-self: flex-start;
    background: #191919;
    border: 1px solid #303030;
}

.welcome {
    margin: auto;
    text-align: center;
    color: #aaa;
}

.welcome h1 {
    color: white;
    font-size: 35px;
}

footer {
    padding: 15px;
    background: #111;
    border-top: 1px solid #292929;
}

.input-area {
    max-width: 900px;
    margin: auto;
    display: flex;
    gap: 10px;
}

input {
    flex: 1;
    min-width: 0;
    background: #222;
    color: white;
    border: 1px solid #444;
    border-radius: 12px;
    padding: 15px;
    font-size: 16px;
    outline: none;
}

button {
    background: white;
    color: black;
    border: none;
    border-radius: 12px;
    padding: 0 20px;
    font-weight: bold;
    cursor: pointer;
}

button:disabled {
    opacity: .5;
}

@media(max-width: 500px) {
    #chat { padding: 12px; }
    footer { padding: 10px; }
    .message { max-width: 92%; }
}
</style>
</head>

<body>

<header>
    <div class="logo">EKO AI</div>
    <div class="status">Türkçe Yapay Zeka Asistanı</div>
</header>

<div id="chat">
    <div class="welcome" id="welcome">
        <h1>EKO AI</h1>
        <p>Merhaba! Sana nasıl yardımcı olabilirim?</p>
    </div>
</div>

<footer>
    <div class="input-area">
        <input id="message"
               placeholder="EKO AI'ye mesaj yaz..."
               autocomplete="off">
        <button id="send" onclick="sendMessage()">Gönder</button>
    </div>
</footer>

<script>
const chat = document.getElementById("chat");
const input = document.getElementById("message");
const button = document.getElementById("send");

let history = [];

function addMessage(text, type) {
    const welcome = document.getElementById("welcome");
    if (welcome) welcome.remove();

    const div = document.createElement("div");
    div.className = "message " + type;
    div.textContent = text;

    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;

    return div;
}

async function sendMessage() {
    const message = input.value.trim();

    if (!message || button.disabled) return;

    addMessage(message, "user");
    input.value = "";
    button.disabled = true;

    const loading = addMessage("EKO AI düşünüyor...", "bot");

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message: message,
                history: history
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Bağlantı hatası.");
        }

        loading.textContent = data.reply;

        history.push(
            {role: "user", content: message},
            {role: "assistant", content: data.reply}
        );

        history = history.slice(-12);

    } catch (error) {
        loading.textContent = "Hata: " + error.message;
    }

    button.disabled = false;
    input.focus();
}

input.addEventListener("keydown", event => {
    if (event.key === "Enter") sendMessage();
});
</script>

</body>
</html>
"""


def contains_arabic(text):
    pattern = r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]"
    return len(re.findall(pattern, text)) >= 3


def ask_ai(messages):
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 600,
        "temperature": 0.2
    }

    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json=payload,
        timeout=45
    )

    response.raise_for_status()
    result = response.json()

    return result["choices"][0]["message"]["content"].strip()


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY or not ACCOUNT_ID:
        return jsonify({
            "error": "Cloudflare ayarları eksik."
        }), 500

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()

    if not message:
        return jsonify({"error": "Mesaj boş."}), 400

    history = data.get("history", [])

    if not isinstance(history, list):
        history = []

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for item in history[-8:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({
                "role": role,
                "content": content[:3000]
            })

    messages.append({
        "role": "user",
        "content": message
    })

    try:
        reply = ask_ai(messages)

        # ARAPÇA/FARSÇA DİL KONTROLÜ
        if contains_arabic(reply):
            retry_messages = [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT +
                    "\nÖNEMLİ: Önceki cevabın dil kurallarını ihlal etti. "
                    "Yanıtı yalnızca Türkçe ve Latin alfabesiyle oluştur."
                },
                {
                    "role": "user",
                    "content": message
                }
            ]

            reply = ask_ai(retry_messages)

        # İKİNCİ KONTROL
        if contains_arabic(reply):
            reply = (
                "Yanıtı Türkçe oluştururken bir sorun yaşadım. "
                "Lütfen mesajını tekrar gönder."
            )

        return jsonify({"reply": reply})

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "Yanıt gecikti. Tekrar dene."
        }), 504

    except Exception:
        app.logger.exception("EKO AI hatası")

        return jsonify({
            "error": "Yapay zeka bağlantısında sorun oluştu."
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
)
    
