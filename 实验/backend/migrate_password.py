"""
数据库迁移脚本 - 添加学生密码字段
"""
import sqlite3
import os

def migrate():
    db_path = os.path.join(os.path.dirname(__file__), 'sports_exam.db')
    
    if not os.path.exists(db_path):
        print(f"数据库文件不存在: {db_path}")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 检查表结构
    cursor.execute("PRAGMA table_info(students)")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"当前字段: {columns}")
    
    # 需要添加的字段
    if 'password_hash' not in columns:
        try:
            cursor.execute('ALTER TABLE students ADD COLUMN password_hash VARCHAR(256)')
            print("添加字段: password_hash")
        except sqlite3.Error as e:
            print(f"添加字段 password_hash 失败: {e}")
    else:
        print("字段 password_hash 已存在")
    
    conn.commit()
    
    # 验证
    cursor.execute("PRAGMA table_info(students)")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"更新后字段: {columns}")
    
    conn.close()
    print("数据库迁移完成!")

if __name__ == '__main__':
    migrate()
