
from flask import Flask, request, jsonify, render_template_string
import os
import requests

app = Flask(__name__)

MODEL = "@cf/google/gemma-4-26b-a4b-it"

HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EKO AI</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#090909;color:#fff;font-family:Arial,sans-serif;height:100vh;display:flex}
.sidebar{width:260px;background:#111;border-right:1px solid #292929;padding:18px;display:flex;flex-direction:column}
.logo{font-size:25px;font-weight:bold;margin:8px 0 25px}
.new{background:#fff;color:#000;border:0;border-radius:12px;padding:14px;font-weight:bold;cursor:pointer}
.history{margin-top:25px;color:#aaa;font-size:13px}
.chat{flex:1;display:flex;flex-direction:column;min-width:0}
.top{height:65px;border-bottom:1px solid #292929;display:flex;align-items:center;padding:0 22px;font-weight:bold}
.messages{flex:1;overflow:auto;padding:28px max(20px,calc((100% - 850px)/2))}
.msg{padding:16px 18px;border-radius:16px;margin:12px 0;line-height:1.6;white-space:pre-wrap;overflow-wrap:anywhere}
.user{background:#242424;margin-left:auto;max-width:85%;width:max-content}
.bot{background:#151515;border:1px solid #292929;max-width:100%}
.bottom{padding:18px 20px 24px}
.inputbox{max-width:850px;margin:auto;display:flex;gap:10px;background:#171717;border:1px solid #333;border-radius:18px;padding:10px}
textarea{flex:1;resize:none;background:transparent;color:white;border:0;outline:0;padding:12px;font-size:16px;min-height:45px;max-height:150px}
.send{background:white;color:black;border:0;border-radius:12px;padding:0 19px;font-weight:bold;cursor:pointer}
.note{text-align:center;color:#777;font-size:11px;margin-top:10px}
@media(max-width:650px){.sidebar{width:75px;padding:12px 8px}.logo{font-size:17px;text-align:center}.new{font-size:0;padding:14px 4px}.new:after{content:"+";font-size:22px}.history{display:none}.top{height:55px}.messages{padding:15px 12px}.bottom{padding:10px}}
</style>
</head>
<body>
<aside class="sidebar">
<div class="logo">EKO AI</div>
<button class="new" onclick="newChat()">＋ Yeni sohbet</button>
<div class="history">YAPAY ZEKÂ ASİSTANI</div>
</aside>
<main class="chat">
<div class="top">EKO AI <span style="color:#777;font-weight:normal;margin-left:10px">V3</span></div>
<div class="messages" id="messages">
<div class="msg bot">Merhaba! Ben EKO AI. Sana nasıl yardımcı olabilirim?</div>
</div>
<div class="bottom">
<div class="inputbox">
<textarea id="prompt" placeholder="EKO AI'ye bir şey sor..." rows="1"></textarea>
<button class="send" onclick="send()">Gönder</button>
</div>
<div class="note">EKO AI bazen yanlış cevap verebilir. Önemli bilgileri kontrol et.</div>
</div>
</main>
<script>
let conversation=[];
const box=document.getElementById("messages");
const input=document.getElementById("prompt");

function addMessage(text,who){
 const el=document.createElement("div");
 el.className="msg "+who;
 el.textContent=text;
 box.appendChild(el);
 box.scrollTop=box.scrollHeight;
 return el;
}
function newChat(){
 conversation=[];
 box.innerHTML="";
 addMessage("Yeni sohbet başladı! Sana nasıl yardımcı olabilirim?","bot");
}
async function send(){
 const text=input.value.trim();
 if(!text)return;
 input.value="";
 addMessage(text,"user");
 conversation.push({role:"user",content:text});
 const loading=addMessage("EKO düşünüyor...","bot");
 try{
  const response=await fetch("/chat",{
   method:"POST",
   headers:{"Content-Type":"application/json"},
   body:JSON.stringify({messages:conversation})
  });
  const data=await response.json();
  if(!response.ok)throw new Error(data.error||"Bir hata oluştu.");
  loading.textContent=data.reply;
  conversation.push({role:"assistant",content:data.reply});
 }catch(error){
  loading.textContent="Hata: "+error.message;
 }
 box.scrollTop=box.scrollHeight;
}
input.addEventListener("keydown",e=>{
 if(e.key==="Enter"&&!e.shiftKey){
  e.preventDefault();
  send();
 }
});
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def chat():
    api_key = os.getenv("AI_API_KEY")
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not api_key or not account_id:
        return jsonify({"error": "Cloudflare ayarları eksik."}), 500

    data = request.get_json(silent=True) or {}
    messages = data.get("messages", [])

    if not isinstance(messages, list) or not messages:
        return jsonify({"error": "Lütfen bir mesaj yaz."}), 400

    messages = messages[-20:]
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "Sen EKO AI adlı yardımcı, nazik ve bilgili bir Türkçe yapay zekâ asistanısın. Soruları açık, doğru ve anlaşılır cevapla. Emin olmadığın bilgileri uydurma."}
        ] + messages,
        "max_tokens": 1200
    }

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions"

    try:
        result = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=60
        )

        if result.status_code != 200:
            return jsonify({"error": f"Cloudflare API hatası {result.status_code}: {result.text[:500]}"}), 502

        answer = result.json()["choices"][0]["message"]["content"]
        return jsonify({"reply": answer})

    except requests.Timeout:
        return jsonify({"error": "Yanıt zaman aşımına uğradı. Tekrar dene."}), 504
    except Exception as e:
        return jsonify({"error": "Sunucu hatası: " + str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
