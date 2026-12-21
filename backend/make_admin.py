"""Make an existing account an administrator.

Usage: docker compose exec api python make_admin.py someone@example.com
"""

import sys

from sqlalchemy import select

from app.db.models import User, UserRole
from app.db.session import get_session


def main(email: str) -> None:
    session = next(get_session())
    user = session.scalars(select(User).where(User.email == email.strip().lower())).one_or_none()
    if user is None:
        raise SystemExit(f"No account with the email {email}. Sign up first.")
    user.role = UserRole.ADMIN
    session.commit()
    print(f"{user.email} is now an administrator.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
