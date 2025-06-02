import firebase_admin
from firebase_admin import credentials, firestore
import os

# 환경변수에서 키 경로 가져오기
cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

# Firebase 앱 초기화
cred = credentials.Certificate(cred_path)
firebase_admin.initialize_app(cred)

# Firestore client 생성
db = firestore.client()
