"""
数据库迁移脚本 - 添加人工评价相关字段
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
    cursor.execute("PRAGMA table_info(exam_records)")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"当前字段: {columns}")
    
    # 需要添加的字段
    new_columns = {
        'manual_count': 'INTEGER',
        'manual_score': 'REAL',
        'score_type': 'TEXT DEFAULT "ai"',
        'manual_evaluation': 'TEXT',
        'evaluator': 'TEXT'
    }
    
    for col_name, col_type in new_columns.items():
        if col_name not in columns:
            try:
                cursor.execute(f'ALTER TABLE exam_records ADD COLUMN {col_name} {col_type}')
                print(f"添加字段: {col_name}")
            except sqlite3.Error as e:
                print(f"添加字段 {col_name} 失败: {e}")
        else:
            print(f"字段 {col_name} 已存在")
    
    conn.commit()
    
    # 验证
    cursor.execute("PRAGMA table_info(exam_records)")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"更新后字段: {columns}")
    
    conn.close()
    print("数据库迁移完成!")

if __name__ == '__main__':
    migrate()
