"""
学生管理路由 - 学生CRUD、人脸注册
"""
from flask import Blueprint, request, jsonify, current_app
from models.models import db, Student
from routes.auth import login_required
import base64
import cv2
import numpy as np
import os
from utils.cv_utils import FaceRecognitionHelper, save_face_image, detect_face_in_image, validate_face_quality
from werkzeug.utils import secure_filename

student_bp = Blueprint('student', __name__, url_prefix='/api/students')


@student_bp.route('/register', methods=['POST'])
def public_register():
    """
    学生自助注册 - 公开接口
    """
    print("=== 收到学生注册请求 ===")
    
    try:
        data = request.get_json()
        print(f"接收到的数据: {data}")
        
        if not data:
            return jsonify({'code': 400, 'message': '请求数据格式错误'}), 400
        
        student_no = data.get('student_no')
        name = data.get('name')
        class_name = data.get('class_name', '')
        gender = data.get('gender', '男')
        image_data = data.get('image')
        
        if not student_no or not name:
            return jsonify({'code': 400, 'message': '学号和姓名不能为空'}), 400
        
        existing = Student.query.filter_by(student_no=student_no).first()
        if existing:
            return jsonify({'code': 400, 'message': '学号已存在'}), 400
        
        student = Student(
            student_no=student_no,
            name=name,
            class_name=class_name,
            gender=gender
        )
        db.session.add(student)
        db.session.flush()
        
        face_encoding = None
        face_image_path = None
        
        if image_data:
            try:
                img_bytes = base64.b64decode(image_data)
                nparr = np.frombuffer(img_bytes, np.uint8)
                image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if image is not None:
                    face_roi, face_box = detect_face_in_image(image)
                    
                    if face_roi is not None and face_roi.size > 0:
                        is_valid, message = validate_face_quality(face_roi)
                        if is_valid:
                            face_helper = FaceRecognitionHelper()
                            encoding = face_helper.extract_face_encoding(image)
                            
                            if encoding is not None:
                                face_folder = current_app.config.get('FACE_FOLDER')
                                os.makedirs(face_folder, exist_ok=True)
                                face_filename = f"{student.student_no}_{student.id}.jpg"
                                face_path = os.path.join(face_folder, face_filename)
                                save_face_image(face_roi, face_path)
                                
                                face_encoding = encoding
                                face_image_path = f"/static/uploads/faces/{face_filename}"
                                print(f"人脸注册成功: {face_filename}")
                            else:
                                print("人脸编码提取失败")
                        else:
                            print(f"人脸质量验证失败: {message}")
                    else:
                        print("未检测到人脸")
            except Exception as e:
                print(f"人脸处理失败: {str(e)}")
                import traceback
                traceback.print_exc()
        
        student.face_encoding = face_encoding
        student.face_image_path = face_image_path
        db.session.commit()
        
        print(f"学生注册成功: {student_no} - {name}")
        
        return jsonify({
            'code': 200,
            'message': '注册成功',
            'data': {
                'student_id': student.id,
                'student_no': student.student_no,
                'name': student.name
            }
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"注册失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'code': 500, 'message': f'注册失败: {str(e)}'}), 500


@student_bp.route('', methods=['GET'])
@login_required
def get_students():
    """获取学生列表"""
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    keyword = request.args.get('keyword', '')
    class_name = request.args.get('class_name', '')
    
    query = Student.query
    
    if keyword:
        query = query.filter(
            db.or_(
                Student.name.like(f'%{keyword}%'),
                Student.student_no.like(f'%{keyword}%')
            )
        )
    
    if class_name:
        query = query.filter(Student.class_name == class_name)
    
    total = query.count()
    students = query.order_by(Student.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'list': [s.to_dict() for s in students],
            'total': total,
            'page': page,
            'page_size': page_size
        }
    })


@student_bp.route('/<int:student_id>', methods=['GET'])
@login_required
def get_student(student_id):
    """获取单个学生信息"""
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': student.to_dict(include_face=True)
    })


