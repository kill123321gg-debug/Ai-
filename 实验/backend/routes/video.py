"""
视频分析路由 - 异步视频处理
"""
from flask import Blueprint, request, jsonify, current_app
from models.models import db, ExamRecord, Student
from utils.cv_utils import PoseAnalyzer
import cv2
import os
import time
import threading
import base64

video_bp = Blueprint('video', __name__, url_prefix='/api/video')


video_analysis_tasks = {}


def analyze_video_async(video_path, record_id, exam_type, app=None):
    """
    异步分析视频 - 参考备份代码改进
    Args:
        video_path: 视频文件路径
        record_id: 考试记录ID
        exam_type: 考试类型
        app: Flask应用实例
    """
    try:
        video_analysis_tasks[record_id]['status'] = 'processing'
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            video_analysis_tasks[record_id]['status'] = 'failed'
            video_analysis_tasks[record_id]['error'] = '无法打开视频文件'
            return
        
        # 获取视频信息
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = total_frames / fps if fps > 0 else 0
        
        # 更新总帧数
        video_analysis_tasks[record_id]['total_frames'] = total_frames
        
        print(f"开始分析视频: {video_path}")
        print(f"总帧数: {total_frames}, FPS: {fps}, 时长: {duration:.2f}秒")
        
        # 初始化姿态分析器
        pose_analyzer = PoseAnalyzer('yolov8n-pose.pt')
        pose_analyzer.set_exercise_type(exam_type)
        
        frame_count = 0
        processed_frames = 0
        valid_frames = 0
        
        # 记录关键点数据（用于后续分析）
        all_keypoints = []
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            # 每5帧处理一次以提高性能（参考备份代码）
            if frame_count % 5 != 0:
                continue
            
            processed_frames += 1
            
            try:
                # 处理帧
                count, annotated_frame = pose_analyzer.process_frame(frame)
                
                # 更新进度
                progress = int((frame_count / total_frames) * 100)
                video_analysis_tasks[record_id]['progress'] = min(progress, 99)
                video_analysis_tasks[record_id]['current_frame'] = frame_count
                video_analysis_tasks[record_id]['current_count'] = count
                
                valid_frames += 1
                
                # 每50帧保存一次关键点数据
                if valid_frames % 50 == 0:
                    print(f"分析进度: {progress}%, 当前计数: {count}")
                
            except Exception as e:
                print(f"分析第{frame_count}帧时出错: {str(e)}")
                continue
        
        cap.release()
        
        # 获取最终结果
        final_count = pose_analyzer.counter
        exam_duration = int(total_frames / fps) if fps > 0 else 0
        
        # 计算得分
        score = calculate_video_score(exam_type, final_count)
        
        print(f"视频分析完成: 总帧数={frame_count}, 有效帧数={valid_frames}")
        print(f"最终结果: count={final_count}, score={score}")
        
        # 更新数据库
        def update_record():
            try:
                record = ExamRecord.query.get(record_id)
                if record:
                    record.raw_count = final_count
                    record.final_score = score
                    record.score_type = 'ai'
                    record.exam_duration = exam_duration
                    record.status = 'completed'
                    db.session.commit()
                    print(f"数据库更新成功: record_id={record_id}")
            except Exception as db_error:
                print(f"更新数据库失败: {str(db_error)}")
                db.session.rollback()
        
        if app:
            with app.app_context():
                update_record()
        else:
            update_record()
        
        # 更新任务状态
        video_analysis_tasks[record_id]['status'] = 'completed'
        video_analysis_tasks[record_id]['progress'] = 100
        video_analysis_tasks[record_id]['final_count'] = final_count
        video_analysis_tasks[record_id]['score'] = score
        
        # 5分钟后清理任务
        def cleanup_task():
            time.sleep(300)
            if record_id in video_analysis_tasks:
                del video_analysis_tasks[record_id]
                print(f"任务 {record_id} 已清理")
        
        threading.Thread(target=cleanup_task, daemon=True).start()
        
    except Exception as e:
        print(f"视频分析出错: {str(e)}")
        video_analysis_tasks[record_id]['status'] = 'failed'
        video_analysis_tasks[record_id]['error'] = str(e)
        
        # 更新数据库错误状态
        try:
            if app:
                with app.app_context():
                    record = ExamRecord.query.get(record_id)
                    if record:
                        record.status = 'failed'
                        db.session.commit()
            else:
                record = ExamRecord.query.get(record_id)
                if record:
                    record.status = 'failed'
                    db.session.commit()
        except Exception as db_error:
            print(f"更新错误状态失败: {str(db_error)}")


