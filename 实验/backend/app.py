"""
Flask应用入口
"""
from flask import Flask, render_template
from flask_cors import CORS
from config import Config
from models.models import db
import os

# PyMySQL兼容处理
import pymysql
pymysql.install_as_MySQLdb()


def create_app(config_class=Config):
    """应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # 直接设置MySQL数据库连接（使用pymysql）
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:kill123321@localhost:3306/sports_exam?charset=utf8mb4'
    
    # 初始化CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # 初始化数据库
    db.init_app(app)
    
    # 创建上传目录
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['VIDEO_FOLDER'], exist_ok=True)
    os.makedirs(app.config['FACE_FOLDER'], exist_ok=True)
    
    # 注册蓝图
    from routes.auth import auth_bp
    from routes.student import student_bp
    from routes.exam import exam_bp
    from routes.evaluate import evaluate_bp
    from routes.ai import ai_bp
    from routes.video import video_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(exam_bp)
    app.register_blueprint(evaluate_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(video_bp)
    
    # 首页路由
    @app.route('/')
    def index():
        return render_template('index.html')
    
    # 管理员后台
    @app.route('/admin.html')
    def admin():
        return render_template('admin.html')
    
    # 学生考试
    @app.route('/exam.html')
    def exam():
        return render_template('exam.html')
    
    # 数据库初始化命令
    @app.cli.command('init-db')
    def init_db():
        """初始化数据库"""
        db.create_all()
        print("数据库表创建成功!")
    
    @app.cli.command('create-admin')
    def create_admin():
        """创建默认管理员"""
        from models.models import Admin
        admin = Admin.query.filter_by(username='admin').first()
        if not admin:
            admin = Admin(username='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("默认管理员创建成功! 用户名: admin, 密码: admin123")
        else:
            print("管理员已存在")
    
    return app


if __name__ == '__main__':
    app = create_app()
    
    with app.app_context():
        try:
            from utils.cv_utils import PoseAnalyzer, FaceRecognitionHelper
            from models.models import Student
            import routes.ai as ai_module
            
            model_path = app.config.get('YOLO_MODEL_PATH', 'yolov8n-pose.pt')
            detect_model_path = app.config.get('YOLO_DETECT_PATH', 'yolov8n.pt')
            ai_module.pose_analyzer = PoseAnalyzer(model_path, detect_model_path)
            print(f"YOLO模型加载成功: {model_path}")
            print(f"YOLO检测模型: {detect_model_path}")
            
            ai_module.face_recognition_helper = FaceRecognitionHelper()
            students = Student.query.filter(Student.face_encoding.isnot(None)).all()
            ai_module.face_recognition_helper.load_known_faces(students)
            print(f"人脸识别模型加载成功，已加载 {len(students)} 个人脸")
            
            print("AI模型初始化成功!")
        except Exception as e:
            print(f"AI模型初始化失败: {e}")
    
    app.run(host='0.0.0.0', port=5001, debug=True)
