
import os
import re
import uuid
import hashlib
import logging
import requests

from flask import Flask, request, jsonify, render_template_string, session
from supabase import create_client

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "eko-development-key")

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("EKO")

# CONFIG
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
AI_API_KEY = os.getenv("AI_API_KEY")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

AI_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}"
    f"/ai/v1/chat/completions"
    if ACCOUNT_ID else None
)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

db = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        db = create_client(SUPABASE_URL, SUPABASE_KEY)
        log.info("Supabase hazır.")
    except Exception:
        log.exception("Supabase bağlantı hatası.")

# TÜRKÇE ZORUNLU SİSTEM TALİMATI
SYSTEM_PROMPT = """
Sen EKO AI'sin.

ÇOK ÖNEMLİ:
- Her zaman TÜRKÇE konuş.
- Türkçe Latin alfabesini kullan.
- Farsça, Arapça, Urduca veya başka alfabeler kullanma.
- Kullanıcı başka dilde yazsa bile Türkçe cevap ver.
- Yalnızca kullanıcı açıkça çeviri veya başka dil isterse istisna yap.
- Türkçe karakterleri doğru kullan: ç, ğ, ı, İ, ö, ş, ü.

KİMLİĞİN:
- Adın EKO AI.
- Kurucunun adı Çınar.
- Çınar, EKO AI'nin kurucusudur.
- Kendini ChatGPT olarak tanıtma.

DAVRANIŞ:
- Doğal, anlaşılır ve yardımcı ol.
- Sorulara doğrudan cevap ver.
- Bilmediğin bilgileri uydurma.
- Tariflerde malzemeleri ve yapılışı anlat.
- Kodlama sorularında çalışan örnekler sun.
"""

# MEMORY
def owner_id():
    if "eko_owner" not in session:
        session["eko_owner"] = str(uuid.uuid4())
    return session["eko_owner"]


def load_memories(user_id):
    if db is None:
        return []

    try:
        result = (
            db.table("eko_memories")
            .select("memory_value")
            .eq("owner_id", user_id)
            .execute()
        )
        return [
            x["memory_value"]
            for x in (result.data or [])
            if x.get("memory_value")
        ]
    except Exception:
        log.exception("Hafıza okunamadı.")
        return []


def save_memory(user_id, value):
    if db is None:
        return False

    try:
        key = hashlib.sha256(
            value.lower().encode("utf-8")
        ).hexdigest()

        db.table("eko_memories").upsert(
            {
                "owner_id": user_id,
                "memory_key": key,
                "memory_value": value
            },
            on_conflict="owner_id,memory_key"
        ).execute()

        return True
    except Exception:
        log.exception("Hafıza kaydedilemedi.")
        return False


def get_memory_command(message):
    match = re.match(
        r"^(hatırla|unutma|aklında tut)\s*:\s*(.+)$",
        message.strip(),
        re.IGNORECASE
    )
    return match.group(2).strip() if match else None


# AI
def ask_ai(messages):
    if not AI_API_KEY or not AI_URL:
        raise RuntimeError("Cloudflare ayarları eksik.")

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

    answer = data.get("result", {}).get("response")

    if not answer:
        choices = data.get("choices", [])
        if choices:
            answer = choices[0].get("message", {}).get("content")

    if not answer:
        raise RuntimeError("Model boş cevap verdi.")

    return str(answer).strip()


def has_foreign_script(text):
    # Farsça/Arapça/Urduca yazı karakterlerini kontrol eder.
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F]", text))


def generate_answer(messages):
    messages[0]["content"] += """
SON DİL KONTROLÜ:
Cevabın yalnızca Türkçe olmalı.
Farsça veya Arapça alfabesi kullanma.
Türkçe Latin harfleriyle cevap ver.
"""

    answer = ask_ai(messages)

    if has_foreign_script(answer):
        log.warning("Türkçe dışı alfabe algılandı.")

        retry = [
            {
                "role": "system",
                "content": """
Yalnızca Türkçe konuşan bir asistansın.
Farsça ve Arapça karakter kullanman yasaktır.
Türkçe Latin alfabesiyle doğal cevap ver.
"""
            },
            {
                "role": "user",
                "content": messages[-1]["content"]
            }
        ]

        answer = ask_ai(retry)

    if has_foreign_script(answer):
        return "Türkçe cevap oluştururken bir sorun yaşadım. Lütfen tekrar dener misin?"

    return answer


