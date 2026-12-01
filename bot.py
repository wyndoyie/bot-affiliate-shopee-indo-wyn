import os
import re
import threading
import requests
import telebot
from flask import Flask

# Mengambil pengaturan dari Environment Variables Render
BOT_TOKEN = os.getenv("BOT_TOKEN")
AFFILIATE_ID = os.getenv("AFFILIATE_ID")  # Contoh: 11312345678
CHANNEL_ID = os.getenv("CHANNEL_ID")      # Opsional, contoh: @namachannelkamu

bot = telebot.TeleBot(BOT_TOKEN)
app = Flask(__name__)

# Server web mini agar Render paket gratis tetap aktif (port binding)
@app.route('/')
def home():
    return "Bot Shopee Affiliate Indonesia Aktif!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# Fungsi membuka link pendek Shopee (s.shopee.co.id / shp.ee) menjadi link asli
def expand_shopee_url(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        resp = requests.get(url, headers=headers, allow_redirects=True, timeout=10)
        return resp.url.split('?')[0]
    except Exception:
        return url.split('?')[0]

# Fungsi mengubah link produk shopee.co.id menjadi link affiliate milikmu
def buat_link_affiliate(url_asli):
    clean_url = expand_shopee_url(url_asli)
    
    # Mencari pola ID toko dan ID produk (-i.12345.67890 atau /product/12345/67890)
    match_i = re.search(r'-i\.(\d+)\.(\d+)', clean_url)
    match_p = re.search(r'/product/(\d+)/(\d+)', clean_url)
    
    if match_i:
        shop_id, item_id = match_i.group(1), match_i.group(2)
        base_link = f"https://shopee.co.id/universal-link/product/{shop_id}/{item_id}"
    elif match_p:
        shop_id, item_id = match_p.group(1), match_p.group(2)
        base_link = f"https://shopee.co.id/universal-link/product/{shop_id}/{item_id}"
    else:
        # Jika link halaman toko atau pencarian
        encoded = requests.utils.quote(clean_url, safe='')
        base_link = f"https://shopee.co.id/universal-link?redir={encoded}"

    affiliate_link = (
        f"{base_link}?utm_source=an_{AFFILIATE_ID}"
        f"&utm_medium=affiliates&utm_campaign=-&utm_content=telegram-bot"
    )
    return affiliate_link

@bot.message_handler(commands=['start'])
def start_msg(message):
    bot.reply_to(
        message,
        "Halo! Kirimkan link produk Shopee Indonesia (shopee.co.id atau s.shopee.co.id) ke sini, "
        "nanti otomatis diubah jadi link promo affiliate!"
    )

@bot.message_handler(func=lambda msg: True)
def handle_link(message):
    teks = message.text or ""
    urls = re.findall(r'(https?://(?:www\.)?(?:shopee\.co\.id|s\.shopee\.co\.id|shp\.ee)\S+)', teks)
    
    if not urls:
        return

    hasil_pesan = teks
    for url in urls:
        link_aff = buat_link_affiliate(url)
        hasil_pesan = hasil_pesan.replace(url, link_aff)

    # Balas ke pengirim
    bot.reply_to(message, f"Link Promo Siap Pakai:\n\n{hasil_pesan}")

    # Jika CHANNEL_ID diisi & pengirim adalah pemilik bot, otomatis posting ke Channel
    if CHANNEL_ID:
        try:
            bot.send_message(CHANNEL_ID, f"Rekomendasi Shopee Hari Ini:\n\n{hasil_pesan}")
        except Exception as e:
            print(f"Gagal kirim ke channel: {e}")

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling()
