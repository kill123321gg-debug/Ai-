"""
考试记录路由 - 考试记录管理
"""
from flask import Blueprint, request, jsonify
from models.models import db, ExamRecord, Student
from routes.auth import login_required
from sqlalchemy import func

exam_bp = Blueprint('exam', __name__, url_prefix='/api/exams')


@exam_bp.route('', methods=['GET'])
@login_required
def get_exam_records():
    """获取考试记录列表"""
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 10, type=int)
    student_id = request.args.get('student_id', type=int)
    exam_type = request.args.get('exam_type', '')
    score_type = request.args.get('score_type', '')
    status = request.args.get('status', '')
    
    query = ExamRecord.query
    
    if student_id:
        query = query.filter(ExamRecord.student_id == student_id)
    
    if exam_type:
        query = query.filter(ExamRecord.exam_type == exam_type)
    
    if score_type:
        query = query.filter(ExamRecord.score_type == score_type)
    
    if status:
        query = query.filter(ExamRecord.status == status)
    
    total = query.count()
    records = query.order_by(ExamRecord.exam_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'list': [r.to_dict() for r in records],
            'total': total,
            'page': page,
            'page_size': page_size
        }
    })


@exam_bp.route('/<int:record_id>', methods=['GET'])
@login_required
def get_exam_record(record_id):
    """获取单个考试记录"""
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': record.to_dict()
    })


@exam_bp.route('/<int:record_id>', methods=['PUT'])
@login_required
def update_exam_record(record_id):
    """更新考试记录"""
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    data = request.get_json()
    
    if 'raw_count' in data:
        record.raw_count = data['raw_count']
    if 'final_score' in data:
        record.final_score = data['final_score']
    if 'status' in data:
        record.status = data['status']
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '更新成功',
        'data': record.to_dict()
    })


@exam_bp.route('/<int:record_id>', methods=['DELETE'])
@login_required
def delete_exam_record(record_id):
    """删除考试记录"""
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    db.session.delete(record)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '删除成功'
    })


@exam_bp.route('/statistics', methods=['GET'])
@login_required
def get_statistics():
    """获取统计数据"""
    # 考试总人数
    total_students = db.session.query(func.count(func.distinct(ExamRecord.student_id))).scalar() or 0
    
    # 考试总次数
    total_exams = ExamRecord.query.count()
    
    # 各项目统计
    exam_types = ['pull_up', 'push_up', 'sit_up']
    type_stats = {}
    
    for exam_type in exam_types:
        records = ExamRecord.query.filter_by(exam_type=exam_type).all()
        counts = [r.raw_count for r in records if r.raw_count]
        avg_count = sum(counts) / len(counts) if counts else 0
        max_count = max(counts) if counts else 0
        min_count = min(counts) if counts else 0
        
        type_stats[exam_type] = {
            'total': len(records),
            'avg_count': round(avg_count, 1),
            'max_count': max_count,
            'min_count': min_count
        }
    
    # 近期趋势 (最近7天)
    from datetime import datetime, timedelta
    today = datetime.now().date()
    week_ago = today - timedelta(days=6)
    
    daily_stats = []
    for i in range(7):
        day = week_ago + timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        
        count = ExamRecord.query.filter(
            ExamRecord.exam_date >= day_start,
            ExamRecord.exam_date <= day_end
        ).count()
        
        daily_stats.append({
            'date': day.isoformat(),
            'count': count
        })
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': {
            'total_students': total_students,
            'total_exams': total_exams,
            'type_stats': type_stats,
            'daily_stats': daily_stats
        }
    })


@exam_bp.route('/export', methods=['GET'])
@login_required
def export_records():
    """导出考试记录"""
    exam_type = request.args.get('exam_type', '')
    
    query = ExamRecord.query
    if exam_type:
        query = query.filter(ExamRecord.exam_type == exam_type)
    
    records = query.order_by(ExamRecord.exam_date.desc()).all()
    
    # 构建导出数据
    export_data = []
    for r in records:
        export_data.append({
            '学号': r.student.student_no if r.student else '',
            '姓名': r.student.name if r.student else '',
            '考试项目': r.exam_type,
            '原始计数': r.raw_count,
            '最终得分': r.final_score,
            '考试日期': r.exam_date.strftime('%Y-%m-%d %H:%M') if r.exam_date else ''
        })
    
    return jsonify({
        'code': 200,
        'message': '获取成功',
        'data': export_data
    })
