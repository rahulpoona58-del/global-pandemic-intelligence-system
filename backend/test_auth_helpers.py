"""
Test-only authentication helper generating ephemeral credentials at runtime so
production seed code and test suites never rely on hardcoded credentials.
"""
from __future__ import annotations

import secrets
import uuid
from typing import Tuple

from backend.auth.security import get_password_hash
from backend.database.models import User
from backend.database.session import SessionLocal


def ensure_test_operator(role: str = "administrator", email: str | None = None) -> Tuple[str, str]:
    """
    Creates or updates a test-only operator user in the database with an
    ephemeral runtime password and returns `(email, plain_password)`.
    """
    target_email = (email or f"test-{role}@example.org").lower()
    ephemeral_password = f"EocTest-{secrets.token_urlsafe(12)}!"

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == target_email).first()
        hashed = get_password_hash(ephemeral_password)
        if not user:
            user = User(
                id=uuid.uuid4(),
                email=target_email,
                hashed_password=hashed,
                full_name=f"EOC Test {role.title()}",
                role=role,
                is_active=True,
            )
            db.add(user)
        else:
            user.hashed_password = hashed
            user.role = role
            user.is_active = True
        db.commit()
        return target_email, ephemeral_password
    finally:
        db.close()
