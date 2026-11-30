
from flask import Flask, request, jsonify, render_template_string
import requests, os, re

app = Flask(__name__)

MODEL = "@cf/zai-org/glm-4.7-flash"

SYSTEM = """
Sen EKO AI'sın. Her zaman Türkçe cevap ver.
Kurucunun Çınar olduğunu bil.
Yemek, yazılım, bilim, eğitim ve genel konularda yardımcı ol.
Doğal ve anlaşılır konuş.
"""

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>EKO AI | Intelligence</title>
<style>
*{box-sizing:border-box}
:root{--gold:#e6c77a;--bg:#08090d;--panel:#11131b}
body{margin:0;background:var(--bg);color:#fff;font-family:Inter,Arial,sans-serif;overflow:hidden}
body:before{content:"";position:fixed;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 0%,#5c482326,transparent 55%),radial-gradient(ellipse at 100% 100%,#3b2d2220,transparent 40%)}
.layout{height:100dvh;display:flex;position:relative}
aside{width:270px;background:#0d0e13;border-right:1px solid #ffffff12;padding:25px;display:flex;flex-direction:column}
.brand{font-size:27px;font-weight:900;letter-spacing:4px;color:var(--gold)}
.brand small{display:block;color:#777;font-size:10px;letter-spacing:5px;margin-top:7px}
.new{margin-top:42px;padding:15px;border:1px solid #c5a45c66;background:linear-gradient(120deg,#b38b3c22,#ffffff05);color:#f1d99b;border-radius:13px;cursor:pointer;font-size:14px}
.sidebottom{margin-top:auto;color:#777;font-size:12px;line-height:2}
.profile{border-top:1px solid #ffffff15;padding-top:18px;margin-top:20px;color:#ddd}
main{flex:1;min-width:0;display:flex;flex-direction:column}
.top{height:75px;display:flex;align-items:center;justify-content:space-between;padding:0 35px;border-bottom:1px solid #ffffff12;background:#0b0c11bb}
.toplabel{color:#aaa;font-size:13px;letter-spacing:1px}
.online{font-size:12px;color:#c6b17b;border:1px solid #b99a553d;padding:9px 13px;border-radius:30px}
.online i{display:inline-block;width:7px;height:7px;background:#8cd4a2;border-radius:50%;margin-right:7px}
#chat{flex:1;overflow:auto;max-width:950px;width:100%;margin:auto;padding:30px}
.welcome{text-align:center;margin:10vh auto 40px}
.symbol{width:88px;height:88px;border:1px solid #c5a45c88;border-radius:28px;display:grid;place-items:center;margin:auto auto 28px;font-size:40px;color:var(--gold);box-shadow:0 0 65px #d4ad5120;transform:rotate(-5deg)}
.welcome h1{font-size:clamp(35px,5vw,58px);margin:0;letter-spacing:-2px}
.welcome h1 span{color:var(--gold)}
.welcome p{color:#85858d;font-size:15px;margin-top:16px}
.suggestions{display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:30px}
.suggestions button{background:#ffffff08;border:1px solid #ffffff16;color:#c9c9cd;padding:12px 16px;border-radius:12px;cursor:pointer}
.msg{display:flex;gap:14px;margin:25px 0;line-height:1.8}
.avatar{width:38px;height:38px;flex-shrink:0;border-radius:13px;display:grid;place-items:center;background:#29251b;color:var(--gold);border:1px solid #c5a45c55}
.user .avatar{background:#252630;color:white;border-color:#ffffff20}
.content{padding:6px 0;white-space:pre-wrap;overflow-wrap:anywhere;color:#e3e3e6}
.composer{width:100%;max-width:950px;margin:0 auto;padding:15px 30px 25px}
form{display:flex;gap:12px;padding:9px;background:#14151d;border:1px solid #c5a45c55;border-radius:18px;box-shadow:0 15px 50px #0008}
input{flex:1;min-width:0;background:transparent;border:0;outline:0;color:white;padding:13px;font-size:15px}
.send{width:48px;height:48px;border:0;border-radius:13px;background:linear-gradient(135deg,#f2d894,#a98239);color:#15110a;font-size:23px;cursor:pointer}
.hint{text-align:center;font-size:11px;color:#65656e;margin-top:14px}
button:disabled{opacity:.5}
@media(max-width:650px){aside{width:65px;padding:15px 8px;align-items:center}.brand{font-size:17px;letter-spacing:0}.brand small,.sidebottom{display:none}.new{font-size:0;width:45px;height:45px;padding:0;margin-top:30px}.new:after{content:"+";font-size:24px}.profile{display:none}.top{padding:0 15px}#chat{padding:20px 15px}.composer{padding:10px}.welcome{margin-top:12vh}.welcome h1{font-size:34px}.symbol{width:70px;height:70px}}
</style>
</head>
<body>
<div class="layout">
<aside>
<div class="brand">✦ EKO<small>ARTIFICIAL INTELLIGENCE</small></div>
<button class="new" onclick="newChat()">＋　Yeni sohbet başlat</button>
<div class="sidebottom">
<div>✧ Akıllı asistan</div>
<div>✧ Türkçe deneyim</div>
<div>✧ EKO Intelligence</div>
<div class="profile">✦ EKO AI<br><span style="color:#777">Personal Assistant</span></div>
</div>
</aside>
<main>
<div class="top">
<div class="toplabel">EKO <span style="color:#555">/</span> INTELLIGENCE</div>
<div class="online"><i></i>Sistem hazır</div>
</div>
<div id="chat">
<div class="welcome" id="welcome">
<div class="symbol">✦</div>
<h1>Geleceğe <span>Merhaba.</span></h1>
<p>Ben EKO. Fikirlerini gerçeğe dönüştürmek için buradayım.</p>
<div class="suggestions">
<button onclick="suggest('Bana bir yemek tarifi ver')">✧ Yemek tarifleri</button>
<button onclick="suggest('Python öğrenmeye başlamak istiyorum')">⌘ Yazılım</button>
<button onclick="suggest('Bana ilginç bir bilgi anlat')">✦ İlginç bilgiler</button>
</div>
</div>
</div>
<div class="composer">
<form id="form">
<input id="message" placeholder="EKO'ya bir şey danış..." autocomplete="off">
<button class="send" id="send">↑</button>
</form>
<div class="hint">EKO AI • Akıllı asistanın</div>
</div>
</main>
</div>
<script>
const chat=document.getElementById("chat");
const input=document.getElementById("message");
function suggest(t){input.value=t;input.focus()}
function newChat(){chat.innerHTML='<div class="welcome" id="welcome"><div class="symbol">✦</div><h1>Geleceğe <span>Merhaba.</span></h1><p>Ben EKO. Sana nasıl yardımcı olabilirim?</p></div>'}
function add(text,who){
document.getElementById("welcome")?.remove();
let row=document.createElement("div");row.className="msg "+who;
let av=document.createElement("div");av.className="avatar";av.textContent=who==="user"?"Ç":"✦";
let c=document.createElement("div");c.className="content";c.textContent=text;
row.append(av,c);chat.append(row);chat.scrollTop=chat.scrollHeight;return c;
}
document.getElementById("form").onsubmit=async e=>{
e.preventDefault();let message=input.value.trim();if(!message)return;
add(message,"user");input.value="";
let answer=add("EKO düşünüyor...","ai");
let send=document.getElementById("send");send.disabled=true;
try{
let r=await fetch("/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});
let d=await r.json();answer.textContent=d.reply||d.error||"Cevap alınamadı.";
}catch(err){answer.textContent="Bağlantı hatası."}
send.disabled=false;input.focus();
};
</script>
</body>
</html>
"""

def ask_ai(message):
    token=os.getenv("AI_API_KEY")
    account=os.getenv("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        return "API ayarları eksik."
    url=f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
    messages=[{"role":"system","content":SYSTEM},{"role":"user","content":message}]
    for _ in range(2):
        try:
            r=requests.post(url,headers={"Authorization":f"Bearer {token}"},json={"model":MODEL,"messages":messages,"max_tokens":1200},timeout=110)
            d=r.json()
            if r.status_code!=200:
                return "API hatası: "+str(d)[:300]
            answer=d["choices"][0]["message"]["content"]
            if not re.search(r'[\u0600-\u06FF]',answer):
                return answer
            messages.extend([{"role":"assistant","content":answer},{"role":"user","content":"Yalnızca Türkçe cevap ver."}])
        except Exception as e:
            return "Bağlantı hatası: "+str(e)
    return "Türkçe cevap şu anda üretilemedi."

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat",methods=["POST"])
def chat_route():
    data=request.get_json(silent=True) or {}
    message=data.get("message","").strip()
    if not message:return jsonify({"error":"Mesaj yaz."}),400
    return jsonify({"reply":ask_ai(message)})

@app.route("/health")
def health():
    return jsonify({"status":"online","name":"EKO AI","model":MODEL})

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)))
