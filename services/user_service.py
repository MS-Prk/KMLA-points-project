import bcrypt
from firebase.firebase_admin_init import db

def get_user_by_id(user_id):
    user_doc = db.collection('users').document(user_id).get()
    return user_doc.to_dict() if user_doc.exists else None

def verify_password(plain_pw, hashed_pw):
    return bcrypt.checkpw(plain_pw.encode('utf-8'), hashed_pw.encode('utf-8'))

def update_password(user_id, new_pw):
    hashed_pw = bcrypt.hashpw(new_pw.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db.collection('users').document(user_id).update({
        "passwordHash": hashed_pw,
        "isFirstLogin": False
    })
