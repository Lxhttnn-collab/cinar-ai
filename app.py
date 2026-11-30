
import os
import re
import uuid
import hashlib
import logging
import requests

from flask import Flask, request, jsonify, render_template_string, session
from supabase import create_client

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "eko-ai-development-secret")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("EKO")

# ---------------- CONFIG ----------------

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
AI_API_KEY = os.getenv("AI_API_KEY")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

AI_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/v1/chat/completions"
    if ACCOUNT_ID else None
)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

db = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        db = create_client(SUPABASE_URL, SUPABASE_KEY)
        logger.info("Supabase bağlantısı hazır.")
    except Exception:
        logger.exception("Supabase bağlantısı kurulamadı.")

# ---------------- LANGUAGE ----------------

SYSTEM_PROMPT = """
Senin adın EKO AI.

ÇOK ÖNEMLİ DİL KURALLARI:

1. HER ZAMAN TÜRKÇE CEVAP VER.
2. Kullanıcı başka bir dil istemedikçe Türkçe kullan.
3. Farsça, Arapça veya başka bir dile kendiliğinden geçme.
4. Kullanıcı Türkçe yazıyorsa Türkçe cevapla.
5. Türkçe karakterleri doğru kullan: ç, ğ, ı, İ, ö, ş, ü.
6. Cevaplarını anlaşılır, doğal ve yardımcı olacak şekilde yaz.
7. Kullanıcı başka dilde yazsa bile varsayılan olarak Türkçe cevap ver.
8. Sadece kullanıcı açıkça başka bir dil isterse o dile geç.

KİMLİK:

- Adın EKO AI.
- Kurucunun adı Çınar.
- Çınar, EKO AI'nin kurucusudur.
- Kendini ChatGPT olarak tanıtma.
- Kullanıcıya EKO AI olduğunu söyle.

GENEL DAVRANIŞ:

- Soruları doğrudan cevapla.
- Bilmediğin konularda uydurma bilgi verme.
- Yemek tariflerinde malzemeleri ve yapılışını açıkla.
- Kodlama sorularında çalışan ve anlaşılır örnekler ver.
- Gerektiğinde adım adım anlat.
- Kullanıcıyla doğal ve saygılı konuş.
"""

# ---------------- MEMORY ----------------

def get_owner_id():
    if "eko_owner_id" not in session:
        session["eko_owner_id"] = str(uuid.uuid4())
    return session["eko_owner_id"]


def load_memories(owner_id):
    if db is None:
        return []

    try:
        result = (
            db.table("eko_memories")
            .select("memory_value")
            .eq("owner_id", owner_id)
            .execute()
        )

        return [
            item["memory_value"]
            for item in (result.data or [])
            if item.get("memory_value")
        ]

    except Exception:
        logger.exception("Hafıza okunamadı.")
        return []


def save_memory(owner_id, value):
    if db is None:
        return False

    try:
        memory_key = hashlib.sha256(
            value.lower().encode("utf-8")
        ).hexdigest()

        db.table("eko_memories").upsert(
            {
                "owner_id": owner_id,
                "memory_key": memory_key,
                "memory_value": value
            },
            on_conflict="owner_id,memory_key"
        ).execute()

        return True

    except Exception:
        logger.exception("Hafızaya kayıt yapılamadı.")
        return False


def extract_memory(message):
    patterns = [
        r"^hatırla\s*:\s*(.+)",
        r"^unutma\s*:\s*(.+)",
        r"^bunu hatırla\s*:\s*(.+)",
        r"^aklında tut\s*:\s*(.+)"
    ]

    for pattern in patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return None


# ---------------- AI CONNECTION ----------------

def contains_persian(text):
    """
    Farsça ve Arap alfabesi karakterlerini kontrol eder.
    Türkçe metinlerde bu karakterler normalde bulunmaz.
    """
    if not text:
        return False

    arabic_chars = re.findall(r"[\u0600-\u06FF]", text)

    return len(arabic_chars) >= 3


