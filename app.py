import os
import requests
from flask import Flask, jsonify, render_template_string, request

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
    font-family: Arial, sans-serif; height: 100dvh;
    display: flex;
}
.sidebar {
    width: 230px; background: #111;
    border-right: 1px solid #292929; padding: 20px;
}
.logo { font-size: 26px; font-weight: bold; letter-spacing: 2px; }
.newchat {
    width: 100%; margin-top: 25px; padding: 13px;
    background: white; color: black; border: 0;
    border-radius: 10px; font-weight: bold; cursor: pointer;
}
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
header {
    padding: 18px; background: #111;
    border-bottom: 1px solid #292929; font-weight: bold;
}
.status { color: #aaa; font-size: 12px; margin-left: 8px; }
#messages { flex: 1; overflow-y: auto; padding: 22px; }
.welcome { text-align: center; margin-top: 15vh; }
.welcome h1 { font-size: 42px; letter-spacing: 3px; }
.welcome p { color: #aaa; }
.message {
    max-width: 800px; margin: 15px auto; padding: 16px;
    border-radius: 14px; line-height: 1.7;
    white-space: pre-wrap; overflow-wrap: anywhere;
}
.user { background: #292929; }
.ai { background: #151515; border: 1px solid #303030; }
footer {
    padding: 16px; background: #111;
    border-top: 1px solid #292929;
}
form { display: flex; max-width: 850px; margin: auto; gap: 10px; }
input {
    flex: 1; min-width: 0; height: 56px; padding: 14px;
    font-size: 17px; background: #222; color: white;
    border: 1px solid #444; border-radius: 12px;
}
.send {
    min-width: 85px; background: white; color: black;
    border: 0; border-radius: 12px; font-weight: bold;
    cursor: pointer;
}
button:disabled { opacity: .5; }
@media(max-width:600px) {
    body { flex-direction: column; }
    .sidebar {
        width: 100%; padding: 11px 15px;
        display: flex; align-items: center;
        justify-content: space-between;
    }
    .logo { font-size: 21px; }
    .newchat { width: auto; margin: 0; padding: 10px; }
    header { padding: 13px; }
    #messages { padding: 12px; }
    .welcome { margin-top: 12vh; }
    .welcome h1 { font-size: 34px; }
    footer { padding: 10px; }
    input { height: 58px; font-size: 16px; }
    .send { min-width: 72px; }
}
</style>
</head>
<body>
<aside class="sidebar">
    <div class="logo">NOVA AI</div>
    <button class="newchat" onclick="newChat()">+ Yeni sohbet</button>
</aside>

<main class="main">
<header>NOVA AI <span class="status">● Çevrimiçi</span></header>

<div id="messages">
    <div class="welcome" id="welcome">
        <h1>NOVA AI</h1>
        <p>Merhaba! Sana nasıl yardımcı olabilirim?</p>
    </div>
</div>

<footer>
<form id="chatForm">
    <input id="msg" placeholder="Mesajını buraya yaz..." autocomplete="off">
    <button class="send" id="sendBtn" type="submit">Gönder</button>
</form>
</footer>
</main>

<script>
const messagesBox = document.getElementById("messages");
const inputBox = document.getElementById("msg");
const sendButton = document.getElementById("sendBtn");

let chatHistory = [];

function addMessage(text, type) {
    document.getElementById("welcome")?.remove();
    const div = document.createElement("div");
    div.className = "message " + type;
    div.textContent = text;
    messagesBox.appendChild(div);
    messagesBox.scrollTop = messagesBox.scrollHeight;
    return div;
}

document.getElementById("chatForm").addEventListener("submit", async function(event) {
    event.preventDefault();

    const message = inputBox.value.trim();
    if (!message || sendButton.disabled) return;

    inputBox.value = "";
    addMessage(message, "user");

    chatHistory.push({role: "user", content: message});

    const replyBox = addMessage("NOVA AI düşünüyor...", "ai");
    sendButton.disabled = true;

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({messages: chatHistory})
        });

        const data = await response.json();

        if (!response.ok) {
            replyBox.textContent = data.error || "Bir hata oluştu.";
            chatHistory.pop();
        } else {
            replyBox.textContent = data.reply;
            chatHistory.push({role: "assistant", content: data.reply});
        }
    } catch (error) {
        replyBox.textContent = "Sunucuya bağlanılamadı.";
        chatHistory.pop();
    } finally {
        sendButton.disabled = false;
        inputBox.focus();
    }
});

function newChat() {
    chatHistory = [];
    messagesBox.innerHTML = `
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
  messages = data.get("messages")

  if not isinstance(messages, list) or not messages:
    return jsonify({"error": "Mesaj alınamadı."}), 400

  api_url = os.environ.get("AI_API_URL", "").strip()
  api_key = os.environ.get("AI_API_KEY", "").strip()

  if not api_url or not api_key:
    return jsonify({"error": "Render API ayarları eksik."}), 503

  clean_messages = [{
      "role": "system",
      "content": (
          "Sen NOVA AI adlı yardımcı bir yapay zekâsın. Türkçe ve anlaşılır"
          " cevaplar ver."
      ),
  }]

  for item in messages[-20:]:
    if isinstance(item, dict):
      role = item.get("role")
      content = item.get("content")
      if role in ("user", "assistant") and isinstance(content, str):
        clean_messages.append({"role": role, "content": content[:8000]})

  if len(clean_messages) == 1:
    return jsonify({"error": "Geçerli mesaj bulunamadı."}), 400

  try:
    response = requests.post(
        api_url,
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
        },
        json={
            "model": "@cf/meta/llama-3.1-8b-instruct",
            "messages": clean_messages,
            "max_tokens": 700,
        },
        timeout=120,
    )

    if not response.ok:
      return jsonify({"error": "AI API hatası: " + str(response.status_code)}), 502

    result = response.json()

    # Güvenli yanıt okuma (Hem OpenAI formatı hem Cloudflare uyumlu)
    reply = None
    if isinstance(result, dict):
      try:
        reply = result["choices"][0]["message"]["content"]
      except (KeyError, IndexError, TypeError):
        pass

      if not reply:
        try:
          reply = result["result"]["response"]
        except (KeyError, TypeError):
          pass

    if not isinstance(reply, str) or not reply.strip():
      return jsonify({"error": "Yapay zekâ boş cevap verdi."}), 502

    return jsonify({"reply": reply})

  except requests.Timeout:
    return jsonify({"error": "Yanıt zaman aşımına uğradı."}), 504
  except requests.RequestException:
    return jsonify({"error": "Cloudflare bağlantı hatası."}), 502
  except (ValueError, KeyError, IndexError, TypeError):
    return jsonify({"error": "API cevabı okunamadı."}), 502


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