@student_bp.route('', methods=['POST'])
@login_required
def create_student():
    """创建学生"""
    data = request.get_json()
    
    student_no = data.get('student_no')
    name = data.get('name')
    
    if not student_no or not name:
        return jsonify({'code': 400, 'message': '学号和姓名不能为空'}), 400
    
    if Student.query.filter_by(student_no=student_no).first():
        return jsonify({'code': 400, 'message': '学号已存在'}), 400
    
    student = Student(
        student_no=student_no,
        name=name,
        class_name=data.get('class_name', ''),
        gender=data.get('gender', '')
    )
    student.set_password(student_no)
    
    db.session.add(student)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '创建成功',
        'data': student.to_dict()
    })


@student_bp.route('/<int:student_id>', methods=['PUT'])
@login_required
def update_student(student_id):
    """更新学生信息"""
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    data = request.get_json()
    
    if data.get('name'):
        student.name = data['name']
    if data.get('class_name'):
        student.class_name = data['class_name']
    if data.get('gender'):
        student.gender = data['gender']
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '更新成功',
        'data': student.to_dict()
    })


@student_bp.route('/<int:student_id>', methods=['DELETE'])
@login_required
def delete_student(student_id):
    """删除学生"""
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    db.session.delete(student)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '删除成功'
    })


@student_bp.route('/register-face', methods=['POST'])
@login_required
def register_face():
    """
    注册人脸 - 接收base64编码的图像
    """
    data = request.get_json()
    student_id = data.get('student_id')
    image_data = data.get('image')
    
    if not student_id or not image_data:
        return jsonify({'code': 400, 'message': '参数不完整'}), 400
    
    student = Student.query.get(student_id)
    if not student:
        return jsonify({'code': 404, 'message': '学生不存在'}), 404
    
    try:
        img_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(img_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return jsonify({'code': 400, 'message': '图像解码失败'}), 400
        
        face_roi, face_box = detect_face_in_image(image)
        
        if face_roi is None:
            return jsonify({'code': 400, 'message': '未检测到人脸，请确保照片中包含清晰的人脸'}), 400
        
        is_valid, message = validate_face_quality(face_roi)
        if not is_valid:
            return jsonify({'code': 400, 'message': message}), 400
        
        face_helper = FaceRecognitionHelper()
        encoding = face_helper.extract_face_encoding(image)
        
        if encoding is None:
            return jsonify({'code': 400, 'message': '无法提取人脸特征'}), 400
        
        face_folder = current_app.config.get('FACE_FOLDER')
        os.makedirs(face_folder, exist_ok=True)
        face_filename = f"{student.student_no}_{student.id}.jpg"
        face_path = os.path.join(face_folder, face_filename)
        save_face_image(face_roi, face_path)
        
        student.face_encoding = encoding
        student.face_image_path = f"/static/uploads/faces/{face_filename}"
        db.session.commit()
        
        return jsonify({
            'code': 200,
            'message': '人脸注册成功',
            'data': {
                'face_image_path': student.face_image_path
            }
        })
    
    except Exception as e:
        return jsonify({'code': 500, 'message': f'处理失败: {str(e)}'}), 500


@student_bp.route('/batch-import', methods=['POST'])
@login_required
def batch_import():
    """
    批量导入学生
    """
    data = request.get_json()
    students_data = data.get('students', [])
    
    if not students_data:
        return jsonify({'code': 400, 'message': '导入数据为空'}), 400
    
    success_count = 0
    failed_list = []
    
    for item in students_data:
        student_no = item.get('student_no')
        name = item.get('name')
        
        if not student_no or not name:
            failed_list.append({'data': item, 'reason': '学号或姓名缺失'})
            continue
        
        if Student.query.filter_by(student_no=student_no).first():
            failed_list.append({'data': item, 'reason': '学号已存在'})
            continue
        
        student = Student(
            student_no=student_no,
            name=name,
            class_name=item.get('class_name', ''),
            gender=item.get('gender', '')
        )
        db.session.add(student)
        success_count += 1
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': f'导入完成，成功{success_count}条',
        'data': {
            'success_count': success_count,
            'failed_list': failed_list
        }
    })


@student_bp.route('/classes', methods=['GET'])
@login_required
def get_classes():
    """获取所有班级"""
    classes = db.session.query(Student.class_name).distinct().filter(
        Student.class_name != None,
        Student.class_name != ''
    ).all()
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': [c[0] for c in classes]
    })
