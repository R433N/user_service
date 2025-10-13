from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()


# This information is from the website the professor has provided.
class Password:
    def __init__(self, password):
        password = password

    # This function hashes users' password
    def get_password_hash(password):
        return password_hash.hash(password)

    # This function compares users' original password and hashed password
    def verify_password(plain_password, hashed_password):
        return password_hash.verify(plain_password, hashed_password)
