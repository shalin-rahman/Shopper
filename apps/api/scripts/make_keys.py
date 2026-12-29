"""Make new keys for a server. Prints them; writes no file.

    python apps/api/scripts/make_keys.py             # the three random keys
    python apps/api/scripts/make_keys.py --password  # SUPERUSER_PASSWORD_HASH (needs bcrypt)
"""
import base64
import getpass
import secrets
import sys


def make_keys() -> dict:
    return {
        "JWT_SECRET_KEY": secrets.token_urlsafe(48),
        "SHOPPER_ADMIN_API_KEY": secrets.token_urlsafe(32),
        # A Fernet key: 32 random bytes, URL-safe base64.
        "SECRETS_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
    }


def password_hash(password: str) -> str:
    import bcrypt

    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def main(args: list) -> int:
    if not args:
        for name, value in make_keys().items():
            print(f"{name}={value}")
        return 0
    if args != ["--password"]:
        print(__doc__)
        return 2
    password = getpass.getpass("Password: ")
    if not password or password != getpass.getpass("Again: "):
        print("The passwords are empty or do not match.", file=sys.stderr)
        return 1
    # bcrypt reads only the first 72 bytes.
    if len(password.encode()) > 72:
        print("Use at most 72 bytes.", file=sys.stderr)
        return 1
    print(f"SUPERUSER_PASSWORD_HASH='{password_hash(password)}'")
    print("In .env keep the single quotes; in the Render dashboard leave them out.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
