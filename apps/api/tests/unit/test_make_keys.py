import bcrypt
from cryptography.fernet import Fernet

from scripts import make_keys


def test_keys_are_usable_and_new_each_time():
    first, second = make_keys.make_keys(), make_keys.make_keys()
    Fernet(first["SECRETS_KEY"])
    assert len(first["JWT_SECRET_KEY"]) >= 32
    assert len(first["SHOPPER_ADMIN_API_KEY"]) >= 32
    assert all(first[name] != second[name] for name in first)


def test_password_hash_checks_the_password():
    hashed = make_keys.password_hash("a long password")
    assert bcrypt.checkpw(b"a long password", hashed.encode())
