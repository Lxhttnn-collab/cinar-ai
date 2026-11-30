
import os
import uuid
import hashlib
import requests

from flask import Flask, request, jsonify, render_template_string, session

from supabase import create_client

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-secret")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
API_KEY = os.getenv("AI_API_KEY")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")

MODEL = "@cf/google/gemma-4-26b-a4b-it"

db = None
if SUPABASE_URL and SUPABASE_KEY:
    db = create_client(SUPABASE_URL, SUPABASE_KEY)

SYSTEM_PROMPT = """
Sen EKO AI'sin.

KURUCU:
EKO AI'nin kurucusu Çınar'dır.
Çınar seni geliştiren kişidir.
Seni kimin kurduğunu soranlara kurucunun Çınar olduğunu söyle.

KİŞİLİK:
Türkçe konuş.
Samimi, doğal ve yardımsever ol.
Yemek tarifleri, matematik, kodlama ve genel sorularda yardımcı ol.
Bilmediğin şeyleri uydurma.

HAFIZA:
Sana verilen kayıtlı kullanıcı bilgilerini dikkate al.
Kullanıcıya ait kayıtlı bilgileri başka kullanıcılara açıklama.
Kayıtlı bilgilerle çelişen yeni bilgi verilirse yeni bilgiyi esas al.
"""

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EKO AI PRO</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#090909;color:#fff;font-family:Arial,sans-serif}
.app{height:100dvh;display:flex;overflow:hidden}
.sidebar{width:265px;background:#111;border-right:1px solid #292929;padding:18px;display:flex;flex-direction:column;transition:.2s}
.brand{display:flex;align-items:center;gap:12px;font-size:21px;font-weight:bold;margin-bottom:28px}
.logo{background:#fff;color:#000;width:39px;height:39px;border-radius:13px;display:grid;place-items:center}
.new{width:100%;padding:13px;background:#fff;color:#000;border:0;border-radius:12px;font-weight:bold;cursor:pointer}
.section{color:#777;font-size:12px;margin:25px 5px 10px}
.history{flex:1;overflow:auto}
.chat-item{padding:12px;border-radius:9px;color:#bbb;cursor:pointer;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}
.chat-item:hover,.chat-item.active{background:#252525;color:white}
.bottom{border-top:1px solid #292929;padding-top:15px;color:#888;font-size:12px}
.main{flex:1;display:flex;flex-direction:column;min-width:0}
.top{height:65px;border-bottom:1px solid #292929;display:flex;align-items:center;padding:0 22px;gap:12px}
.top-title{font-weight:bold;flex:1}
.iconbtn{background:#1b1b1b;color:white;border:1px solid #333;border-radius:10px;padding:10px;cursor:pointer}
.messages{flex:1;overflow:auto;padding:25px 16px}
.welcome{max-width:650px;margin:12vh auto;text-align:center}
.welcome h1{font-size:42px;margin-bottom:10px}
.welcome p{color:#888}
.suggestions{display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:28px}
.suggestion{background:#151515;border:1px solid #333;color:#ccc;border-radius:12px;padding:12px;cursor:pointer}
.msg{max-width:760px;margin:15px auto;padding:15px 18px;border-radius:16px;line-height:1.7;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#252525}
.bot{background:#141414;border:1px solid #292929}
.composer-area{padding:12px 18px 20px}
.composer{max-width:780px;margin:auto;display:flex;gap:10px;padding:10px;background:#171717;border:1px solid #363636;border-radius:17px}
.composer input{flex:1;min-width:0;background:none;border:0;outline:0;color:white;font-size:16px;padding:8px}
.send{background:#fff;color:#000;border:0;border-radius:12px;padding:12px 17px;font-weight:bold;cursor:pointer}
.hint{text-align:center;color:#666;font-size:11px;margin-top:9px}
@media(max-width:650px){
.sidebar{position:absolute;z-index:5;height:100%;left:-270px}
.sidebar.open{left:0}
.welcome h1{font-size:32px}
.messages{padding:15px 10px}
.composer-area{padding:10px}
}
</style>
</head>
<body>
<div class="app">
<aside class="sidebar" id="sidebar">
<div class="brand"><div class="logo">E</div>EKO AI</div>
<button class="new" onclick="newChat()">＋ Yeni sohbet</button>
<div class="section">SOHBETLER</div>
<div class="history" id="history"></div>
<div class="bottom">EKO AI PRO<br>Kurucu: Çınar</div>
</aside>

<main class="main">
<div class="top">
<button class="iconbtn" onclick="toggleMenu()">☰</button>
<div class="top-title">EKO AI <span style="color:#777;font-size:12px">PRO</span></div>
<button class="iconbtn" onclick="newChat()">＋</button>
</div>
<div class="messages" id="messages">
<div class="welcome" id="welcome">
<div class="logo" style="margin:auto;width:60px;height:60px;font-size:28px">E</div>
<h1>Nasıl yardımcı olabilirim?</h1>
<p>Ben EKO AI. Sorularını bekliyorum.</p>
<div class="suggestions">
<button class="suggestion" onclick="suggest('Bana baklava tarifi ver')">🍰 Baklava tarifi</button>
<button class="suggestion" onclick="suggest('Python öğrenmeye başlamak istiyorum')">💻 Python öğren</button>
<button class="suggestion" onclick="suggest('Bana ilginç bilgiler anlat')">✨ İlginç bilgiler</button>
</div>
</div>
</div>
<div class="composer-area">
<form class="composer" id="form">
<input id="input" placeholder="EKO AI'ye mesaj yaz..." autocomplete="off">
<button class="send" id="send">➤</button>
</form>
<div class="hint">EKO AI bazen hata yapabilir. Önemli bilgileri kontrol et.</div>
</div>
</main>
</div>

<script>
const messages=document.getElementById("messages");
const input=document.getElementById("input");
const historyBox=document.getElementById("history");
let chats=JSON.parse(localStorage.getItem("eko_pro_chats")||"[]");
let active=0;
let busy=false;

function save(){
localStorage.setItem("eko_pro_chats",JSON.stringify(chats));
renderHistory();
}
function newChat(){
if(busy)return;
chats.unshift({id:Date.now(),title:"Yeni sohbet",messages:[]});
active=0;save();renderChat();
}
function renderHistory(){
historyBox.innerHTML="";
chats.forEach((chat,i)=>{
const item=document.createElement("div");
item.className="chat-item"+(i===active?" active":"");
item.textContent=chat.title;
item.onclick=()=>{
active=i;renderHistory();renderChat();
document.getElementById("sidebar").classList.remove("open");
};
const del=document.createElement("button");
del.textContent=" ×";del.className="iconbtn";
del.style.float="right";
del.onclick=e=>{
e.stopPropagation();
chats.splice(i,1);
if(active>=chats.length)active=Math.max(0,chats.length-1);
save();renderChat();
};
item.appendChild(del);historyBox.appendChild(item);
});
}
function addMessage(text,type){
document.getElementById("welcome")?.remove();
const div=document.createElement("div");
div.className="msg "+type;
div.textContent=text;
messages.appendChild(div);
messages.scrollTop=messages.scrollHeight;
return div;
}
function renderChat(){
messages.innerHTML="";
if(!chats.length){
messages.innerHTML='<div class="welcome" id="welcome"><h1>Merhaba!</h1><p>EKO AI ile sohbete başla.</p></div>';
return;
}
chats[active].messages.forEach(m=>addMessage(m.content,m.role==="user"?"user":"bot"));
}
function suggest(text){
input.value=text;
document.getElementById("form").requestSubmit();
}
function toggleMenu(){
document.getElementById("sidebar").classList.toggle("open");
}

document.getElementById("form").addEventListener("submit",async e=>{
e.preventDefault();
if(busy)return;
const text=input.value.trim();
if(!text)return;

if(!chats.length)newChat();
const chat=chats[active];
if(!chat.messages.length)chat.title=text.slice(0,30);
chat.messages.push({role:"user",content:text});
addMessage(text,"user");
input.value="";
busy=true;

const loading=addMessage("EKO düşünüyor...","bot");
document.getElementById("send").disabled=true;

try{
const res=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({messages:chat.messages})
});
const data=await res.json();
if(!res.ok)throw Error(data.error||"Sunucu hatası");
loading.textContent=data.reply;
chat.messages.push({role:"assistant",content:data.reply});
save();
}catch(err){
loading.textContent="Hata: "+err.message;
}finally{
busy=false;
document.getElementById("send").disabled=false;
input.focus();
}
});

renderHistory();
renderChat();
</script>
</body>
</html>
"""

@app.before_request
def identify_browser():
    if "owner_id" not in session:
        session["owner_id"] = str(uuid.uuid4())


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "name": "EKO AI PRO",
        "memory": db is not None
    })


def load_memories(owner_id):
    if db is None:
        return []

    result = (
        db.table("eko_memories")
        .select("memory_key,memory_value")
        .eq("owner_id", owner_id)
        .order("updated_at", desc=True)
        .limit(30)
        .execute()
    )
    return result.data or []


def save_memory(owner_id, value):
    if db is None:
        return

    key = "memory_" + hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:24]

    db.table("eko_memories").upsert({
        "owner_id": owner_id,
        "memory_key": key,
        "memory_value": value
    }).execute()


@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY or not ACCOUNT_ID:
        return jsonify({"error": "Cloudflare ayarları eksik."}), 500

    if db is None:
        return jsonify({"error": "Supabase bağlantısı kurulamadı. URL ve KEY ayarlarını kontrol et."}), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])
    owner_id = session["owner_id"]

    try:
        memories = load_memories(owner_id)

        memory_text = "\n".join(
            "- " + m["memory_value"] for m in memories
        )

        system = SYSTEM_PROMPT
        if memory_text:
            system += "\n\nKULLANICININ KAYITLI HAFIZASI:\n" + memory_text

        safe_messages = [
            {"role": "system", "content": system}
        ]

        for m in messages[-12:]:
            if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str):
                safe_messages.append({
                    "role": m["role"],
                    "content": m["content"][:5000]
                })

        # Kullanıcı açıkça hatırlamasını isterse bilgiyi kaydet.
        if messages:
            last = messages[-1]
            if last.get("role") == "user":
                text = last.get("content", "").strip()
                lowered = text.lower()

                triggers = ("hatırla:", "unutma:", "bunu hatırla", "aklında tut")
                if any(t in lowered for t in triggers):
                    memory_value = text
                    save_memory(owner_id, memory_value)

        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            + ACCOUNT_ID
            + "/ai/v1/chat/completions"
        )

        response = requests.post(
            url,
            headers={
                "Authorization": "Bearer " + API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": safe_messages,
                "max_tokens": 1200
            },
            timeout=100
        )

        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"]

        return jsonify({"reply": answer})

    except Exception:
        app.logger.exception("EKO AI isteği başarısız")
        return jsonify({
            "error": "Bir bağlantı veya hafıza hatası oluştu. Render Logs bölümünü kontrol et."
        }), 502


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000))
    )
