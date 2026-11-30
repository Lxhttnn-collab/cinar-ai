
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

MODEL = "@cf/zai-org/glm-4.7-flash"

SYSTEM_PROMPT = """
Sen EKO AI'sın.
Her zaman Türkçe cevap ver.
Farsça, Arapça veya başka dilde cevap verme.
Kendini EKO AI olarak tanıt.
Kurucunun Çınar olduğunu bil.
Yemek tarifleri, yazılım, bilim, okul ve günlük konularda
yardımcı ol. Bilmediğin konularda uydurma.
Kısa, anlaşılır ve doğal cevaplar ver.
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
header{padding:18px;border-bottom:1px solid #292929;font-size:23px;font-weight:bold}
main{max-width:850px;margin:auto;padding:20px}
#chat{height:65vh;overflow-y:auto;padding:10px}
.msg{padding:14px;margin:12px 0;border-radius:12px;
white-space:pre-wrap;line-height:1.5}
.user{background:#252525;margin-left:15%}
.ai{background:#151515;margin-right:15%}
form{display:flex;gap:10px;margin-top:15px}
input{flex:1;padding:16px;background:#202020;border:1px solid #444;
border-radius:12px;color:white;font-size:16px;min-width:0}
button{padding:15px 22px;background:white;color:black;
border:0;border-radius:12px;font-weight:bold;cursor:pointer}
small{color:#888}
</style>
</head>
<body>
<header>✦ EKO AI <small> | Yapay Zekâ Asistanı</small></header>
<main>
<div id="chat">
<div class="msg ai">Merhaba! Ben EKO AI. Sana nasıl yardımcı olabilirim?</div>
</div>
<form id="form">
<input id="message" placeholder="EKO'ya bir şey sor..." autocomplete="off">
<button id="send">Gönder</button>
</form>
</main>
<script>
const form=document.getElementById("form");
const input=document.getElementById("message");
const chat=document.getElementById("chat");
form.addEventListener("submit",async e=>{
e.preventDefault();
const message=input.value.trim();
if(!message)return;
add(message,"user");
input.value="";
const loading=add("EKO düşünüyor...","ai");
document.getElementById("send").disabled=true;
try{
const r=await fetch("/chat",{
method:"POST",
headers:{"Content-Type":"application/json"},
body:JSON.stringify({message})
});
const data=await r.json();
loading.textContent=data.reply||data.error||"Cevap alınamadı.";
}catch(err){
loading.textContent="Bağlantı hatası oluştu.";
}
document.getElementById("send").disabled=false;
});
function add(text,type){
const div=document.createElement("div");
div.className="msg "+type;
div.textContent=text;
chat.appendChild(div);
chat.scrollTop=chat.scrollHeight;
return div;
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
    message = request.json.get("message", "").strip()
    if not message:
        return jsonify({"error": "Lütfen mesaj yaz."}), 400

    token = os.getenv("AI_API_KEY")
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not token or not account:
        return jsonify({"error": "Cloudflare ayarları eksik."}), 500

    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message}
                ],
                "max_tokens": 1200
            },
            timeout=110
        )

        data = response.json()
        if response.status_code != 200:
            return jsonify({"error": str(data)[:500]}), 502

        answer = data["choices"][0]["message"]["content"]
        return jsonify({"reply": answer})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/health")
def health():
    return jsonify({"status": "online", "name": "EKO AI", "model": MODEL})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
