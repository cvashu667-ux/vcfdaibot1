import os
import telebot
from flask import Flask, request
from openai import OpenAI

# 1. Fetch Environment Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
HF_TOKEN = os.environ.get("HF_TOKEN")

if not BOT_TOKEN or not HF_TOKEN:
    raise ValueError("BOT_TOKEN and HF_TOKEN must be set in environment variables.")

# 2. Initialize Telegram Bot & OpenAI Client
bot = telebot.TeleBot(BOT_TOKEN)

client = OpenAI(
    base_url="https://router.huggingface.co/v1",
    api_key=HF_TOKEN,
)

# 3. Setup Flask App for Render
app = Flask(__name__)

# Route to check if the web server is running
@app.route('/', methods=['GET'])
def index():
    return "Telegram Bot is running smoothly on Render!", 200

# Route to receive Webhook updates from Telegram
@app.route('/' + BOT_TOKEN, methods=['POST'])
def getMessage():
    json_string = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_string)
    bot.process_new_updates([update])
    return "!", 200

# 4. Telegram Message Handler
@bot.message_handler(func=lambda message: True)
def handle_chat(message):
    try:
        # Show "typing..." status in Telegram while the AI generates a response
        bot.send_chat_action(message.chat.id, 'typing')
        
        # Call the DeepSeek model via Hugging Face Router
        response = client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V4-Pro:novita",
            messages=[
                {
                    "role": "user",
                    "content": message.text,
                }
            ],
        )
        
        # Extract and send the AI's response back to the user
        reply_text = response.choices[0].message.content
        bot.reply_to(message, reply_text)
        
    except Exception as e:
        bot.reply_to(message, f"Oops! An error occurred: {str(e)}")

# 5. Start Application & Webhook Configuration
if __name__ == "__main__":
    # Render assigns a default URL to your app (e.g., https://your-app.onrender.com)
    WEBHOOK_URL = os.environ.get("RENDER_EXTERNAL_URL")
    
    if WEBHOOK_URL:
        # Set Telegram Webhook to point to Render URL
        bot.remove_webhook()
        bot.set_webhook(url=f"{WEBHOOK_URL}/{BOT_TOKEN}")
        print(f"Webhook set successfully to {WEBHOOK_URL}")
    else:
        # Fallback for local testing (if you run this on your computer instead of Render)
        bot.remove_webhook()
        import threading
        threading.Thread(target=bot.infinity_polling, daemon=True).start()
        print("Running in local polling mode.")

    # Render dynamically assigns a port, default to 5000 for local testing
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port) 
