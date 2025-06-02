from flask import Blueprint, request, jsonify
from services.user_service import get_user_by_id, verify_password, update_password

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/auth/login', methods=['POST'])
def login():
    data = request.json
    user_id = data.get('id')
    password = data.get('password')

    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    if not verify_password(password, user['passwordHash']):
        return jsonify({"error": "비밀번호가 일치하지 않습니다."}), 401

    return jsonify({
        "message": "로그인 성공",
        "id": user_id,
        "role": user['role'],
        "name": user['name'],
        "class": user['class'],
        "isFirstLogin": user.get('isFirstLogin', True)
    })

@auth_bp.route('/auth/change-password', methods=['POST'])
def change_password():
    data = request.json
    user_id = data.get('id')
    old_pw = data.get('oldPassword')
    new_pw = data.get('newPassword')

    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "사용자를 찾을 수 없습니다."}), 404

    if not verify_password(old_pw, user['passwordHash']):
        return jsonify({"error": "기존 비밀번호가 일치하지 않습니다."}), 403

    update_password(user_id, new_pw)
    return jsonify({"message": "비밀번호가 변경되었습니다."})
