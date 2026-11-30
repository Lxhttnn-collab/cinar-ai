
from flask import Flask, request, jsonify, render_template_string
import requests, os, re

app = Flask(__name__)

MODEL = "@cf/zai-org/glm-4.7-flash"

SYSTEM = """
Sen EKO AI'sın. Her zaman Türkçe konuş.
Kurucunun Çınar olduğunu bil.
Yemek tarifleri, yazılım, eğitim, bilim ve günlük konularda yardımcı ol.
Doğal, anlaşılır ve detaylı cevaplar ver.
"""

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EKO AI</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#090909;color:#f5f5f5;font-family:Inter,Arial,sans-serif}
.layout{display:flex;height:100dvh}
aside{width:255px;background:#101010;border-right:1px solid #252525;padding:22px;display:flex;flex-direction:column}
.logo{font-size:26px;font-weight:800;letter-spacing:2px;margin-bottom:35px}
.logo span{color:#888}
.new{background:#f2f2f2;color:#111;border:0;padding:14px;border-radius:12px;font-weight:bold;cursor:pointer}
.sideinfo{margin-top:auto;color:#777;font-size:12px;line-height:1.7}
main{flex:1;display:flex;flex-direction:column;min-width:0}
.top{height:70px;border-bottom:1px solid #252525;display:flex;align-items:center;padding:0 25px;justify-content:space-between}
.status{font-size:12px;color:#aaa}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#65d58a;margin-right:7px}
#chat{flex:1;overflow:auto;width:100%;max-width:900px;margin:auto;padding:30px 25px}
.welcome{text-align:center;margin:12vh auto 35px}
.welcome h1{font-size:38px;margin:0 0 12px}
.welcome p{color:#888}
.msg{display:flex;margin:22px 0;gap:13px;line-height:1.7}
.avatar{width:34px;height:34px;flex-shrink:0;border-radius:11px;background:#222;display:grid;place-items:center;font-weight:bold}
.content{padding-top:5px;white-space:pre-wrap;overflow-wrap:anywhere}
.user .avatar{background:#eee;color:#111}
.composer{width:100%;max-width:900px;margin:0 auto;padding:15px 25px 25px}
form{display:flex;background:#171717;border:1px solid #363636;border-radius:17px;padding:8px;gap:8px}
input{flex:1;min-width:0;background:transparent;color:white;border:0;outline:0;padding:12px;font-size:15px}
button.send{width:45px;height:45px;border:0;border-radius:12px;background:#eee;color:#111;font-size:20px;cursor:pointer}
button:disabled{opacity:.5}
.hint{text-align:center;color:#666;font-size:11px;margin-top:12px}
@media(max-width:650px){
aside{width:65px;padding:12px 7px;align-items:center}
.logo{font-size:17px;margin:10px 0 25px}
.new{font-size:0;width:45px;height:45px}
.new:after{content:"+";font-size:25px}
.sideinfo{display:none}
.top{padding:0 15px}
#chat{padding:20px 14px}
.composer{padding:12px}
.welcome h1{font-size:29px}
}
</style>
</head>
<body>
<div class="layout">
<aside>
<div class="logo">✦ <span>EKO</span></div>
<button class="new" onclick="newChat()">＋ Yeni sohbet</button>
<div class="sideinfo">EKO AI<br>Akıllı asistanın<br><br>© 2026 EKO</div>
</aside>
<main>
<div class="top">
<strong>EKO AI <span style="color:#777;font-weight:400">/ Sohbet</span></strong>
<div class="status"><span class="dot"></span>Asistan hazır</div>
</div>
<div id="chat">
<div class="welcome" id="welcome">
<h1>Merhaba, ben EKO. ✦</h1>
<p>Bugün senin için ne yapabilirim?</p>
</div>
</div>
<div class="composer">
<form id="form">
<input id="message" placeholder="EKO'ya bir şey sor..." autocomplete="off">
<button class="send" id="send">↑</button>
</form>
<div class="hint">EKO AI bazen hata yapabilir. Önemli bilgileri kontrol et.</div>
</div>
</main>
</div>
<script>
const chat=document.getElementById("chat");
const input=document.getElementById("message");
const form=document.getElementById("form");
function add(text,who){
document.getElementById("welcome")?.remove();
let row=document.createElement("div");
row.className="msg "+who;
let avatar=document.createElement("div");
avatar.className="avatar";
avatar.textContent=who==="user"?"Ç":"✦";
let content=document.createElement("div");
content.className="content";
content.textContent=text;
row.append(avatar,content);
chat.append(row);
chat.scrollTop=chat.scrollHeight;
return content;
}
function newChat(){
chat.innerHTML='<div class="welcome" id="welcome"><h1>Merhaba, ben EKO. ✦</h1><p>Bugün senin için ne yapabilirim?</p></div>';
}
form.onsubmit=async e=>{
e.preventDefault();
let message=input.value.trim();
if(!message)return;
add(message,"user");
input.value="";
let answer=add("EKO düşünüyor...","ai");
let send=document.getElementById("send");
send.disabled=true;
try{
let r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});
let data=await r.json();
answer.textContent=data.reply||data.error||"Cevap alınamadı.";
}catch(err){answer.textContent="Bağlantı hatası."}
send.disabled=false;
input.focus();
};
</script>
</body>
</html>
"""

def ask_ai(message):
    token = os.getenv("AI_API_KEY")
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        return "API ayarları eksik."

    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
    messages = [
        {"role":"system","content":SYSTEM},
        {"role":"user","content":message}
    ]

    for _ in range(2):
        try:
            r = requests.post(
                url,
                headers={"Authorization":f"Bearer {token}"},
                json={"model":MODEL,"messages":messages,"max_tokens":1200},
                timeout=110
            )
            data = r.json()
            if r.status_code != 200:
                return "AI API hatası: " + str(data)[:300]

            answer = data["choices"][0]["message"]["content"]
            if not re.search(r'[\u0600-\u06FF]', answer):
                return answer

            messages.extend([
                {"role":"assistant","content":answer},
                {"role":"user","content":"Yalnızca Türkçe cevap ver. Önceki cevabını Türkçe olarak yeniden yaz."}
            ])
        except Exception as e:
            return "Bağlantı hatası: " + str(e)

    return "Türkçe cevap üretilemedi. Lütfen tekrar dene."

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat",methods=["POST"])
def chat_route():
    data=request.get_json(silent=True) or {}
    message=data.get("message","").strip()
    if not message:
        return jsonify({"error":"Mesaj yazmalısın."}),400
    return jsonify({"reply":ask_ai(message)})

@app.route("/health")
def health():
    return jsonify({"status":"online","name":"EKO AI","model":MODEL})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
