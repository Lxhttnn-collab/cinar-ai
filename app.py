
from flask import Flask, request, jsonify, render_template_string
import requests
import os

app = Flask(__name__)

MODEL = "@cf/zai-org/glm-4.7-flash"

SYSTEM = """
Sen EKO AI adlı Türkçe yapay zekâ asistanısın.
HER ZAMAN TÜRKÇE KONUŞ.
Farsça ve Arapça cevap verme.
Kurucunun Çınar olduğunu bil.
Yemek tarifleri, yazılım, bilim, eğitim ve genel soruları cevapla.
Kullanıcıya doğal, anlaşılır ve yardımcı cevaplar ver.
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
body{margin:0;background:#080808;color:white;font-family:Arial}
header{padding:20px;border-bottom:1px solid #333;font-size:24px;font-weight:bold}
main{max-width:850px;margin:auto;padding:20px}
#chat{height:70vh;overflow-y:auto}
.msg{padding:15px;margin:12px 0;border-radius:12px;white-space:pre-wrap;line-height:1.5}
.user{background:#292929;margin-left:15%}
.ai{background:#171717;margin-right:15%}
form{display:flex;gap:10px;margin-top:15px}
input{flex:1;min-width:0;padding:16px;background:#202020;border:1px solid #444;color:white;border-radius:12px;font-size:16px}
button{padding:15px;background:white;color:black;border:0;border-radius:12px;font-weight:bold}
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
document.getElementById("send").disabled=true;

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
document.getElementById("send").disabled=false;
};
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    message=request.json.get("message","").strip()
    if not message:
        return jsonify({"error":"Mesaj boş olamaz."}),400

    token=os.getenv("AI_API_KEY")
    account=os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not token or not account:
        return jsonify({"error":"Cloudflare anahtarları eksik!"}),500

    url=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"

    try:
        r=requests.post(
            url,
            headers={"Authorization":f"Bearer {token}"},
            json={
                "model":MODEL,
                "messages":[
                    {"role":"system","content":SYSTEM},
                    {"role":"user","content":message}
                ],
                "max_tokens":1200
            },
            timeout=110
        )

        data=r.json()

        if r.status_code!=200:
            return jsonify({"error":str(data)[:500]}),502

        answer=data["choices"][0]["message"]["content"]
        return jsonify({"reply":answer})

    except Exception as e:
        return jsonify({"error":str(e)}),500

@app.route("/health")
def health():
    return jsonify({"status":"online","name":"EKO AI","model":MODEL})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
