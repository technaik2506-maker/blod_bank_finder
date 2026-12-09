"""Safe CLI command to bootstrap the initial Administrator account.

Usage:
    python -m app.cli.create_admin --username admin_user

Password is read securely from interactive prompt (getpass) or stdin (--password-stdin).
No default username or password is ever hardcoded or seeded automatically.
"""

import argparse
import getpass
import re
import sys

from app.core.config import get_settings
from app.core.constants import UserRole
from app.core.security import hash_password
from app.db.session import build_engine, build_session_factory
from app.repositories.sqlalchemy import SqlAlchemyUserRepository
from app.utils.time import utc_now

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_]{3,32}$")


def bootstrap_admin(
    *,
    username: str,
    password: str,
    user_repo: SqlAlchemyUserRepository,
    allow_additional: bool = False,
) -> int:
    """Create the initial admin account safely; return created user ID."""
    normalized = username.strip().lower()
    if not USERNAME_PATTERN.match(normalized):
        raise ValueError(
            "Username must be 3-32 characters using letters, numbers, or underscores."
        )

    existing_admins = user_repo.list_admins()
    if existing_admins and not allow_additional:
        raise RuntimeError(
            "An administrator account already exists. Pass --allow-additional to create another."
        )

    if user_repo.get_by_username(normalized) is not None:
        raise RuntimeError(f"Username '{normalized}' already exists.")

    password_hash = hash_password(password)
    created = user_repo.create_user(
        username=normalized,
        password_hash=password_hash,
        role=UserRole.ADMIN,
        blood_bank_id=None,
        now=utc_now(),
    )
    return created.id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Safely bootstrap an initial Blood Bank Finder administrator account."
    )
    parser.add_argument(
        "--username",
        required=True,
        help="Administrator username (3-32 letters, digits, underscores).",
    )
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read password from standard input instead of interactive prompt.",
    )
    parser.add_argument(
        "--allow-additional",
        action="store_true",
        help="Allow creating an additional admin account when one already exists.",
    )
    args = parser.parse_args(argv)

    if args.password_stdin:
        password = sys.stdin.readline().rstrip("\r\n")
    else:
        password = getpass.getpass("Enter administrator password (min 8 chars): ")
        confirm = getpass.getpass("Confirm administrator password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    settings = get_settings()
    engine = build_engine(settings)
    factory = build_session_factory(engine)
    try:
        with factory() as session:
            user_repo = SqlAlchemyUserRepository(session)
            user_id = bootstrap_admin(
                username=args.username,
                password=password,
                user_repo=user_repo,
                allow_additional=args.allow_additional,
            )
            print(
                f"Administrator account '{args.username.strip().lower()}' created successfully (id={user_id})."
            )
            return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
