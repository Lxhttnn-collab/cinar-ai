
from flask import Flask, request, jsonify, render_template_string
import requests
import os
import re

app = Flask(__name__)

MODEL = "@cf/zai-org/glm-4.7-flash"

SYSTEM = """
Sen EKO AI'sın.
Yalnızca TÜRKÇE konuş.
Her zaman Türkçe cevap ver.
Kurucunun Çınar olduğunu bil.
Yemek tarifleri, yazılım, eğitim, bilim ve genel sorulara cevap ver.
Kullanıcıya doğal ve anlaşılır cevaplar ver.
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
body{margin:0;background:#090909;color:white;font-family:Arial}
header{padding:20px;border-bottom:1px solid #333;font-size:24px;font-weight:bold}
main{max-width:850px;margin:auto;padding:20px}
#chat{height:70vh;overflow-y:auto}
.msg{padding:15px;margin:12px 0;border-radius:12px;white-space:pre-wrap;line-height:1.5}
.user{background:#292929;margin-left:15%}
.ai{background:#171717;margin-right:15%}
form{display:flex;gap:10px;margin-top:15px}
input{flex:1;min-width:0;padding:16px;background:#202020;border:1px solid #444;color:white;border-radius:12px;font-size:16px}
button{padding:15px;background:white;color:black;border:0;border-radius:12px;font-weight:bold;cursor:pointer}
button:disabled{opacity:.5}
</style>
</head>
<body>
<header>✦ EKO AI</header>
<main>
<div id="chat">
<div class="msg ai">Merhaba! Ben EKO AI. Sana nasıl yardımcı olabilirim?</div>
</div>
<form id="form">
<input id="message" placeholder="EKO'ya mesaj yaz..." autocomplete="off">
<button id="send">Gönder</button>
</form>
</main>
<script>
const form=document.getElementById("form");
const input=document.getElementById("message");
const chat=document.getElementById("chat");

function add(text,type){
let d=document.createElement("div");
d.className="msg "+type;
d.textContent=text;
chat.appendChild(d);
chat.scrollTop=chat.scrollHeight;
return d;
}

form.onsubmit=async(e)=>{
e.preventDefault();
let message=input.value.trim();
if(!message)return;
add(message,"user");
input.value="";
let loading=add("EKO düşünüyor...","ai");
let send=document.getElementById("send");
send.disabled=true;
try{
let r=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({message})
});
let data=await r.json();
loading.textContent=data.reply||data.error||"Cevap alınamadı.";
}catch(err){
loading.textContent="Bağlantı hatası!";
}
send.disabled=false;
};
</script>
</body>
</html>
"""

def is_turkish_safe(text):
    # Arapça ve Farsça Unicode karakterlerini engelle
    return not re.search(r'[\u0600-\u06FF]', text)

def ask_ai(message):
    token = os.getenv("AI_API_KEY")
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not token or not account:
        return "Cloudflare API ayarları eksik."

    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"

    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": message}
    ]

    for attempt in range(2):
        try:
            response = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": MODEL,
                    "messages": messages,
                    "max_tokens": 1200
                },
                timeout=110
            )

            data = response.json()

            if response.status_code != 200:
                return "Yapay zekâ API hatası: " + str(data)[:300]

            answer = data["choices"][0]["message"]["content"]

            if is_turkish_safe(answer):
                return answer

            messages.append({
                "role": "assistant",
                "content": answer
            })
            messages.append({
                "role": "user",
                "content": "Önceki cevabın yanlış dildeydi. Aynı soruyu yalnızca Türkçe cevapla."
            })

        except Exception as e:
            return "Bağlantı hatası: " + str(e)

    return "EKO şu anda Türkçe cevap üretemedi. Lütfen tekrar dene."

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "Lütfen mesaj yaz."}), 400

    return jsonify({"reply": ask_ai(message)})

@app.route("/health")
def health():
    return jsonify({
        "status": "online",
        "name": "EKO AI",
        "model": MODEL
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
