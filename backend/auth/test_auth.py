import secrets
import unittest
from datetime import timedelta

from backend.auth.security import (
    get_password_hash, verify_password,
    create_access_token, create_refresh_token, decode_token
)

class TestAuthSecurity(unittest.TestCase):
    """
    Unit test suite verifying JWT token generations, claims payload decodings,
    and bcrypt hashing standard verifications.
    """

    def setUp(self):
        self.plain_password = f"UnitTest-{secrets.token_urlsafe(12)}"
        self.user_id = "51af05e6-aca2-48ce-98b1-d4111c819bd2"
        self.email = "unit-admin@example.org"
        self.role = "admin"

    def test_password_hashing(self):
        """Verifies passwords hash and compare correctly, including fallbacks."""
        hashed = get_password_hash(self.plain_password)
        self.assertNotEqual(hashed, self.plain_password)
        
        # Verify matching
        self.assertTrue(verify_password(self.plain_password, hashed))
        # Verify mismatch
        self.assertFalse(verify_password("wrong-password", hashed))

    def test_access_token_creation(self):
        """Verifies JWT access tokens decode, carrying valid identity claims."""
        token = create_access_token(
            subject=self.user_id,
            email=self.email,
            role=self.role,
            expires_delta=timedelta(minutes=5)
        )
        self.assertTrue(isinstance(token, str))

        # Decode token and verify claims
        payload = decode_token(token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload.get("sub"), self.user_id)
        self.assertEqual(payload.get("email"), self.email)
        self.assertEqual(payload.get("role"), self.role)
        self.assertEqual(payload.get("type"), "access")

    def test_refresh_token_creation(self):
        """Verifies JWT refresh tokens decode, showing type parameters."""
        token = create_refresh_token(
            subject=self.user_id,
            expires_delta=timedelta(days=1)
        )
        self.assertTrue(isinstance(token, str))

        payload = decode_token(token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload.get("sub"), self.user_id)
        self.assertEqual(payload.get("type"), "refresh")

    def test_token_expiration(self):
        """Verifies expired tokens fail decoding checks."""
        # Create a token that expires instantly (negative duration)
        token = create_access_token(
            subject=self.user_id,
            email=self.email,
            role=self.role,
            expires_delta=timedelta(seconds=-1)
        )
        
        payload = decode_token(token)
        # Expired token decode must return None
        self.assertIsNone(payload)

if __name__ == "__main__":
    unittest.main()
