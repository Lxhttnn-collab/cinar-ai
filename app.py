
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CINAR AI</title>
<style>
*{box-sizing:border-box}
body{
 margin:0;background:#101114;color:white;
 font-family:Arial;display:flex;height:100vh
}
aside{
 width:230px;background:#17191e;padding:22px;
 border-right:1px solid #292c32
}
.logo{color:#00e5a0;font-size:27px;font-weight:bold}
button,input{font-size:16px}
.new{
 margin-top:30px;width:100%;padding:13px;
 background:#252830;color:white;border:1px solid #444;
 border-radius:10px;cursor:pointer
}
main{flex:1;display:flex;flex-direction:column;min-width:0}
header{padding:20px;border-bottom:1px solid #292c32}
#messages{flex:1;overflow:auto;padding:20px}
.message{
 max-width:750px;margin:15px auto;padding:16px;
 border-radius:12px;white-space:pre-wrap;line-height:1.6
}
.user{background:#252b35}
.ai{background:#191e24}
footer{padding:20px;border-top:1px solid #292c32}
form{display:flex;gap:10px;max-width:850px;margin:auto}
input{
 flex:1;min-width:0;padding:15px;background:#20232a;
 color:white;border:1px solid #444;border-radius:12px
}
.send{
 background:#00c98c;border:0;border-radius:12px;
 padding:0 20px;font-weight:bold;cursor:pointer
}
.welcome{text-align:center;margin-top:15vh}
.welcome h1{color:#00e5a0;font-size:42px}
</style>
</head>
<body>
<aside>
 <div class="logo">CINAR AI</div>
 <button class="new" onclick="newChat()">+ Yeni sohbet</button>
 <p style="color:#9299a5">Kişisel yapay zekân</p>
</aside>
<main>
 <header>CINAR AI <span style="color:#00e5a0">● Çevrimiçi</span></header>
 <div id="messages">
  <div class="welcome" id="welcome">
   <h1>Merhaba!</h1>
   <p>Ben CINAR AI. Sana nasıl yardımcı olabilirim?</p>
  </div>
 </div>
 <footer>
  <form id="form">
   <input id="msg" placeholder="CINAR AI'ye mesaj yaz..." required>
   <button class="send">Gönder ➤</button>
  </form>
 </footer>
</main>
<script>
const messages=document.getElementById("messages");
const input=document.getElementById("msg");

function add(text,type){
 document.getElementById("welcome")?.remove();
 let d=document.createElement("div");
 d.className="message "+type;
 d.textContent=text;
 messages.appendChild(d);
 messages.scrollTop=messages.scrollHeight;
 return d;
}

document.getElementById("form").onsubmit=async e=>{
 e.preventDefault();
 let text=input.value.trim();
 if(!text)return;
 input.value="";
 add(text,"user");
 let reply=add("CINAR AI düşünüyor...","ai");
 try{
  let r=await fetch("/chat",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({message:text})
  });
  let data=await r.json();
  reply.textContent=data.reply||data.error;
 }catch{
  reply.textContent="Bağlantı kurulamadı.";
 }
};

function newChat(){
 messages.innerHTML='<div class="welcome" id="welcome"><h1>Merhaba!</h1><p>Ben CINAR AI. Sana nasıl yardımcı olabilirim?</p></div>';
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
    mesaj = request.json.get("message", "")

    adres = os.environ.get("AI_API_URL")
    anahtar = os.environ.get("AI_API_KEY")

    if not adres or not anahtar:
        return jsonify({
            "error": "Yapay zekâ bağlantısı henüz ayarlanmadı."
        }), 503

    try:
        cevap = requests.post(
            adres,
            headers={"Authorization": f"Bearer {anahtar}"},
            json={
                "model": "qwen2.5:7b",
                "messages": [{"role": "user", "content": mesaj}]
            },
            timeout=120
        )
        cevap.raise_for_status()
        veri = cevap.json()
        return jsonify({
            "reply": veri["choices"][0]["message"]["content"]
        })
    except Exception:
        return jsonify({"error": "Yapay zekâ bağlantısında sorun oluştu."}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