def ask_cloudflare(messages):
    if not AI_API_KEY or not AI_URL:
        raise RuntimeError(
            "AI_API_KEY veya CLOUDFLARE_ACCOUNT_ID eksik."
        )

    response = requests.post(
        AI_URL,
        headers={
            "Authorization": f"Bearer {AI_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "messages": messages,
            "max_tokens": 1200
        },
        timeout=110
    )

    response.raise_for_status()
    data = response.json()

    result = data.get("result", {})

    answer = result.get("response")

    if not answer:
        choices = data.get("choices", [])
        if choices:
            answer = choices[0].get("message", {}).get("content")

    if not answer:
        raise RuntimeError("AI boş cevap döndürdü.")

    return str(answer).strip()


def generate_answer(messages):
    answer = ask_cloudflare(messages)

    # Farsça/Arabî karakter algılanırsa Türkçe tekrar dene.
    if contains_persian(answer):
        logger.warning("Türkçe dışı karakter algılandı. Tekrar deneniyor.")

        retry_messages = messages + [
            {
                "role": "assistant",
                "content": answer
            },
            {
                "role": "user",
                "content": (
                    "Önceki cevabın yanlış dildeydi. "
                    "Aynı soruyu yalnızca doğal Türkçe ile cevapla. "
                    "Farsça veya Arapça karakter kullanma."
                )
            }
        ]

        answer = ask_cloudflare(retry_messages)

    # İkinci cevapta da sorun varsa yanlış dilde cevap gösterme.
    if contains_persian(answer):
        return "Şu anda Türkçe cevap oluşturamadım. Lütfen aynı soruyu tekrar gönder."

    return answer


# ---------------- WEBSITE ----------------

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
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
    overflow: hidden;
}

.app {
    display: flex;
    height: 100vh;
}

.sidebar {
    width: 260px;
    background: #111;
    border-right: 1px solid #292929;
    padding: 20px;
    display: flex;
    flex-direction: column;
}

.logo {
    font-size: 25px;
    font-weight: bold;
    margin-bottom: 28px;
}

.logo span {
    color: #999;
}

.new-chat {
    background: white;
    color: black;
    border: none;
    border-radius: 10px;
    padding: 13px;
    cursor: pointer;
    font-weight: bold;
    margin-bottom: 20px;
}

.history-title {
    color: #888;
    font-size: 12px;
    margin-bottom: 10px;
}

.history {
    overflow-y: auto;
    flex: 1;
}

.history-item {
    padding: 11px;
    border-radius: 8px;
    color: #ccc;
    font-size: 13px;
    cursor: pointer;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
}

.history-item:hover {
    background: #252525;
}

.profile {
    border-top: 1px solid #292929;
    padding-top: 15px;
    color: #aaa;
    font-size: 13px;
}

.main {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-width: 0;
}

.topbar {
    height: 65px;
    border-bottom: 1px solid #222;
    display: flex;
    align-items: center;
    padding: 0 22px;
    font-weight: bold;
}

.menu {
    display: none;
    background: none;
    border: none;
    color: white;
    font-size: 24px;
    margin-right: 12px;
}

.messages {
    flex: 1;
    overflow-y: auto;
    padding: 30px 18px;
}

.welcome {
    text-align: center;
    margin: 13vh auto 30px;
    max-width: 600px;
}

.welcome h1 {
    font-size: 37px;
}

.welcome p {
    color: #999;
}

