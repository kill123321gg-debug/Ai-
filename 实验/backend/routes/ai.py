"""
AI处理路由 - 实时视频流、姿态识别、人脸验证
"""
from flask import Blueprint, request, jsonify, Response, current_app
from models.models import db, Student, ExamRecord
from utils.cv_utils import PoseAnalyzer, FaceRecognitionHelper
import cv2
import numpy as np
import base64
import os
import time
from datetime import datetime

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')


pose_analyzer = None
face_recognition_helper = None
current_exam_state = {
    'student_id': None,
    'exam_type': None,
    'start_time': None,
    'count': 0,
    'video_writer': None,
    'is_recording': False
}


@ai_bp.route('/init-models', methods=['POST'])
def init_models():
    """初始化AI模型"""
    global pose_analyzer, face_recognition_helper
    
    try:
        model_path = current_app.config.get('YOLO_MODEL_PATH', 'yolov8n-pose.pt')
        detect_model_path = current_app.config.get('YOLO_DETECT_PATH', 'yolov8n.pt')
        pose_analyzer = PoseAnalyzer(model_path, detect_model_path)
        
        face_recognition_helper = FaceRecognitionHelper()
        
        students = Student.query.filter(Student.face_encoding.isnot(None)).all()
        face_recognition_helper.load_known_faces(students)
        
        return jsonify({
            'code': 200,
            'message': '模型初始化成功',
            'data': {
                'pose_model_loaded': pose_analyzer is not None,
                'face_recognition_loaded': face_recognition_helper is not None,
                'known_faces_count': len(students)
            }
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': f'模型初始化失败: {str(e)}'}), 500


@ai_bp.route('/verify-face', methods=['POST'])
def verify_face():
    """人脸验证"""
    global face_recognition_helper
    
    data = request.get_json()
    image_data = data.get('image')
    
    if not image_data:
        return jsonify({'code': 400, 'message': '图像数据不能为空'}), 400
    
    try:
        if face_recognition_helper is None:
            face_recognition_helper = FaceRecognitionHelper()
        
        try:
            students = Student.query.filter(Student.face_encoding.isnot(None)).all()
            face_recognition_helper.load_known_faces(students)
        except Exception as db_error:
            print(f"数据库查询错误: {db_error}")
            return jsonify({'code': 500, 'message': f'数据库查询失败: {str(db_error)}'}), 500
        
        img_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(img_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return jsonify({'code': 200, 'message': '图像解码失败或为空', 'data': {'match': False, 'student': None}})
        
        encoding = face_recognition_helper.extract_face_encoding(image)
        
        if encoding is None:
            return jsonify({
                'code': 200,
                'message': '未检测到人脸，请确保脸部对准摄像头',
                'data': {'match': False, 'student': None}
            })
        
        result = face_recognition_helper.recognize_face(encoding)
        
        return jsonify({
            'code': 200,
            'message': '验证完成',
            'data': result
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'code': 200, 'message': f'验证过程异常: {str(e)}', 'data': {'match': False, 'student': None}})


@ai_bp.route('/start-exam', methods=['POST'])
def start_exam():
    """开始考试"""
    global current_exam_state, pose_analyzer
    
    data = request.get_json()
    student_id = data.get('student_id')
    exam_type = data.get('exam_type')
    
    if not student_id or not exam_type:
        return jsonify({'code': 400, 'message': '参数不完整'}), 400
    
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    if pose_analyzer is None:
        model_path = current_app.config.get('YOLO_MODEL_PATH', 'yolov8n-pose.pt')
        detect_model_path = current_app.config.get('YOLO_DETECT_PATH', 'yolov8n.pt')
        pose_analyzer = PoseAnalyzer(model_path, detect_model_path)
    
    pose_analyzer.set_exercise_type(exam_type)
    
    current_exam_state = {
        'student_id': student_id,
        'exam_type': exam_type,
        'start_time': time.time(),
        'count': 0,
        'video_writer': None,
        'is_recording': False
    }
    
    return jsonify({
        'code': 200,
        'message': '考试已开始',
        'data': {
            'student_id': student_id,
            'student_name': student.name,
            'exam_type': exam_type,
            'start_time': current_exam_state['start_time']
        }
    })


@ai_bp.route('/process-frame', methods=['POST'])
def process_frame():
    """处理单帧图像"""
    global pose_analyzer, current_exam_state
    
    if pose_analyzer is None:
        return jsonify({'code': 500, 'message': '模型未初始化'}), 500
    
    data = request.get_json()
    image_data = data.get('image')
    
    if not image_data:
        return jsonify({'code': 400, 'message': '图像数据不能为空'}), 400
    
    try:
        img_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'code': 400, 'message': '图像解码失败'}), 400
        
        count, annotated_frame = pose_analyzer.process_frame(frame)
        
        current_exam_state['count'] = count
        
        _, buffer = cv2.imencode('.jpg', annotated_frame)
        encoded_image = base64.b64encode(buffer).decode('utf-8')
        
        pose_results = pose_analyzer.detect_pose(frame)
        print(f"detect_pose返回: {type(pose_results)}, 长度: {len(pose_results) if pose_results else 0}")
        
        keypoints_json = []
        skeleton = []
        
        if pose_results and len(pose_results) > 0:
            keypoints_data = pose_results[0]  # 第一个元素是关键点数据
            print(f"关键点数据长度: {len(keypoints_data) if keypoints_data else 0}")
            
            if keypoints_data and len(keypoints_data) > 0:
                keypoints_json = pose_analyzer.get_keypoints_json(keypoints_data)
                skeleton = pose_analyzer.get_skeleton_connections()
                print(f"骨架连接: {skeleton}")
                print(f"关键点数量: {len(keypoints_json) if keypoints_json else 0}")
        
        return jsonify({
            'code': 200,
            'message': '处理成功',
            'data': {
                'current_count': count,
                'annotated_image': encoded_image,
                'pose_points': keypoints_json,
                'skeleton': skeleton,
                'exam_duration': int(time.time() - current_exam_state['start_time']) if current_exam_state.get('start_time') else 0
            }
        })
    
    except Exception as e:
        return jsonify({'code': 500, 'message': f'处理失败: {str(e)}'}), 500


@ai_bp.route('/end-exam', methods=['POST'])
def end_exam():
    """结束考试"""
    global current_exam_state
    
    if not current_exam_state['student_id']:
        return jsonify({'code': 400, 'message': '没有进行中的考试'}), 400
    
    exam_duration = int(time.time() - current_exam_state['start_time']) if current_exam_state['start_time'] else 0
    
    count = current_exam_state['count']
    score = calculate_score(current_exam_state['exam_type'], count)
    
    record = ExamRecord(
        student_id=current_exam_state['student_id'],
        exam_type=current_exam_state['exam_type'],
        raw_count=count,
        final_score=score,
        exam_duration=exam_duration,
        status='completed'
    )
    
    db.session.add(record)
    db.session.commit()
    
    current_exam_state = {
        'student_id': None,
        'exam_type': None,
        'start_time': None,
        'count': 0,
        'video_writer': None,
        'is_recording': False
    }
    
    return jsonify({
        'code': 200,
        'message': '考试已结束',
        'data': {
            'record_id': record.id,
            'count': count,
            'score': score,
            'duration': exam_duration
        }
    })


def calculate_score(exam_type, count):
    """计算得分"""
    standards = {
        'pull_up': {'excellent': 20, 'good': 15, 'pass': 10},
        'push_up': {'excellent': 40, 'good': 30, 'pass': 20},
        'sit_up': {'excellent': 50, 'good': 40, 'pass': 30}
    }
    
    if exam_type not in standards:
        return count
    
    standard = standards[exam_type]
    
    if count >= standard['excellent']:
        return 100
    elif count >= standard['good']:
        return 80
    elif count >= standard['pass']:
        return 60
    else:
        return max(0, count * 5)


@ai_bp.route('/status', methods=['GET'])
def get_status():
    """获取当前考试状态"""
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'is_examining': current_exam_state['student_id'] is not None,
            'student_id': current_exam_state['student_id'],
            'exam_type': current_exam_state['exam_type'],
            'count': current_exam_state['count'],
            'duration': int(time.time() - current_exam_state['start_time']) if current_exam_state['start_time'] else 0
        }
    })
