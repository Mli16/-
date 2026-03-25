# -*- coding: utf-8 -*-
# --------------------------------------------------------------------------
# المطور: MQ21 (مقتدى علي) - إمبراطورية شات العراق 2026
# التحديث الملكي الشامل: v6.6 (تشغيل كافة أزرار القائمة الجانبية)
# --------------------------------------------------------------------------

import os, json, secrets, random, logging
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, abort, jsonify
from werkzeug.utils import secure_filename

# إعداد السجلات لمراقبة العمليات
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

app = Flask(__name__)
app.secret_key = "MQ21_EMPIRE_GOLDEN_KEY_2026_MAX_SECURITY"

# --- [ الإعدادات والمجلدات ] ---
DB_FILE = 'database.json'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp3', 'mp4', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# --- [ محرك قاعدة البيانات المتطور ] ---

def load_db():
    if not os.path.exists(DB_FILE):
        initial_db = {
            "users": {}, 
            "messages": [], 
            "rooms": ["العامة", "العراق", "بغداد", "المبرمجين"],
            "promo_codes": {"KING": {"points": 5000, "used_by": []}},
            "settings": {"announcement": "مرحباً بكم في إمبراطورية مقتدى علي MQ21"},
            "shop_items": {
                "frame-gold": {"name": "الإطار الملكي", "price": 1500},
                "glow-gold": {"name": "التوهج الذهبي", "price": 2500}
            }
        }
        save_db(initial_db)
        return initial_db
    try:
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error loading DB: {e}")
        return {"users": {}, "messages": []}

def save_db(data):
    try:
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        logging.error(f"Error saving DB: {e}")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- [ المسارات الأساسية ] ---

@app.route('/')
def index():
    if 'username' in session: return redirect(url_for('chat'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    db = load_db()
    is_guest = request.form.get('is_guest') == "true"
    user_input = request.form.get('username', '').strip()
    password = request.form.get('password', '')

    if not user_input: return redirect('/')

    if user_input not in db["users"]:
        db["users"][user_input] = {
            "username": user_input, "password": password, "nickname": user_input, 
            "points": 100, "role": "عضو إمبراطوري", "user_id": str(random.randint(100000, 999999)),
            "avatar": "", "cover": "", "bio": "مرحباً بك في عالمي..",
            "frame_class": "", "glow_class": "", "banner_class": "", "music_url": "",
            "is_muted": False, "is_banned": False, "join_date": datetime.now().strftime("%Y/%m/%d")
        }
        if user_input.lower() == "mq21":
            db["users"][user_input].update({
                "role": "إمبراطور 👑", "points": 999999, 
                "frame_class": "frame-gold", "glow_class": "glow-gold"
            })
        save_db(db)

    if not is_guest and db["users"][user_input]["password"] != password:
        return "⚠️ كلمة المرور خاطئة!", 403

    session['username'] = user_input
    return redirect(url_for('chat'))

@app.route('/chat')
@app.route('/chat/<room>')
def chat(room="العامة"):
    if 'username' not in session: return redirect('/')
    db = load_db()
    user = db["users"].get(session['username'])
    if not user: return redirect('/logout')
    if user.get('is_banned'): return "⚠️ تم نفيك من الإمبراطورية!", 403

    messages = [m for m in db.get("messages", []) if m.get("room") == room][-50:]
    return render_template('chat.html', data=user, messages=messages, rooms=db.get("rooms", []), current_room=room)

# --- [ مسارات القائمة الجانبية المضافة حديثاً ] ---

@app.route('/shop')
def shop():
    if 'username' not in session: return redirect('/')
    db = load_db()
    user = db["users"].get(session['username'])
    return render_template('shop.html', data=user)

@app.route('/admin')
def admin_panel():
    if 'username' not in session or session['username'].lower() != "mq21":
        return "⚠️ عذراً، هذه المنطقة لسيادة الإمبراطور فقط!", 403
    db = load_db()
    return render_template('admin.html', users=db["users"], rooms=db["rooms"])

@app.route('/rooms_settings')
def rooms_settings():
    if 'username' not in session: return redirect('/')
    db = load_db()
    return render_template('rooms.html', rooms=db["rooms"])

@app.route('/wall')
def wall():
    if 'username' not in session: return redirect('/')
    return render_template('wall.html')

# --- [ نظام النقاط والأكواد (API) ] ---

@app.route('/api/add_point', methods=['POST'])
def add_point():
    if 'username' not in session: return jsonify({"error": "Unauthorized"}), 401
    db = load_db()
    username = request.json.get('username')
    if username in db["users"]:
        db["users"][username]["points"] += 1
        save_db(db)
        return jsonify({"new_points": db["users"][username]["points"]})
    return jsonify({"error": "User not found"}), 404

# --- [ إرسال الرسائل والوسائط ] ---

@app.route('/send_message', methods=['POST'])
def send_message():
    if 'username' not in session: return redirect('/')
    db = load_db()
    user = db["users"].get(session['username'])
    if not user or user.get('is_muted'): return redirect(url_for('chat'))

    content = request.form.get('message', '').strip()
    room = request.form.get('room', 'العامة')
    media_url = ""

    if 'media_file' in request.files:
        file = request.files['media_file']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"MSG_{secrets.token_hex(4)}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            media_url = f"/static/uploads/{filename}"

    if content or media_url:
        new_msg = {
            "username": session['username'],
            "nickname": user.get('nickname'),
            "avatar": user.get('avatar'),
            "frame_class": user.get('frame_class'),
            "glow_class": user.get('glow_class'),
            "content": content,
            "media": media_url,
            "room": room,
            "time": datetime.now().strftime("%I:%M %p")
        }
        db.setdefault("messages", []).append(new_msg)
        save_db(db)
    return redirect(url_for('chat', room=room))

# --- [ إدارة البروفايل والخروج ] ---

@app.route('/profile/<username>')
def profile(username):
    db = load_db()
    user = db["users"].get(username)
    if not user: abort(404)
    return render_template('profile.html', data=user)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 81)) 
    app.run(host='0.0.0.0', port=port)
