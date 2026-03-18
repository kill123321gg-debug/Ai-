from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()


class Admin(db.Model):
    """管理员模型"""
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='admin')  # admin, super_admin
    created_at = db.Column(db.DateTime, default=datetime.now)
    last_login = db.Column(db.DateTime)
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }


class Student(db.Model):
    """学生模型"""
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    student_no = db.Column(db.String(32), unique=True, nullable=False, index=True)  # 学号
    name = db.Column(db.String(64), nullable=False, index=True)
    class_name = db.Column(db.String(64))  # 班级
    gender = db.Column(db.String(10))  # 性别
    password_hash = db.Column(db.String(256))  # 密码
    face_encoding = db.Column(db.JSON)  # 人脸128维特征向量(JSON格式存储)
    face_image_path = db.Column(db.String(256))  # 人脸图片路径
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # 关联关系
    exam_records = db.relationship('ExamRecord', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self, include_face=False):
        data = {
            'id': self.id,
            'student_no': self.student_no,
            'name': self.name,
            'class_name': self.class_name,
            'gender': self.gender,
            'face_image_path': self.face_image_path,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        if include_face:
            data['face_encoding'] = self.face_encoding
        return data
    
    def set_password(self, password):
        """设置密码"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)


class ExamRecord(db.Model):
    """考试记录模型"""
    __tablename__ = 'exam_records'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    exam_type = db.Column(db.String(32), nullable=False)  # 考试项目: pull_up, push_up, sit_up
    raw_count = db.Column(db.Integer, default=0)  # AI原始计数
    manual_count = db.Column(db.Integer, default=None)  # 人工计数
    final_score = db.Column(db.Float, default=0.0)  # 最终得分
    manual_score = db.Column(db.Float, default=None)  # 人工得分
    score_type = db.Column(db.String(20), default='ai')  # 计分类型: ai, manual
    exam_duration = db.Column(db.Integer, default=0)  # 考试时长(秒)
    video_path = db.Column(db.String(256))  # 视频路径
    ollama_evaluation = db.Column(db.Text)  # AI评价文本
    manual_evaluation = db.Column(db.Text)  # 人工评价文本
    evaluator = db.Column(db.String(64))  # 评分人
    status = db.Column(db.String(20), default='pending')  # pending, completed, evaluated
    exam_date = db.Column(db.DateTime, default=datetime.now)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'student_name': self.student.name if self.student else None,
            'student_no': self.student.student_no if self.student else None,
            'exam_type': self.exam_type,
            'raw_count': self.raw_count,
            'manual_count': self.manual_count,
            'final_score': self.final_score,
            'manual_score': self.manual_score,
            'score_type': self.score_type,
            'exam_duration': self.exam_duration,
            'video_path': self.video_path,
            'ollama_evaluation': self.ollama_evaluation,
            'manual_evaluation': self.manual_evaluation,
            'evaluator': self.evaluator,
            'status': self.status,
            'exam_date': self.exam_date.isoformat() if self.exam_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
