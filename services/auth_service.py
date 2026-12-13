# Registration and login functions. Passwords are stored as secure hashes.
import hashlib
import os
from models.database import get_connection

def hash_password(password, salt=None):
    if len(password) < 6:
        raise ValueError("Password must contain at least 6 characters.")
    salt = salt or os.urandom(16)
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100000)
    return salt.hex() + "$" + hashed.hex()

def password_matches(password, saved_hash):
    salt_text, old_hash = saved_hash.split("$")
    new_hash = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_text), 100000)
    return new_hash.hex() == old_hash

#strip uses unecessary spaces
#create cursor to execute sql statemnts
def register_user(name, email, password):
    name, email = name.strip(), email.strip().lower()
    if not name or "@" not in email:
        raise ValueError("Enter a name and a valid email address.")
    saved_hash = hash_password(password)
    connection = get_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("INSERT INTO users (name,email,password_hash,role) VALUES (%s,%s,%s,'customer')",
                       (name, email, saved_hash))
        connection.commit()
    except Exception:
        connection.rollback()
        raise ValueError("Account could not be created. This email may already be registered.")
    finally:
        cursor.close()
        connection.close()

#fetchone retries matching records from the database and returns the first one as dictinory 
#the password matches check the passowrd with hash stored in the database and returns the info if it matches
def check_login(email, password):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id,name,email,password_hash,role FROM users WHERE email=%s",
                       (email.strip().lower(),))
        user = cursor.fetchone()
        if user and password_matches(password, user["password_hash"]):
            user.pop("password_hash")
            return user
        return None
    finally:
        cursor.close()
        connection.close()
