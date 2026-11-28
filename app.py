
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NOVA AI</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0; background: #080808; color: white;
    font-family: Arial, sans-serif; height: 100vh; height: 100dvh;
    display: flex;
}
.sidebar {
    width: 240px; background: #111;
    border-right: 1px solid #292929; padding: 22px;
}
.logo { font-size: 27px; font-weight: bold; letter-spacing: 2px; }
.newchat {
    width: 100%; margin-top: 30px; padding: 14px;
    background: white; color: black; border: none;
    border-radius: 10px; font-weight: bold; cursor: pointer;
}
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
header {
    padding: 20px; background: #111;
    border-bottom: 1px solid #292929; font-weight: bold;
}
.status { color: #aaa; font-size: 12px; margin-left: 8px; }
#messages { flex: 1; overflow-y: auto; padding: 25px; }
.welcome { text-align: center; margin-top: 15vh; }
.welcome h1 { font-size: 45px; letter-spacing: 3px; }
.welcome p { color: #aaa; }
.message {
    max-width: 800px; margin: 15px auto; padding: 17px;
    border-radius: 14px; line-height: 1.7; white-space: pre-wrap;
    overflow-wrap: anywhere; text-align: left; direction: ltr;
}
.user { background: #292929; }
.ai { background: #151515; border: 1px solid #303030; }
footer {
    padding: 20px; background: #111;
    border-top: 1px solid #292929;
}
form { display: flex; max-width: 850px; margin: auto; gap: 12px; }
input {
    flex: 1; min-width: 0; height: 58px; padding: 16px;
    font-size: 17px; background: #222; color: white;
    border: 1px solid #444; border-radius: 14px;
    outline: none; direction: ltr; text-align: left;
}
input:focus { border-color: white; }
.send {
    min-width: 90px; padding: 12px; background: white;
    color: black; border: none; border-radius: 14px;
    font-weight: bold; cursor: pointer;
}
button:hover { opacity: .85; }
button:disabled { opacity: .5; cursor: wait; }

@media(max-width:600px) {
    body { flex-direction: column; }
    .sidebar {
        width: 100%; padding: 12px 16px; display: flex;
        align-items: center; justify-content: space-between;
        border-right: none; border-bottom: 1px solid #292929;
    }
    .logo { font-size: 22px; }
    .newchat { width: auto; margin: 0; padding: 11px 15px; }
    header { padding: 14px; font-size: 15px; }
    #messages { padding: 12px; }
    .welcome { margin-top: 12vh; }
    .welcome h1 { font-size: 34px; }
    .message { padding: 14px; font-size: 16px; }
    footer {
        padding: 12px;
        padding-bottom: max(12px, env(safe-area-inset-bottom));
    }
    form { gap: 8px; }
    input { height: 62px; font-size: 18px; padding: 14px; }
    .send { min-width: 75px; font-size: 14px; }
}
</style>
</head>
<body>

<aside class="sidebar">
    <div class="logo">NOVA AI</div>
    <button class="newchat" onclick="newChat()">+ Yeni sohbet</button>
</aside>

<main class="main">
<header>
    NOVA AI <span class="status">● Çevrimiçi</span>
</header>

<div id="messages">
    <div class="welcome" id="welcome">
        <h1>NOVA AI</h1>
        <p>Merhaba! Sana nasıl yardımcı olabilirim?</p>
    </div>
</div>

<footer>
<form id="chatForm">
    <input id="msg" dir="ltr" placeholder="Mesajını buraya yaz..."
           autocomplete="off" required>
    <button class="send" id="sendBtn" type="submit">Gönder</button>
</form>
</footer>
</main>

<script>
const messages = document.getElementById("messages");
const input = document.getElementById("msg");
const sendBtn = document.getElementById("sendBtn");

let history = [];

function addMessage(text, type) {
    document.getElementById("welcome")?.remove();
    const div = document.createElement("div");
    div.className = "message " + type;
    div.textContent = text;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
}

document.getElementById("chatForm").addEventListener("submit", async e => {
    e.preventDefault();

    const text = input.value.trim();
    if (!text || sendBtn.disabled) return;

    input.value = "";
    addMessage(text, "user");
    history.push({role: "user", content: text});

    const reply = addMessage("NOVA AI düşünüyor...", "ai");
    sendBtn.disabled = true;

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({messages: history})
        });

        const data = await response.json();

        if (!response.ok) {
            reply.textContent = data.error || "Bir bağlantı sorunu oluştu.";
            history.pop();
        } else {
            reply.textContent = data.reply;
            history.push({role: "assistant", content: data.reply});
        }
    } catch (error) {
        reply.textContent = "Sunucuya bağlanılamadı. Tekrar dene.";
        history.pop();
    } finally {
        sendBtn.disabled = false;
        input.focus();
    }
});

function newChat() {
    history = [];
    messages.innerHTML = `
        <div class="welcome" id="welcome">
            <h1>NOVA AI</h1>
            <p>Merhaba! Sana nasıl yardımcı olabilirim?</p>
        </div>
    `;
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "Lütfen bir mesaj yaz."}), 400

    adres = os.environ.get("AI_API_URL", "").strip()
    anahtar = os.environ.get("AI_API_KEY", "").strip()

    if not adres or not anahtar:
        return jsonify({
            "error": "API ayarları eksik. Render Environment ayarlarını kontrol et."
        }), 503

    temiz_mesajlar = [{
        "role": "system",
        "content": "Sen NOVA AI adlı yardımcı bir yapay zekâsın. Türkçe, anlaşılır ve yardımcı cevaplar ver."
    }]

    for item in messages[-20:]:
        if (
            isinstance(item, dict)
            and item.get("role") in ("user", "assistant")
            and isinstance(item.get("content"), str)
        ):
            temiz_mesajlar.append({
                "role": item["role"],
                "content": item["content"][:8000]
            })

    try:
        cevap = requests.post(
            adres,
            headers={
                "Authorization": f"Bearer {anahtar}",
                "Content-Type": "application/json"
            },
            json={
                "model": "@cf/meta/llama-3.1-8b-instruct",
                "messages": temiz_mesajlar,
                "max_tokens": 700
            },
            timeout=120
        )

        if not cevap.ok:
            return jsonify({
                "error": f"Cloudflare API hatası ({cevap.status_code}). API adresini, token izinlerini ve model erişimini kontrol et."
            }), 502

        veri = cevap.json()
        metin = veri.get("choices", [{}])[0].get("message", {}).get("content")

        if not metin:
            return jsonify({"error": "Yapay zekâ boş cevap döndürdü."}), 502

        return jsonify({"reply": metin})

    except requests.Timeout:
        return jsonify({"error": "Yanıt gecikti. Biraz sonra tekrar dene."}), 504
    except requests.RequestException:
        return jsonify({"error": "Cloudflare sunucusuna bağlanılamadı."}), 502
    except (ValueError, KeyError, IndexError):
        return jsonify({"error": "Yapay zekâdan beklenmeyen cevap geldi."}), 502

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