def calculate_video_score(exam_type, count):
    """计算视频分析得分 - 使用国家体质健康标准"""
    standards = {
        'pull_up': {
            'excellent': 20, 'good': 17, 'pass': 10,
            'full_score': 100, 'good_score': 90, 'pass_score': 60
        },
        'push_up': {
            'excellent': 50, 'good': 40, 'pass': 25,
            'full_score': 100, 'good_score': 90, 'pass_score': 60
        },
        'sit_up': {
            'excellent': 55, 'good': 45, 'pass': 30,
            'full_score': 100, 'good_score': 90, 'pass_score': 60
        }
    }
    
    if exam_type not in standards:
        return min(100, count * 5)
    
    standard = standards[exam_type]
    
    if count >= standard['excellent']:
        return standard['full_score']
    elif count >= standard['good']:
        score = standard['good_score'] + (count - standard['good']) * 5
        return min(score, standard['good_score'])
    elif count >= standard['pass']:
        score = standard['pass_score'] + (count - standard['pass']) * 4
        return max(score, standard['pass_score'])
    else:
        return max(0, count * 3)


@video_bp.route('/upload', methods=['POST'])
def upload_video():
    """上传视频并创建分析任务"""
    if 'video' not in request.files and 'file' not in request.files:
        return jsonify({'code': 400, 'message': '请选择视频文件'}), 400
    
    video_file = request.files.get('video') or request.files.get('file')
    student_id = request.form.get('student_id', type=int)
    exam_type = request.form.get('exam_type')
    
    if not student_id or not exam_type:
        return jsonify({'code': 400, 'message': '参数不完整'}), 400
    
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    video_folder = current_app.config.get('VIDEO_FOLDER')
    os.makedirs(video_folder, exist_ok=True)
    
    filename = f"{student.student_no}_{int(time.time())}.mp4"
    video_path = os.path.join(video_folder, filename)
    video_file.save(video_path)
    
    record = ExamRecord(
        student_id=student_id,
        exam_type=exam_type,
        video_path=f"/static/uploads/videos/{filename}",
        status='pending'
    )
    db.session.add(record)
    db.session.commit()
    
    task_id = record.id
    video_analysis_tasks[task_id] = {
        'status': 'pending',
        'progress': 0,
        'record_id': record.id,
        'video_path': video_path,
        'exam_type': exam_type
    }
    
    thread = threading.Thread(
        target=analyze_video_async,
        args=(video_path, task_id, exam_type, current_app._get_current_object())
    )
    thread.start()
    
    return jsonify({
        'code': 200,
        'message': '视频上传成功，分析任务已启动',
        'data': {
            'task_id': task_id,
            'record_id': record.id,
            'video_path': record.video_path
        }
    })


@video_bp.route('/status/<int:task_id>', methods=['GET'])
def get_task_status(task_id):
    """获取分析任务状态 - 参考备份代码改进"""
    if task_id not in video_analysis_tasks:
        return jsonify({'code': 404, 'message': '任务不存在'}), 404
    
    task = video_analysis_tasks[task_id]
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'status': task['status'],
            'progress': task.get('progress', 0),
            'current_frame': task.get('current_frame', 0),
            'total_frames': task.get('total_frames', 0),
            'current_count': task.get('current_count', 0),
            'final_count': task.get('final_count'),
            'score': task.get('score'),
            'error': task.get('error')
        }
    })


@video_bp.route('/records', methods=['GET'])
def get_video_records():
    """获取有视频的考试记录"""
    records = ExamRecord.query.filter(
        ExamRecord.video_path.isnot(None),
        ExamRecord.video_path != ''
    ).order_by(ExamRecord.created_at.desc()).all()
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [r.to_dict() for r in records]
    })
