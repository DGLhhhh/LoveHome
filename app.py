from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-please-change-in-production'

def init_db():
    conn = sqlite3.connect('test.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  nickname TEXT NOT NULL,
                  is_admin INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS interactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  type TEXT NOT NULL,
                  timestamp TEXT NOT NULL,
                  user_id INTEGER,
                  status TEXT DEFAULT 'pending',
                  FOREIGN KEY (user_id) REFERENCES users(id))''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect('test.db')
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if not session.get('is_admin'):
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    if session.get('is_admin'):
        c = conn.cursor()
        c.execute('''SELECT i.type, i.timestamp, i.status, u.nickname 
                     FROM interactions i 
                     LEFT JOIN users u ON i.user_id = u.id 
                     ORDER BY i.id DESC LIMIT 10''')
        records = c.fetchall()
    else:
        c = conn.cursor()
        c.execute('''SELECT type, timestamp, status FROM interactions 
                     WHERE user_id = ? 
                     ORDER BY id DESC LIMIT 10''', (session['user_id'],))
        records = c.fetchall()
    conn.close()
    return render_template('index.html', records=records, is_admin=session.get('is_admin', False))

@app.route('/record', methods=['POST'])
@login_required
def record_interaction():
    data = request.get_json()
    interaction_type = data.get('type')
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO interactions (type, timestamp, user_id) VALUES (?, ?, ?)', 
              (interaction_type, timestamp, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/records')
@login_required
def get_records():
    conn = get_db_connection()
    if session.get('is_admin'):
        c = conn.cursor()
        c.execute('''SELECT i.type, i.timestamp, i.status, u.nickname 
                     FROM interactions i 
                     LEFT JOIN users u ON i.user_id = u.id 
                     ORDER BY i.id DESC LIMIT 10''')
        records = c.fetchall()
        records = [{'type': r['type'], 'timestamp': r['timestamp'], 'status': r['status'], 'nickname': r['nickname']} for r in records]
    else:
        c = conn.cursor()
        c.execute('''SELECT type, timestamp, status FROM interactions 
                     WHERE user_id = ? 
                     ORDER BY id DESC LIMIT 10''', (session['user_id'],))
        records = c.fetchall()
        records = [{'type': r['type'], 'timestamp': r['timestamp'], 'status': r['status']} for r in records]
    conn.close()
    return jsonify(records)

@app.route('/update-status/<int:interaction_id>', methods=['POST'])
@admin_required
def update_status(interaction_id):
    data = request.get_json()
    new_status = data.get('status')
    
    if new_status not in ['pending', 'processing', 'completed']:
        return jsonify({'success': False, 'message': '无效的状态'})
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('UPDATE interactions SET status = ? WHERE id = ?', (new_status, interaction_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': '状态已更新'})

@app.route('/kitchen')
@login_required
def kitchen():
    menu = [
        {'id': 1, 'name': '爱心早餐', 'emoji': '🍞', 'price': '免费', 'desc': '为你准备温暖的早餐'},
        {'id': 2, 'name': '甜蜜午餐', 'emoji': '🍱', 'price': '免费', 'desc': '营养满满的午间美食'},
        {'id': 3, 'name': '浪漫晚餐', 'emoji': '🍝', 'price': '免费', 'desc': '烛光晚餐等你来享'},
        {'id': 4, 'name': '暖心宵夜', 'emoji': '🍜', 'price': '免费', 'desc': '深夜陪伴的温暖'},
        {'id': 5, 'name': '甜蜜甜点', 'emoji': '🍰', 'price': '免费', 'desc': '幸福满满的甜品时光'},
        {'id': 6, 'name': '特调饮品', 'emoji': '☕', 'price': '免费', 'desc': '为你调制专属饮品'},
    ]
    return render_template('kitchen.html', menu=menu)

@app.route('/order', methods=['POST'])
@login_required
def order_food():
    data = request.get_json()
    food_name = data.get('food_name')
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO interactions (type, timestamp, user_id) VALUES (?, ?, ?)', 
              (f'🍳 点单: {food_name}', timestamp, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'已收到你的点单：{food_name}，马上为你准备~'})

@app.route('/sleep')
@login_required
def sleep():
    stories = [
        {'id': 1, 'title': '星星的故事', 'content': '从前有一颗小星星，它每天晚上都会在天空中眨眼睛...', 'duration': '5分钟'},
        {'id': 2, 'title': '月亮公主', 'content': '月亮公主住在美丽的月亮城堡里，她每天都会给小朋友们讲故事...', 'duration': '8分钟'},
        {'id': 3, 'title': '森林的夜晚', 'content': '夜晚的森林里，小动物们都回家睡觉了，只有萤火虫在轻轻飞舞...', 'duration': '6分钟'},
    ]
    musics = [
        {'id': 1, 'name': '雨声', 'emoji': '🌧️', 'duration': '30分钟'},
        {'id': 2, 'name': '海浪', 'emoji': '🌊', 'duration': '45分钟'},
        {'id': 3, 'name': '森林鸟鸣', 'emoji': '🌲', 'duration': '40分钟'},
    ]
    return render_template('sleep.html', stories=stories, musics=musics)

@app.route('/story', methods=['POST'])
@login_required
def start_story():
    data = request.get_json()
    story_title = data.get('story_title')
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO interactions (type, timestamp, user_id) VALUES (?, ?, ?)', 
              (f'🌙 听故事: {story_title}', timestamp, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'开始播放故事：{story_title}，祝你做个好梦~'})

@app.route('/happy')
@login_required
def happy():
    jokes = [
        {'id': 1, 'question': '为什么数学书总是很忧郁？', 'answer': '因为它有太多的问题！'},
        {'id': 2, 'question': '什么东西越洗越脏？', 'answer': '水！'},
        {'id': 3, 'question': '为什么小鸟不会迷路？', 'answer': '因为它们有自己的小鸟导航！'},
    ]
    sweet_messages = [
        '你是我生命中最美的风景 💕',
        '每天看到你的笑容就是我最大的幸福 💖',
        '你是我疲惫生活中的英雄梦想 ✨',
        '喜欢你，没有道理 💝',
        '余生很长，有你相伴 🌙',
    ]
    return render_template('happy.html', jokes=jokes, sweet_messages=sweet_messages)

@app.route('/send-message', methods=['POST'])
@login_required
def send_message():
    data = request.get_json()
    message = data.get('message')
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO interactions (type, timestamp, user_id) VALUES (?, ?, ?)', 
              (f'😘 甜蜜消息: {message}', timestamp, session['user_id']))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': f'消息已发送：{message}'})

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    username = request.form.get('username')
    password = request.form.get('password')
    
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    
    if user and user['password'] == password:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['nickname'] = user['nickname']
        session['is_admin'] = user['is_admin']
        return redirect(url_for('index'))
    else:
        return render_template('login.html', error='用户名或密码错误')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')
    
    username = request.form.get('username')
    password = request.form.get('password')
    nickname = request.form.get('nickname')
    
    if not username or not password or not nickname:
        return render_template('register.html', error='请填写完整信息')
    
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (username, password, nickname, is_admin) VALUES (?, ?, ?, 0)', 
                     (username, password, nickname))
        conn.commit()
        conn.close()
        return redirect(url_for('login'))
    except sqlite3.IntegrityError:
        conn.close()
        return render_template('register.html', error='用户名已存在')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/admin')
@admin_required
def admin():
    conn = get_db_connection()
    users = conn.execute('SELECT id, username, nickname, is_admin FROM users').fetchall()
    interactions = conn.execute('''SELECT i.id, i.type, i.timestamp, i.status, u.nickname 
                                  FROM interactions i 
                                  LEFT JOIN users u ON i.user_id = u.id 
                                  ORDER BY i.id DESC''').fetchall()
    conn.close()
    return render_template('admin.html', users=users, interactions=interactions)

@app.route('/admin/create-user', methods=['POST'])
@admin_required
def create_user():
    username = request.form.get('username')
    password = request.form.get('password')
    nickname = request.form.get('nickname')
    is_admin = request.form.get('is_admin') == 'on'
    
    if not username or not password or not nickname:
        return redirect(url_for('admin'))
    
    conn = get_db_connection()
    try:
        conn.execute('INSERT INTO users (username, password, nickname, is_admin) VALUES (?, ?, ?, ?)', 
                     (username, password, nickname, 1 if is_admin else 0))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()
    return redirect(url_for('admin'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