# WEBSITE
HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#080808;color:white;font-family:Arial;height:100vh;overflow:hidden}
.app{display:flex;height:100vh}
.sidebar{width:260px;background:#111;border-right:1px solid #292929;padding:20px;display:flex;flex-direction:column}
.logo{font-size:26px;font-weight:bold;margin-bottom:28px}
.logo span{color:#999}
.new{background:white;color:black;border:0;border-radius:10px;padding:13px;cursor:pointer;font-weight:bold}
.heading{color:#888;font-size:12px;margin:25px 0 10px}
.history{flex:1;overflow:auto}
.history-item{padding:12px;border-radius:8px;color:#ccc;cursor:pointer;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.history-item:hover{background:#252525}
.profile{border-top:1px solid #292929;padding-top:15px;color:#aaa;font-size:13px}
.main{flex:1;display:flex;flex-direction:column;min-width:0}
.top{height:65px;border-bottom:1px solid #222;display:flex;align-items:center;padding:0 22px;font-weight:bold}
.menu{display:none;background:none;color:white;border:0;font-size:24px;margin-right:12px}
.messages{flex:1;overflow:auto;padding:25px 18px}
.welcome{text-align:center;margin:13vh auto 30px}
.welcome h1{font-size:37px}
.welcome p{color:#999}
.message{max-width:850px;margin:18px auto;line-height:1.7;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#202020;padding:14px 17px;border-radius:14px;width:fit-content;max-width:85%;margin-left:auto}
.bot{padding:12px 4px}
.botname{color:#aaa;font-weight:bold;font-size:13px;margin-bottom:7px}
.inputarea{padding:15px 18px 23px;width:100%;max-width:900px;margin:auto}
.inputbox{display:flex;background:#171717;border:1px solid #383838;border-radius:15px;padding:8px;gap:8px}
textarea{flex:1;resize:none;background:transparent;border:0;outline:0;color:white;padding:12px;font-size:16px;min-height:45px;max-height:150px}
.send{width:45px;height:45px;border:0;border-radius:11px;background:white;color:black;cursor:pointer;font-size:19px}
.send:disabled{opacity:.5}
.note{text-align:center;color:#666;font-size:11px;margin-top:10px}
@media(max-width:700px){
.sidebar{display:none;position:fixed;z-index:5;height:100%;width:270px}
.sidebar.open{display:flex}
.menu{display:block}
.welcome h1{font-size:29px}
.messages{padding:15px}
.inputarea{padding:10px}
}
</style>
</head>
<body>
<div class="app">
<aside class="sidebar" id="sidebar">
<div class="logo">EKO <span>AI</span></div>
<button class="new" onclick="newChat()">+ Yeni sohbet</button>
<div class="heading">SOHBETLER</div>
<div class="history" id="history"></div>
<div class="profile">EKO AI PRO · Türkçe</div>
</aside>

<main class="main">
<header class="top">
<button class="menu" onclick="toggleMenu()">☰</button>
EKO AI
</header>

<section class="messages" id="messages">
<div class="welcome" id="welcome">
<h1>Merhaba, ben EKO AI.</h1>
<p>Bugün sana nasıl yardımcı olabilirim?</p>
</div>
</section>

<div class="inputarea">
<div class="inputbox">
<textarea id="prompt" placeholder="EKO AI'ye bir şey sor..." rows="1"></textarea>
<button class="send" id="send" onclick="sendMessage()">➤</button>
</div>
<div class="note">EKO AI bazen hata yapabilir. Önemli bilgileri kontrol et.</div>
</div>
</main>
</div>

<script>
const messages=document.getElementById("messages");
const promptBox=document.getElementById("prompt");
const sendButton=document.getElementById("send");
const historyBox=document.getElementById("history");

let chats=JSON.parse(localStorage.getItem("eko_chats")||"[]");
let activeChat=null;
let chatHistory=[];

function saveChats(){
localStorage.setItem("eko_chats",JSON.stringify(chats));
}

function newChat(){
activeChat=Date.now().toString();
chatHistory=[];
messages.innerHTML='<div class="welcome" id="welcome"><h1>Merhaba, ben EKO AI.</h1><p>Bugün sana nasıl yardımcı olabilirim?</p></div>';
document.getElementById("sidebar").classList.remove("open");
}

function toggleMenu(){
document.getElementById("sidebar").classList.toggle("open");
}

function addMessage(role,content){
const welcome=document.getElementById("welcome");
if(welcome)welcome.remove();

const div=document.createElement("div");
div.className="message "+(role==="user"?"user":"bot");

if(role==="assistant"){
const name=document.createElement("div");
name.className="botname";
name.textContent="EKO AI";
div.appendChild(name);
}

const text=document.createElement("div");
text.textContent=content;
div.appendChild(text);
messages.appendChild(div);
messages.scrollTop=messages.scrollHeight;
return text;
}

function updateHistory(){
historyBox.innerHTML="";
chats.slice().reverse().forEach(chat=>{
const item=document.createElement("div");
item.className="history-item";
item.textContent=chat.title||"Yeni sohbet";
item.onclick=()=>openChat(chat.id);
historyBox.appendChild(item);
});
}

function openChat(id){
const chat=chats.find(c=>c.id===id);
if(!chat)return;
activeChat=id;
chatHistory=[...chat.messages];
messages.innerHTML="";
chatHistory.forEach(m=>addMessage(m.role,m.content));
document.getElementById("sidebar").classList.remove("open");
}

async function sendMessage(){
const text=promptBox.value.trim();
if(!text||sendButton.disabled)return;

if(!activeChat)activeChat=Date.now().toString();

promptBox.value="";
promptBox.style.height="45px";
addMessage("user",text);
chatHistory.push({role:"user",content:text});

sendButton.disabled=true;
const loading=addMessage("assistant","EKO düşünüyor...");

try{
const response=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({message:text,history:chatHistory.slice(-16,-1)})
});

const data=await response.json();
if(!response.ok||!data.reply)throw new Error(data.error||"Bir hata oluştu.");

loading.textContent=data.reply;
chatHistory.push({role:"assistant",content:data.reply});

let chat=chats.find(c=>c.id===activeChat);
if(!chat){
chat={id:activeChat,title:text.slice(0,35),messages:[]};
chats.push(chat);
}
chat.messages=[...chatHistory];
saveChats();
updateHistory();
}catch(error){
loading.textContent="Hata: "+error.message;
}
sendButton.disabled=false;
promptBox.focus();
}

promptBox.addEventListener("keydown",e=>{
if(e.key==="Enter"&&!e.shiftKey){
e.preventDefault();
sendMessage();
}
});

promptBox.addEventListener("input",()=>{
promptBox.style.height="45px";
promptBox.style.height=Math.min(promptBox.scrollHeight,150)+"px";
});

updateHistory();
</script>
</body>
</html>
"""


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
            return jsonify({"error": "Lütfen mesaj yaz."}), 400

        if len(message) > 12000:
            return jsonify({"error": "Mesaj çok uzun."}), 400

        user_id = owner_id()

        memory = get_memory_command(message)

        if memory:
            if save_memory(user_id, memory):
                return jsonify({
                    "reply": "Tamam! Bu bilgiyi hafızama kaydettim."
                })
            return jsonify({
                "reply": "Hafızaya kaydedemedim. Bağlantıyı kontrol et."
            })

        memories = load_memories(user_id)

        system = SYSTEM_PROMPT

        if memories:
            system += "\n\nKULLANICININ HAFIZASI:\n"
            system += "\n".join("- " + x for x in memories[:30])

        conversation = [
            {"role": "system", "content": system}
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
        log.exception("Zaman aşımı.")
        return jsonify({"error": "EKO geç cevap veriyor. Tekrar dene."}), 504

    except requests.exceptions.HTTPError:
        log.exception("Cloudflare HTTP hatası.")
        return jsonify({"error": "Cloudflare bağlantı hatası. Render Logs'u kontrol et."}), 502

    except Exception:
        log.exception("Sunucu hatası.")
        return jsonify({"error": "Sunucu hatası. Render Logs'u kontrol et."}), 500


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000))
    )