.message {
    max-width: 850px;
    margin: 18px auto;
    line-height: 1.7;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.user {
    background: #202020;
    padding: 14px 17px;
    border-radius: 14px;
    width: fit-content;
    max-width: 85%;
    margin-left: auto;
}

.bot {
    padding: 12px 4px;
}

.bot-name {
    color: #aaa;
    font-weight: bold;
    font-size: 13px;
    margin-bottom: 7px;
}

.input-area {
    padding: 15px 18px 23px;
    width: 100%;
    max-width: 900px;
    margin: auto;
}

.input-box {
    display: flex;
    background: #171717;
    border: 1px solid #383838;
    border-radius: 15px;
    padding: 8px;
    gap: 8px;
}

textarea {
    flex: 1;
    resize: none;
    background: transparent;
    border: none;
    outline: none;
    color: white;
    padding: 12px;
    font-size: 16px;
    min-height: 45px;
    max-height: 150px;
}

.send {
    width: 45px;
    height: 45px;
    border: none;
    border-radius: 11px;
    background: white;
    color: black;
    cursor: pointer;
    font-size: 19px;
}

.send:disabled {
    opacity: .5;
    cursor: wait;
}

.note {
    color: #666;
    text-align: center;
    font-size: 11px;
    margin-top: 10px;
}

@media(max-width:700px) {
    .sidebar {
        display: none;
        position: fixed;
        z-index: 5;
        height: 100%;
        width: 270px;
    }

    .sidebar.open {
        display: flex;
    }

    .menu {
        display: block;
    }

    .welcome h1 {
        font-size: 29px;
    }

    .messages {
        padding: 15px;
    }

    .input-area {
        padding: 10px;
    }
}
</style>
</head>

<body>
<div class="app">

<aside class="sidebar" id="sidebar">
    <div class="logo">EKO <span>AI</span></div>

    <button class="new-chat" onclick="newChat()">
        + Yeni sohbet
    </button>

    <div class="history-title">SOHBETLER</div>
    <div class="history" id="history"></div>

    <div class="profile">EKO AI PRO · Türkçe</div>
</aside>

<main class="main">
    <header class="topbar">
        <button class="menu" onclick="toggleMenu()">☰</button>
        EKO AI
    </header>

    <section class="messages" id="messages">
        <div class="welcome" id="welcome">
            <h1>Merhaba, ben EKO AI.</h1>
            <p>Bugün sana nasıl yardımcı olabilirim?</p>
        </div>
    </section>

    <div class="input-area">
        <div class="input-box">
            <textarea id="prompt"
                placeholder="EKO AI'ye bir şey sor..."
                rows="1"></textarea>

            <button class="send" id="send" onclick="sendMessage()">➤</button>
        </div>

        <div class="note">
            EKO AI bazen hata yapabilir. Önemli bilgileri kontrol et.
        </div>
    </div>
</main>

</div>

<script>
const messages = document.getElementById("messages");
const promptBox = document.getElementById("prompt");
const sendButton = document.getElementById("send");
const historyBox = document.getElementById("history");

let chats = JSON.parse(localStorage.getItem("eko_chats") || "[]");
let activeChat = null;
let chatHistory = [];

function saveChats() {
    localStorage.setItem("eko_chats", JSON.stringify(chats));
}

function newChat() {
    activeChat = Date.now().toString();
    chatHistory = [];

    messages.innerHTML = `
        <div class="welcome" id="welcome">
            <h1>Merhaba, ben EKO AI.</h1>
            <p>Bugün sana nasıl yardımcı olabilirim?</p>
        </div>
    `;

    document.getElementById("sidebar").classList.remove("open");
}

function toggleMenu() {
    document.getElementById("sidebar").classList.toggle("open");
}

function addMessage(role, content) {
    const welcome = document.getElementById("welcome");
    if (welcome) welcome.remove();

    const div = document.createElement("div");
    div.className = "message " + (role === "user" ? "user" : "bot");

    if (role === "assistant") {
        const name = document.createElement("div");
        name.className = "bot-name";
        name.textContent = "EKO AI";
        div.appendChild(name);
    }

    const text = document.createElement("div");
    text.textContent = content;
    div.appendChild(text);

    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;

    return text;
}

function updateHistory() {
    historyBox.innerHTML = "";

    chats.slice().reverse().forEach(chat => {
        const item = document.createElement("div");
        item.className = "history-item";
        item.textContent = chat.title || "Yeni sohbet";
        item.onclick = () => openChat(chat.id);
        historyBox.appendChild(item);
    });
}

function openChat(id) {
    const chat = chats.find(c => c.id === id);
    if (!chat) return;

    activeChat = id;
    chatHistory = [...chat.messages];

    messages.innerHTML = "";

    if (chatHistory.length === 0) {
        newChat();
        return;
    }

    chatHistory.forEach(m => addMessage(m.role, m.content));
    document.getElementById("sidebar").classList.remove("open");
}

async function sendMessage() {
    const text = promptBox.value.trim();
    if (!text || sendButton.disabled) return;

    if (!activeChat) activeChat = Date.now().toString();

    promptBox.value = "";
    promptBox.style.height = "45px";

    addMessage("user", text);
    chatHistory.push({role: "user", content: text});

    sendButton.disabled = true;
    const loading = addMessage("assistant", "EKO düşünüyor...");

    try {
        const response = await fetch("/chat", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                message: text,
                history: chatHistory.slice(-16, -1)
            })
        });

        const data = await response.json();

        if (!response.ok || !data.reply) {
            throw new Error(data.error || "Bir hata oluştu.");
        }

        loading.textContent = data.reply;
        chatHistory.push({role: "assistant", content: data.reply});

        let chat = chats.find(c => c.id === activeChat);

        if (!chat) {
            chat = {
                id: activeChat,
                title: text.slice(0, 35),
                messages: []
            };
            chats.push(chat);
        }

        chat.messages = [...chatHistory];
        saveChats();
        updateHistory();

    } catch (error) {
        loading.textContent = "Hata: " + error.message;
    }

    sendButton.disabled = false;
    promptBox.focus();
}

