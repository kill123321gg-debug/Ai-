"""
Ollama评价路由 - 智能考试评估
支持本地Ollama和Gemini API
"""
from flask import Blueprint, request, jsonify, session
from models.models import db, ExamRecord
from routes.auth import login_required
from utils.ollama_utils import (
    ai_client, 
    ollama_client,
    build_exam_evaluation_prompt, 
    build_system_prompt,
    gemini_client
)
from config import Config

evaluate_bp = Blueprint('evaluate', __name__, url_prefix='/api/evaluate')


@evaluate_bp.route('', methods=['POST'])
@login_required
def evaluate_exam():
    """
    评价考试 - 调用Ollama生成个性化评价
    """
    data = request.get_json()
    record_id = data.get('record_id')
    
    if not record_id:
        return jsonify({'code': 400, 'message': '缺少记录ID'}), 400
    
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    # 构建Prompt
    student_name = record.student.name if record.student else None
    prompt = build_exam_evaluation_prompt(
        exam_type=record.exam_type,
        count=record.raw_count,
        duration=record.exam_duration,
        student_name=student_name
    )
    system_prompt = build_system_prompt()
    
    # 调用AI服务（自动选择Ollama或Gemini）
    evaluation = ai_client.generate(
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.7,
        max_tokens=500
    )
    
    if evaluation is None:
        return jsonify({'code': 500, 'message': 'Ollama服务不可用'}), 500
    
    # 保存评价结果
    record.ollama_evaluation = evaluation
    record.status = 'evaluated'
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '评价成功',
        'data': {
            'record_id': record_id,
            'evaluation': evaluation
        }
    })


@evaluate_bp.route('/preview', methods=['POST'])
@login_required
def preview_evaluation():
    """
    预览评价 - 不保存，仅预览Ollama生成结果
    """
    data = request.get_json()
    exam_type = data.get('exam_type')
    count = data.get('count')
    duration = data.get('duration')
    student_name = data.get('student_name')
    
    if not exam_type or count is None or not duration:
        return jsonify({'code': 400, 'message': '参数不完整'}), 400
    
    # 构建Prompt
    prompt = build_exam_evaluation_prompt(
        exam_type=exam_type,
        count=count,
        duration=duration,
        student_name=student_name
    )
    system_prompt = build_system_prompt()
    
    # 调用AI服务（自动选择Ollama或Gemini）
    evaluation = ai_client.generate(
        prompt=prompt,
        system_prompt=system_prompt,
        temperature=0.7,
        max_tokens=500
    )
    
    if evaluation is None or "抱歉" in evaluation:
        return jsonify({'code': 500, 'message': 'AI服务不可用，请确保Ollama或Gemini API已配置'}), 500
    
    return jsonify({
        'code': 200,
        'message': '生成成功',
        'data': {
            'evaluation': evaluation
        }
    })


@evaluate_bp.route('/stream', methods=['POST'])
def stream_evaluate():
    """
    流式评价 - SSE实时推送评价内容
    """
    from flask import Response, stream_with_context
    
    data = request.get_json()
    record_id = data.get('record_id')
    
    if not record_id:
        return jsonify({'code': 400, 'message': '缺少记录ID'}), 400
    
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    # 构建Prompt
    student_name = record.student.name if record.student else None
    prompt = build_exam_evaluation_prompt(
        exam_type=record.exam_type,
        count=record.raw_count,
        duration=record.exam_duration,
        student_name=student_name
    )
    system_prompt = build_system_prompt()
    
    def generate():
        full_evaluation = ""
        for chunk in ollama_client.generate_stream(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.7
        ):
            if chunk:
                full_evaluation += chunk
                yield f"data: {chunk}\n\n"
        
        # 保存完整评价
        record.ollama_evaluation = full_evaluation
        record.status = 'evaluated'
        db.session.commit()
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no'
        }
    )


@evaluate_bp.route('/check', methods=['GET'])
def check_ollama():
    """
    检查AI服务状态（支持Ollama和Gemini）
    """
    available = ai_client.is_available()
    models = get_available_models()
    
    return jsonify({
        'code': 200,
        'message': '检查完成',
        'data': {
            'available': available,
            'models': models,
            'current_service': ai_client.service_name,
            'gemini_configured': bool(Config.GEMINI_API_KEY),
            'gemini_available': gemini_client.check_connection() if Config.GEMINI_API_KEY else False
        }
    })


def get_available_models():
    """获取可用模型列表"""
    from utils.ollama_utils import get_available_models as _get_models
    return _get_models()


@evaluate_bp.route('/manual', methods=['POST'])
@login_required
def manual_evaluate():
    """
    人工评价 - 手动修改计数和评分
    """
    from flask import current_app
    
    data = request.get_json()
    record_id = data.get('record_id')
    manual_count = data.get('manual_count')
    manual_score = data.get('manual_score')
    manual_evaluation = data.get('manual_evaluation')
    
    if not record_id:
        return jsonify({'code': 400, 'message': '缺少记录ID'}), 400
    
    if manual_count is None and manual_score is None and not manual_evaluation:
        return jsonify({'code': 400, 'message': '至少需要提供人工计数、评分或评价之一'}), 400
    
    record = ExamRecord.query.get(record_id)
    if not record:
        return jsonify({'code': 404, 'message': '记录不存在'}), 404
    
    username = session.get('username', 'admin')
    
    if manual_count is not None:
        record.manual_count = manual_count
    
    if manual_score is not None:
        record.manual_score = manual_score
    
    if manual_evaluation is not None:
        record.manual_evaluation = manual_evaluation
    
    if manual_count is not None or manual_score is not None:
        record.score_type = 'manual'
        record.evaluator = username
        
        if manual_score is not None:
            record.final_score = manual_score
        elif manual_count is not None:
            from routes.video import calculate_video_score
            record.final_score = calculate_video_score(record.exam_type, manual_count)
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '人工评价保存成功',
        'data': {
            'record_id': record_id,
            'score_type': record.score_type,
            'final_score': record.final_score
        }
    })


@evaluate_bp.route('/batch-manual', methods=['POST'])
@login_required
def batch_manual_evaluate():
    """
    批量人工评价
    """
    data = request.get_json()
    records = data.get('records', [])
    
    if not records:
        return jsonify({'code': 400, 'message': '缺少记录列表'}), 400
    
    updated_count = 0
    for item in records:
        record_id = item.get('record_id')
        manual_count = item.get('manual_count')
        manual_score = item.get('manual_score')
        manual_evaluation = item.get('manual_evaluation')
        
        record = ExamRecord.query.get(record_id)
        if not record:
            continue
        
        if manual_count is not None:
            record.manual_count = manual_count
        
        if manual_score is not None:
            record.manual_score = manual_score
        
        if manual_evaluation is not None:
            record.manual_evaluation = manual_evaluation
        
        if manual_count is not None or manual_score is not None:
            record.score_type = 'manual'
            
            if manual_score is not None:
                record.final_score = manual_score
            elif manual_count is not None:
                from routes.video import calculate_video_score
                record.final_score = calculate_video_score(record.exam_type, manual_count)
        
        updated_count += 1
    
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': f'批量评价完成，成功更新 {updated_count} 条记录',
        'data': {
            'updated_count': updated_count
        }
    })
