"""Create a staff account, or reset an existing account's password, from the command line.

Run:  python create_admin.py you@example.com "Your Name" [admin|editor|sales]
The password is read from a hidden prompt, so it is not saved in shell history.
"""
import getpass
import sys

from app import create_app
from auth import get_password_hash
from models import USER_ROLES, User, db


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    email = sys.argv[1].strip().lower()
    full_name = sys.argv[2].strip()
    role = sys.argv[3] if len(sys.argv) > 3 else "admin"
    if role not in USER_ROLES:
        sys.exit(f"Role must be one of: {', '.join(USER_ROLES)}")

    password = getpass.getpass("New password (at least 8 characters): ")
    if len(password) < 8:
        sys.exit("Password must be at least 8 characters.")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Passwords do not match.")

    with create_app().app_context():
        user = User.query.filter_by(email=email).first()
        if user:
            user.password_hash = get_password_hash(password)
            user.is_admin = True
            user.role = role
            action = "Updated"
        else:
            db.session.add(User(
                email=email,
                full_name=full_name,
                password_hash=get_password_hash(password),
                is_admin=True,
                role=role,
            ))
            action = "Created"
        db.session.commit()
    print(f"{action} {email} with role '{role}'.")


if __name__ == "__main__":
    main()
