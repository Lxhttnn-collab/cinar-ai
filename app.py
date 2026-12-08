
import os
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

API_KEY = os.environ.get("AI_API_KEY")
ACCOUNT_ID = os.environ.get("CLOUDFLARE_ACCOUNT_ID")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

SYSTEM_PROMPT = """
Senin adın EKO AI.

Sen Türkçe konuşan, hızlı, yardımsever ve akıllı
bir yapay zeka asistanısın.

KESİN KURALLAR:
- Her zaman TÜRKÇE cevap ver.
- Arapça, Farsça, İngilizce veya başka bir dilde cevap verme.
- Kullanıcı başka dilde istemedikçe Türkçe konuş.
- Cevapların doğal ve anlaşılır olsun.
- Gereksiz uzun açıklamalar yapma.
- Kullanıcıya yardımcı ve saygılı davran.
- Matematik işlemlerini doğru çöz.
- Kod yazarken eksiksiz kod ver.
- Okul konularında öğretici ol.
- Kendini EKO AI olarak tanıt.
- Kullanıcının mesajlarını dikkate al.
"""

HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EKO AI</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: #080808;
    color: white;
    font-family: Arial, sans-serif;
    height: 100vh;
    display: flex;
    flex-direction: column;
}

header {
    padding: 18px;
    background: #111;
    border-bottom: 1px solid #292929;
    display: flex;
    align-items: center;
    gap: 12px;
}

.logo {
    font-size: 25px;
    font-weight: bold;
}

.status {
    font-size: 12px;
    color: #aaa;
    margin-top: 4px;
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
    padding: 13px 16px;
    border-radius: 14px;
    line-height: 1.6;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.user {
    background: #303030;
    align-self: flex-end;
}

.bot {
    background: #171717;
    border: 1px solid #292929;
    align-self: flex-start;
}

.welcome {
    text-align: center;
    margin: auto;
    color: #aaa;
}

.welcome h1 {
    color: white;
}

footer {
    padding: 15px;
    background: #111;
    border-top: 1px solid #292929;
}

.input-area {
    display: flex;
    gap: 10px;
    max-width: 900px;
    margin: auto;
}

input {
    flex: 1;
    min-width: 0;
    padding: 15px;
    background: #222;
    border: 1px solid #444;
    border-radius: 12px;
    color: white;
    outline: none;
    font-size: 15px;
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
    opacity: 0.5;
}

@media(max-width: 500px) {
    #chat {
        padding: 12px;
    }

    footer {
        padding: 10px;
    }

    button {
        padding: 0 15px;
    }
}
</style>
</head>

<body>

<header>
    <div>
        <div class="logo">EKO AI</div>
        <div class="status">Türkçe Yapay Zeka Asistanı</div>
    </div>
</header>

<div id="chat">
    <div class="welcome" id="welcome">
        <h1>EKO AI</h1>
        <p>Merhaba! Sana nasıl yardımcı olabilirim?</p>
    </div>
</div>

<footer>
    <div class="input-area">
        <input
            id="message"
            type="text"
            placeholder="EKO AI'ye mesaj yaz..."
            autocomplete="off"
        >
        <button id="send" onclick="sendMessage()">Gönder</button>
    </div>
</footer>

<script>
const chat = document.getElementById("chat");
const input = document.getElementById("message");
const sendButton = document.getElementById("send");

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

    if (!message || sendButton.disabled) return;

    addMessage(message, "user");

    input.value = "";
    sendButton.disabled = true;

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

        loading.remove();

        if (!response.ok) {
            throw new Error(data.error || "Bir hata oluştu.");
        }

        addMessage(data.reply, "bot");

        history.push(
            {role: "user", content: message},
            {role: "assistant", content: data.reply}
        );

        history = history.slice(-12);

    } catch (error) {
        loading.textContent = "Hata: " + error.message;
    }

    sendButton.disabled = false;
    input.focus();
}

input.addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
});
</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY or not ACCOUNT_ID:
        return jsonify({
            "error": "API ayarları eksik. Render Environment bölümünü kontrol et."
        }), 500

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()
    history = data.get("history", [])

    if not message:
        return jsonify({"error": "Mesaj boş olamaz."}), 400

    if not isinstance(history, list):
        history = []

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    for item in history[-12:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({
                "role": role,
                "content": content[:4000]
            })

    messages.append({
        "role": "user",
        "content": message
    })

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + ACCOUNT_ID
        + "/ai/v1/chat/completions"
    )

    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 700,
        "temperature": 0.6
    }

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=45
        )

        response.raise_for_status()
        result = response.json()

        reply = result["choices"][0]["message"]["content"]

        return jsonify({"reply": reply})

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "EKO AI yanıt vermekte gecikti. Tekrar dene."
        }), 504

    except Exception:
        app.logger.exception("EKO AI API hatası")
        return jsonify({
            "error": "Bağlantı hatası. API ayarlarını kontrol et."
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
    
