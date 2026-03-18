"""
MySQL数据库初始化和修复脚本
"""
import pymysql
import os

def check_and_init_database():
    mysql_config = {
        'host': 'localhost',
        'port': 3306,
        'user': 'root',
        'password': 'kill123321',
        'charset': 'utf8mb4'
    }
    
    print("🔍 检查MySQL连接...")
    
    try:
        conn = pymysql.connect(**mysql_config)
        print("✅ MySQL连接成功!")
        
        cursor = conn.cursor()
        
        # 检查数据库是否存在
        cursor.execute("SHOW DATABASES LIKE 'sports_exam'")
        result = cursor.fetchone()
        
        if not result:
            print("📦 创建数据库 sports_exam...")
            cursor.execute("CREATE DATABASE sports_exam DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print("✅ 数据库创建成功")
        else:
            print("✅ 数据库 sports_exam 已存在")
        
        # 切换到数据库
        conn.select_db('sports_exam')
        
        # 检查表是否存在
        cursor.execute("SHOW TABLES")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"📋 当前表: {tables}")
        
        # 创建表
        if 'admins' not in tables:
            print("📦 创建表 admins...")
            cursor.execute("""
                CREATE TABLE `admins` (
                    `id` INT NOT NULL AUTO_INCREMENT,
                    `username` VARCHAR(64) NOT NULL,
                    `password_hash` VARCHAR(256) NOT NULL,
                    `role` VARCHAR(20) DEFAULT 'admin',
                    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `last_login` DATETIME DEFAULT NULL,
                    PRIMARY KEY (`id`),
                    UNIQUE KEY `uk_username` (`username`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            # 添加默认管理员
            from werkzeug.security import generate_password_hash
            password_hash = generate_password_hash('admin123')
            cursor.execute("INSERT INTO admins (username, password_hash, role) VALUES (%s, %s, %s)", 
                          ('admin', password_hash, 'admin'))
            print("✅ 表 admins 创建成功，已添加默认管理员 (admin/admin123)")
        
        if 'students' not in tables:
            print("📦 创建表 students...")
            cursor.execute("""
                CREATE TABLE `students` (
                    `id` INT NOT NULL AUTO_INCREMENT,
                    `student_no` VARCHAR(32) NOT NULL,
                    `name` VARCHAR(64) NOT NULL,
                    `class_name` VARCHAR(64) DEFAULT NULL,
                    `gender` VARCHAR(10) DEFAULT NULL,
                    `password_hash` VARCHAR(256) DEFAULT NULL,
                    `face_encoding` JSON DEFAULT NULL,
                    `face_image_path` VARCHAR(256) DEFAULT NULL,
                    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    PRIMARY KEY (`id`),
                    UNIQUE KEY `uk_student_no` (`student_no`)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            print("✅ 表 students 创建成功")
        
        if 'exam_records' not in tables:
            print("📦 创建表 exam_records...")
            cursor.execute("""
                CREATE TABLE `exam_records` (
                    `id` INT NOT NULL AUTO_INCREMENT,
                    `student_id` INT NOT NULL,
                    `exam_type` VARCHAR(32) NOT NULL,
                    `raw_count` INT DEFAULT 0,
                    `manual_count` INT DEFAULT NULL,
                    `final_score` FLOAT DEFAULT 0.0,
                    `manual_score` FLOAT DEFAULT NULL,
                    `score_type` VARCHAR(20) DEFAULT 'ai',
                    `exam_duration` INT DEFAULT 0,
                    `video_path` VARCHAR(256) DEFAULT NULL,
                    `ollama_evaluation` TEXT DEFAULT NULL,
                    `manual_evaluation` TEXT DEFAULT NULL,
                    `evaluator` VARCHAR(64) DEFAULT NULL,
                    `status` VARCHAR(20) DEFAULT 'pending',
                    `exam_date` DATETIME DEFAULT CURRENT_TIMESTAMP,
                    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (`id`),
                    KEY `idx_student_id` (`student_id`),
                    KEY `idx_exam_type` (`exam_type`),
                    KEY `idx_status` (`status`),
                    FOREIGN KEY (`student_id`) REFERENCES `students` (`id`) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """)
            print("✅ 表 exam_records 创建成功")
        
        conn.commit()
        
        # 显示最终表
        cursor.execute("SHOW TABLES")
        tables = [t[0] for t in cursor.fetchall()]
        print(f"\n✅ 数据库初始化完成! 当前表: {tables}")
        
        conn.close()
        return True
        
    except pymysql.Error as e:
        print(f"❌ MySQL错误: {e}")
        return False


if __name__ == '__main__':
    print("=" * 50)
    print("MySQL数据库初始化工具")
    print("=" * 50)
    check_and_init_database()
