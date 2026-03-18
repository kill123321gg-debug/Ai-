"""
认证路由 - 管理员登录注册
"""
from flask import Blueprint, request, jsonify, session
from models.models import db, Admin
from functools import wraps
import datetime

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def login_required(f):
    """登录装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return jsonify({'code': 401, 'message': '未登录'}), 401
        return f(*args, **kwargs)
    return decorated_function


@auth_bp.route('/login', methods=['POST'])
def login():
    """管理员登录"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
    
    admin = Admin.query.filter_by(username=username).first()
    
    if not admin or not admin.check_password(password):
        return jsonify({'code': 401, 'message': '用户名或密码错误'}), 401
    
    admin.last_login = datetime.datetime.now()
    db.session.commit()
    
    session['admin_id'] = admin.id
    session['username'] = admin.username
    session['role'] = admin.role
    
    return jsonify({
        'code': 200,
        'message': '登录成功',
        'data': admin.to_dict()
    })


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """退出登录"""
    session.clear()
    return jsonify({'code': 200, 'message': '退出成功'})


@auth_bp.route('/check', methods=['GET'])
def check_login():
    """检查登录状态"""
    if 'admin_id' in session:
        return jsonify({
            'code': 200,
            'logged_in': True,
            'user': {
                'id': session.get('admin_id'),
                'username': session.get('username'),
                'role': session.get('role')
            }
        })
    return jsonify({'code': 200, 'logged_in': False})


@auth_bp.route('/register', methods=['POST'])
def register():
    """管理员注册"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'code': 400, 'message': '用户名和密码不能为空'}), 400
    
    if Admin.query.filter_by(username=username).first():
        return jsonify({'code': 400, 'message': '用户名已存在'}), 400
    
    admin = Admin(username=username)
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    
    return jsonify({
        'code': 200,
        'message': '注册成功',
        'data': admin.to_dict()
    })
