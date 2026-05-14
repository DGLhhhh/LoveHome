import sqlite3

def create_admin_user():
    conn = sqlite3.connect('test.db')
    c = conn.cursor()
    
    try:
        c.execute('INSERT INTO users (username, password, nickname, is_admin) VALUES (?, ?, ?, ?)', 
                 ('admin', 'admin123', '管理员', 1))
        conn.commit()
        print('✅ 管理员账户创建成功！')
        print('用户名: admin')
        print('密码: admin123')
        print('请登录后立即修改密码！')
    except sqlite3.IntegrityError:
        print('⚠️ 管理员账户已存在，跳过创建。')
    
    conn.close()

if __name__ == '__main__':
    create_admin_user()