"""
数据库迁移脚本
从SQLite迁移到MySQL
"""
import pymysql
import sqlite3
import sys
import os

def migrate_sqlite_to_mysql():
    """将SQLite数据迁移到MySQL"""
    
    sqlite_path = os.path.join(os.path.dirname(__file__), 'sports_exam.db')
    mysql_config = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': 'kill123321',
        'database': 'sports_exam',
        'charset': 'utf8mb4'
    }
    
    if not os.path.exists(sqlite_path):
        print(f"❌ SQLite数据库文件不存在: {sqlite_path}")
        print("请先确保SQLite数据库已创建")
        return False
    
    print("🔄 开始数据迁移...")
    
    try:
        # 连接SQLite
        sqlite_conn = sqlite3.connect(sqlite_path)
        sqlite_cursor = sqlite_conn.cursor()
        
        # 连接MySQL
        mysql_conn = pymysql.connect(**mysql_config)
        mysql_cursor = mysql_conn.cursor()
        
        # 迁移管理员
        print("📦 迁移管理员数据...")
        sqlite_cursor.execute("SELECT id, username, password_hash, role, created_at, last_login FROM admins")
        admins = sqlite_cursor.fetchall()
        for admin in admins:
            mysql_cursor.execute(
                "INSERT INTO admins (id, username, password_hash, role, created_at, last_login) VALUES (%s, %s, %s, %s, %s, %s)",
                admin
            )
        print(f"   ✅ 迁移 {len(admins)} 条管理员记录")
        
        # 迁移学生
        print("📦 迁移学生数据...")
        sqlite_cursor.execute("""
            SELECT id, student_no, name, class_name, gender, password_hash, 
                   face_encoding, face_image_path, created_at, updated_at 
            FROM students
        """)
        students = sqlite_cursor.fetchall()
        for student in students:
            face_encoding = student[6]
            if face_encoding:
                import json
                face_encoding = json.dumps(face_encoding)
            mysql_cursor.execute(
                """INSERT INTO students 
                   (id, student_no, name, class_name, gender, password_hash, 
                    face_encoding, face_image_path, created_at, updated_at) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (student[0], student[1], student[2], student[3], student[4], 
                 student[5], face_encoding, student[7], student[8], student[9])
            )
        print(f"   ✅ 迁移 {len(students)} 条学生记录")
        
        # 迁移考试记录
        print("📦 迁移考试记录...")
        sqlite_cursor.execute("""
            SELECT id, student_id, exam_type, raw_count, manual_count, 
                   final_score, manual_score, score_type, exam_duration,
                   video_path, ollama_evaluation, manual_evaluation,
                   evaluator, status, exam_date, created_at
            FROM exam_records
        """)
        records = sqlite_cursor.fetchall()
        for record in records:
            mysql_cursor.execute(
                """INSERT INTO exam_records 
                   (id, student_id, exam_type, raw_count, manual_count,
                    final_score, manual_score, score_type, exam_duration,
                    video_path, ollama_evaluation, manual_evaluation,
                    evaluator, status, exam_date, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                record
            )
        print(f"   ✅ 迁移 {len(records)} 条考试记录")
        
        # 提交MySQL事务
        mysql_conn.commit()
        print("\n🎉 数据迁移完成!")
        
        # 关闭连接
        sqlite_conn.close()
        mysql_conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"❌ SQLite错误: {e}")
        return False
    except pymysql.Error as e:
        print(f"❌ MySQL错误: {e}")
        print("\n请确保:")
        print("1. MySQL服务已启动")
        print("2. 已执行 mysql_init.sql 创建数据库结构")
        print("3. MySQL配置正确(用户名、密码)")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


def create_mysql_database():
    """创建MySQL数据库(如果不存在)"""
    mysql_config = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': '',
        'charset': 'utf8mb4'
    }
    
    try:
        conn = pymysql.connect(**mysql_config)
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS sports_exam DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.commit()
        conn.close()
        print("✅ 数据库创建成功")
        return True
    except Exception as e:
        print(f"❌ 创建数据库失败: {e}")
        return False


if __name__ == '__main__':
    print("=" * 50)
    print("SQLite → MySQL 数据迁移工具")
    print("=" * 50)
    
    # 先创建数据库
    print("\n[1/2] 创建MySQL数据库...")
    create_mysql_database()
    
    # 执行迁移
    print("\n[2/2] 执行数据迁移...")
    success = migrate_sqlite_to_mysql()
    
    if success:
        print("\n✨ 迁移完成！现在可以启动Flask应用使用MySQL数据库")
    else:
        print("\n❌ 迁移失败，请检查错误信息")
        sys.exit(1)
