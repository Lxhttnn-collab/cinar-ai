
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
<title>EKO AI</title>
<style>
*{box-sizing:border-box}
body{
    margin:0;background:#080808;color:white;
    font-family:Arial,sans-serif;height:100vh;
    display:flex;justify-content:center;
}
.container{
    width:100%;max-width:900px;height:100vh;
    display:flex;flex-direction:column;padding:18px;
}
header{
    padding:18px;border-bottom:1px solid #292929;
    font-size:25px;font-weight:bold;
}
#messages{flex:1;overflow-y:auto;padding:20px 5px}
.msg{
    padding:14px 17px;margin:12px 0;
    border-radius:15px;max-width:85%;
    line-height:1.5;white-space:pre-wrap;
}
.user{background:#292929;margin-left:auto}
.bot{background:#151515;margin-right:auto}
.welcome{text-align:center;margin-top:100px;color:#aaa}
form{display:flex;gap:10px;padding:12px 0}
textarea{
    flex:1;resize:none;height:55px;
    background:#171717;color:white;
    border:1px solid #333;border-radius:14px;
    padding:17px;font-size:16px;outline:none;
}
button{
    width:90px;border:0;border-radius:14px;
    background:white;color:black;font-weight:bold;
    cursor:pointer;
}
button:disabled{opacity:.5}
@media(max-width:600px){
    .container{padding:10px}
    header{font-size:22px}
    .msg{max-width:95%}
    button{width:70px}
}
</style>
</head>
<body>
<div class="container">
<header>⚡ EKO AI</header>
<div id="messages">
<div class="welcome" id="welcome">
<h2>Merhaba, ben EKO AI.</h2>
<p>Bugün sana nasıl yardımcı olabilirim?</p>
</div>
</div>
<form id="form">
<textarea id="input" placeholder="EKO AI'ye mesaj yaz..." required></textarea>
<button id="send">Gönder</button>
</form>
</div>

<script>
const form=document.getElementById("form");
const input=document.getElementById("input");
const messages=document.getElementById("messages");
const send=document.getElementById("send");
let chatHistory=[];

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
    chatHistory.push({role:"user",content:text});
    input.value="";
    send.disabled=true;
    send.textContent="...";

    try{
        const response=await fetch("/chat",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({messages:chatHistory})
        });

        const data=await response.json();

        if(!response.ok){
            throw new Error(data.error||"Bir hata oluştu.");
        }

        addMessage(data.reply,"bot");
        chatHistory.push({role:"assistant",content:data.reply});

    }catch(error){
        addMessage("Hata: "+error.message,"bot");
    }finally{
        send.disabled=false;
        send.textContent="Gönder";
        input.focus();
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
    data=request.get_json(silent=True) or {}
    messages=data.get("messages")

    if not isinstance(messages,list) or not messages:
        return jsonify({"error":"Mesaj bulunamadı."}),400

    api_key=os.environ.get("AI_API_KEY","").strip()
    account_id=os.environ.get("CLOUDFLARE_ACCOUNT_ID","").strip()

    if not api_key or not account_id:
        return jsonify({"error":"Cloudflare ayarları eksik."}),503

    api_url=(
        "https://api.cloudflare.com/client/v4/accounts/"
        + account_id
        + "/ai/v1/chat/completions"
    )

    clean_messages=[{
        "role":"system",
        "content":(
            "Sen EKO AI adlı yardımcı bir yapay zekâsın. "
            "Türkçe, doğal, anlaşılır ve doğru cevaplar ver."
        )
    }]

    for item in messages[-20:]:
        if isinstance(item,dict):
            role=item.get("role")
            content=item.get("content")

            if role in ("user","assistant") and isinstance(content,str):
                clean_messages.append({
                    "role":role,
                    "content":content[:8000]
                })

    if len(clean_messages)==1:
        return jsonify({"error":"Geçerli mesaj bulunamadı."}),400

    try:
        response=requests.post(
            api_url,
            headers={
                "Authorization":"Bearer "+api_key,
                "Content-Type":"application/json"
            },
            json={
                "model":"@cf/google/gemma-4-26b-a4b-it",
                "messages":clean_messages,
                "max_tokens":700
            },
            timeout=120
        )

        if not response.ok:
            try:
                result=response.json()
                errors=result.get("errors",[])
                detail="; ".join(
                    str(x.get("message","Bilinmeyen hata"))
                    for x in errors
                )
            except ValueError:
                detail="Cloudflare hata açıklaması okunamadı."

            return jsonify({
                "error":f"Cloudflare API hatası {response.status_code}: {detail}"
            }),502

        result=response.json()
        reply=result["choices"][0]["message"]["content"]

        if not isinstance(reply,str) or not reply.strip():
            return jsonify({"error":"AI boş cevap verdi."}),502

        return jsonify({"reply":reply})

    except requests.Timeout:
        return jsonify({"error":"Yanıt zaman aşımına uğradı."}),504

    except requests.RequestException:
        return jsonify({"error":"Cloudflare bağlantı hatası."}),502

    except (ValueError,KeyError,IndexError,TypeError):
        return jsonify({"error":"API cevabı okunamadı."}),502


if __name__=="__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT",10000))
    )