promptBox.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});

promptBox.addEventListener("input", () => {
    promptBox.style.height = "45px";
    promptBox.style.height = Math.min(promptBox.scrollHeight, 150) + "px";
});

updateHistory();
</script>
</body>
</html>
"""


# ---------------- ROUTES ----------------

@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "name": "EKO AI",
        "language": "Turkish",
        "memory": db is not None,
        "model": MODEL
    })


@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True) or {}

        message = str(data.get("message", "")).strip()

        if not message:
            return jsonify({"error": "Lütfen bir mesaj yaz."}), 400

        if len(message) > 12000:
            return jsonify({"error": "Mesaj çok uzun."}), 400

        owner_id = get_owner_id()

        # Açıkça hatırlatılan bilgiyi kaydet.
        memory_text = extract_memory(message)

        if memory_text:
            saved = save_memory(owner_id, memory_text)

            if saved:
                return jsonify({
                    "reply": "Tamam! Bu bilgiyi hafızama kaydettim."
                })

            return jsonify({
                "reply": "Bu bilgiyi şu anda hafızama kaydedemedim."
            })

        memories = load_memories(owner_id)

        system_text = SYSTEM_PROMPT

        if memories:
            system_text += (
                "\n\nKULLANICININ KAYITLI HAFIZASI:\n"
                + "\n".join("- " + m for m in memories[:30])
            )

        conversation = [
            {"role": "system", "content": system_text}
        ]

        history = data.get("history", [])

        if isinstance(history, list):
            for item in history[-16:]:
                if not isinstance(item, dict):
                    continue

                role = item.get("role")
                content = item.get("content")

                if role in ("user", "assistant") and isinstance(content, str):
                    conversation.append({
                        "role": role,
                        "content": content[:6000]
                    })

        conversation.append({
            "role": "user",
            "content": message
        })

        answer = generate_answer(conversation)

        return jsonify({"reply": answer})

    except requests.exceptions.Timeout:
        logger.exception("AI zaman aşımına uğradı.")
        return jsonify({
            "error": "EKO biraz geç cevap veriyor. Tekrar dener misin?"
        }), 504

    except requests.exceptions.HTTPError as error:
        logger.exception("Cloudflare HTTP hatası.")
        return jsonify({
            "error": "AI bağlantı hatası. Render Logs bölümünü kontrol et."
        }), 502

    except Exception:
        logger.exception("Chat hatası.")
        return jsonify({
            "error": "Bir sunucu hatası oluştu. Render Logs bölümünü kontrol et."
        }), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000))
    )
