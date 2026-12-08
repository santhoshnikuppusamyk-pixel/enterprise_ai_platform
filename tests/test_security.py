
from datetime import timedelta

from app.auth.security import (

    hash_password,

    verify_password,

    create_access_token,

    decode_access_token,

)

def test_password_hash_and_verify():

    hashed = hash_password("TestPassword123!")

    assert hashed != "TestPassword123!"

    assert verify_password("TestPassword123!", hashed)

    assert not verify_password("WrongPassword123!", hashed)

def test_create_and_decode_token():

    token = create_access_token(

        subject="user-123",

        tenant_id="tenant-123",

    )

    payload = decode_access_token(token)

    assert payload is not None

    assert payload["sub"] == "user-123"

    assert payload["tenant_id"] == "tenant-123"

def test_decode_invalid_token():

    assert decode_access_token("invalid.token.value") is None

def test_expired_token():

    token = create_access_token(

        subject="user-123",

        tenant_id="tenant-123",

        expires_delta=timedelta(seconds=-1),

    )

    assert decode_access_token(token) is None

