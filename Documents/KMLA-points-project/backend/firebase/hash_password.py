import bcrypt

plain_password = "1234"
hashed = bcrypt.hashpw(plain_password.encode(), bcrypt.gensalt()).decode()

print("해시된 비밀번호:", hashed)
