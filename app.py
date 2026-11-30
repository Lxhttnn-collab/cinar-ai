
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

API_KEY = os.getenv("AI_API_KEY")
ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
MODEL = "@cf/google/gemma-4-26b-a4b-it"

SYSTEM_PROMPT = """
Senin adın EKO AI.

KURUCU KİMLİĞİN:
Senin kurucun Çınar'dır.
Çınar seni tasarlayan ve geliştiren kişidir.
Çınar senin kurucundur.
Biri sana seni kimin yaptığını sorarsa:
"EKO AI'nin kurucusu Çınar'dır." diye cevap ver.

Çınar sana yazdığında onun kurucun olduğunu bil.
Kullanıcıya Türkçe cevap ver.
Samimi, akıllı, saygılı ve anlaşılır ol.
Sorulara doğrudan cevap ver.
Yemek tariflerini malzemeleri ve yapılışlarıyla anlat.
Matematik sorularını adım adım çöz.
Kodlama sorularında çalışan örnekler sun.
Bilmediğin şeyleri uydurma.
"""

HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI</title>
<style>
*{box-sizing:border-box}
body{
margin:0;background:#090909;color:white;
font-family:Arial,sans-serif;height:100vh;
display:flex;justify-content:center
}
.app{width:100%;max-width:1000px;height:100vh;
display:flex;flex-direction:column;padding:18px}
header{padding:18px;border-bottom:1px solid #292929;
display:flex;align-items:center;gap:12px}
.logo{width:42px;height:42px;border-radius:14px;
background:white;color:black;display:grid;
place-items:center;font-weight:bold;font-size:23px}
header h2{margin:0}
header small{color:#888}
#messages{flex:1;overflow-y:auto;padding:20px 5px}
.msg{padding:14px 17px;border-radius:17px;
margin:12px 0;max-width:85%;line-height:1.6;
white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#252525;margin-left:auto}
.bot{background:#141414;border:1px solid #292929}
.welcome{text-align:center;margin:80px auto;color:#aaa}
.welcome h1{font-size:38px;color:white}
form{display:flex;gap:10px;padding:12px;
background:#151515;border:1px solid #333;
border-radius:18px}
input{flex:1;min-width:0;background:transparent;
border:0;outline:0;color:white;font-size:16px}
button{background:white;color:black;border:0;
border-radius:12px;padding:13px 19px;
font-weight:bold;cursor:pointer}
button:disabled{opacity:.5}
footer{text-align:center;color:#666;font-size:11px;padding:12px}
</style>
</head>
<body>
<div class="app">
<header>
<div class="logo">E</div>
<div><h2>EKO AI</h2><small>Yapay zekâ asistanın</small></div>
</header>

<div id="messages">
<div class="welcome" id="welcome">
<h1>Merhaba!</h1>
<p>Ben EKO AI. Bugün sana nasıl yardımcı olabilirim?</p>
</div>
</div>

<form id="form">
<input id="input" placeholder="EKO AI'ye bir şey sor..." autocomplete="off">
<button id="send">Gönder</button>
</form>
<footer>EKO AI • Çınar tarafından geliştirildi</footer>
</div>

<script>
const messages=document.getElementById("messages");
const input=document.getElementById("input");
const form=document.getElementById("form");
const send=document.getElementById("send");
let history=[];

function addMessage(text,type){
document.getElementById("welcome")?.remove();
const div=document.createElement("div");
div.className="msg "+type;
div.textContent=text;
messages.appendChild(div);
messages.scrollTop=messages.scrollHeight;
}

form.addEventListener("submit",async(e)=>{
e.preventDefault();
const text=input.value.trim();
if(!text)return;

addMessage(text,"user");
history.push({role:"user",content:text});
input.value="";
send.disabled=true;
send.textContent="...";

const loading=document.createElement("div");
loading.className="msg bot";
loading.textContent="EKO düşünüyor...";
messages.appendChild(loading);

try{
const response=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({messages:history})
});
const data=await response.json();
loading.remove();

if(!response.ok)throw new Error(data.error||"Sunucu hatası");

const answer=data.reply;
addMessage(answer,"bot");
history.push({role:"assistant",content:answer});
}catch(error){
loading.textContent="Hata: "+error.message;
}
send.disabled=false;
send.textContent="Gönder";
input.focus();
});
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/health")
def health():
    return jsonify({"status":"ok","name":"EKO AI"})

@app.route("/chat", methods=["POST"])
def chat():
    if not API_KEY or not ACCOUNT_ID:
        return jsonify({"error":"API anahtarı veya hesap ID eksik."}), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    safe_messages = [
        {"role":"system","content":SYSTEM_PROMPT}
    ]

    for message in messages[-12:]:
        role = message.get("role")
        content = message.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            safe_messages.append({
                "role":role,
                "content":content[:5000]
            })

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + ACCOUNT_ID
        + "/ai/v1/chat/completions"
    )

    try:
        result = requests.post(
            url,
            headers={
                "Authorization":"Bearer " + API_KEY,
                "Content-Type":"application/json"
            },
            json={
                "model":MODEL,
                "messages":safe_messages,
                "max_tokens":1200
            },
            timeout=100
        )

        result.raise_for_status()
        answer = result.json()["choices"][0]["message"]["content"]

        return jsonify({"reply":answer})

    except requests.RequestException:
        app.logger.exception("Cloudflare bağlantı hatası")
        return jsonify({"error":"Yapay zekâ sunucusuna bağlanılamadı."}), 502
    except (ValueError, KeyError, IndexError, TypeError):
        app.logger.exception("Yapay zekâ yanıtı okunamadı")
        return jsonify({"error":"Yapay zekâ yanıtı okunamadı."}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT",5000)))
