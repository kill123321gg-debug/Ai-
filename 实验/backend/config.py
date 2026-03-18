import os

class Config:
    """Flask配置类"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'sports-exam-secret-key-2024'
    
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    
    # 数据库配置
    # 可选值: 'sqlserver', 'mysql', 'sqlite'
    DB_TYPE = os.environ.get('DB_TYPE') or 'mysql'
    
    # SQL Server配置
    DB_SERVER = os.environ.get('DB_SERVER') or 'localhost'
    DB_NAME = os.environ.get('DB_NAME') or 'SportsExam'
    DB_USER = os.environ.get('DB_USER') or 'sa'
    DB_PASSWORD = os.environ.get('DB_PASSWORD') or 'your_password'
    DB_DRIVER = os.environ.get('DB_DRIVER') or 'ODBC Driver 17 for SQL Server'
    
    # MySQL配置
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_PORT = os.environ.get('MYSQL_PORT') or 3306
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'sports_exam'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'kill123321'
    
    # 根据DB_TYPE构建数据库URI
    if DB_TYPE == 'sqlserver':
        SQLALCHEMY_DATABASE_URI = f'mssql+pyodbc://{DB_USER}:{DB_PASSWORD}@{DB_SERVER}/{DB_NAME}?driver={DB_DRIVER.replace(" ", "+")}'
    elif DB_TYPE == 'mysql':
        SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4&auth_plugin=mysql_native_password'
    else:
        # SQLite备用
        SQLALCHEMY_DATABASE_URI = f'sqlite:///{os.path.join(BASE_DIR, "sports_exam.db")}'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # 文件上传配置
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    VIDEO_FOLDER = os.path.join(UPLOAD_FOLDER, 'videos')
    FACE_FOLDER = os.path.join(UPLOAD_FOLDER, 'faces')
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024
    
    # YOLO模型配置
    YOLO_MODEL_PATH = os.environ.get('YOLO_MODEL_PATH') or 'yolov8n-pose.pt'
    YOLO_DETECT_PATH = os.environ.get('YOLO_DETECT_PATH') or 'yolov8n.pt'
    
    # Ollama配置
    OLLAMA_BASE_URL = os.environ.get('OLLAMA_BASE_URL') or 'http://localhost:11434'
    OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL') or 'deepseek-r1'
    FALLBACK_MODELS = ['deepseek-r1', 'qwen:0.5b', 'qwen3:0.6B']
    
    # Gemini API配置（备选方案）
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY') or ''
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL') or 'gemini-2.0-flash'
    USE_GEMINI_FALLBACK = os.environ.get('USE_GEMINI_FALLBACK', 'true').lower() == 'true'
