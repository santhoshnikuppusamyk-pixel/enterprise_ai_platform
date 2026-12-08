

from types import SimpleNamespace


from uuid import uuid4


from unittest.mock import AsyncMock, MagicMock



import pytest


from fastapi import HTTPException



from app.auth import routes as auth


from app.auth.schemas import RegisterRequest, LoginRequest


from app.routes import health




def mock_db():


    db = MagicMock()


    transaction = MagicMock()


    transaction.__aenter__ = AsyncMock(return_value=None)


    transaction.__aexit__ = AsyncMock(return_value=False)


    db.begin.return_value = transaction


    db.flush = AsyncMock()


    return db




@pytest.mark.asyncio


async def test_register_success(monkeypatch):


    db = mock_db()



    class FakeTenant:


        def __init__(self, **kwargs):


            self.id = kwargs["id"]


            self.name = kwargs["name"]



    class FakeUser:


        def __init__(self, **kwargs):


            self.id = uuid4()


            self.tenant_id = kwargs["tenant_id"]


            self.email = kwargs["email"]


            self.password_hash = kwargs["password_hash"]



    monkeypatch.setattr(auth, "Tenant", FakeTenant)


    monkeypatch.setattr(auth, "User", FakeUser)


    monkeypatch.setattr(auth, "set_tenant_context", AsyncMock())


    monkeypatch.setattr(auth, "hash_password", lambda value: "hashed")



    request = RegisterRequest(


        tenant_name="Test Tenant",


        email="TEST@EXAMPLE.COM",


        password="TestPassword123!",


    )



    result = await auth.register(request, db)



    assert result.message == "Tenant and user registered successfully"


    assert result.tenant_id is not None


    assert result.user_id is not None


    assert db.add.call_count == 2




@pytest.mark.asyncio


async def test_login_invalid_user(monkeypatch):


    db = mock_db()



    fake_result = MagicMock()


    fake_result.scalar_one_or_none.return_value = None


    db.execute = AsyncMock(return_value=fake_result)



    monkeypatch.setattr(auth, "set_tenant_context", AsyncMock())



    request = LoginRequest(


        tenant_id="11111111-1111-1111-1111-111111111111",


        email="missing@example.com",


        password="WrongPassword123!",


    )



    with pytest.raises(HTTPException) as error:


        await auth.login(request, db)



    assert error.value.status_code == 401




@pytest.mark.asyncio


async def test_login_success(monkeypatch):


    db = mock_db()



    user = SimpleNamespace(


        id=uuid4(),


        tenant_id=uuid4(),


        password_hash="hashed",


    )



    fake_result = MagicMock()


    fake_result.scalar_one_or_none.return_value = user


    db.execute = AsyncMock(return_value=fake_result)



    monkeypatch.setattr(auth, "set_tenant_context", AsyncMock())


    monkeypatch.setattr(auth, "verify_password", lambda p, h: True)


    monkeypatch.setattr(auth, "create_access_token", lambda **kwargs: "test-token")



    request = LoginRequest(


        tenant_id="11111111-1111-1111-1111-111111111111",


        email="USER@example.com",


        password="TestPassword123!",


    )



    result = await auth.login(request, db)



    assert result.access_token == "test-token"




@pytest.mark.asyncio


async def test_get_current_user_without_credentials():


    with pytest.raises(HTTPException) as error:


        await auth.get_current_user(credentials=None, db=MagicMock())



    assert error.value.status_code == 401




@pytest.mark.asyncio


async def test_get_current_user_invalid_token(monkeypatch):


    db = MagicMock()


    monkeypatch.setattr(auth, "decode_access_token", lambda token: None)



    credentials = SimpleNamespace(credentials="invalid")



    with pytest.raises(HTTPException) as error:


        await auth.get_current_user(credentials=credentials, db=db)



    assert error.value.status_code == 401




@pytest.mark.asyncio


async def test_get_current_user_invalid_claims(monkeypatch):


    db = MagicMock()



    monkeypatch.setattr(


        auth,


        "decode_access_token",


        lambda token: {"sub": "invalid-id", "tenant_id": "invalid-id"},


    )



    credentials = SimpleNamespace(credentials="token")



    with pytest.raises(HTTPException) as error:


        await auth.get_current_user(credentials=credentials, db=db)



    assert error.value.status_code == 401




@pytest.mark.asyncio


async def test_get_current_user_not_found(monkeypatch):


    db = MagicMock()



    fake_result = MagicMock()


    fake_result.scalar_one_or_none.return_value = None


    db.execute = AsyncMock(return_value=fake_result)



    monkeypatch.setattr(


        auth,


        "decode_access_token",


        lambda token: {


            "sub": "11111111-1111-1111-1111-111111111111",


            "tenant_id": "22222222-2222-2222-2222-222222222222",


        },


    )



    monkeypatch.setattr(auth, "set_tenant_context", AsyncMock())



    credentials = SimpleNamespace(credentials="token")



    with pytest.raises(HTTPException) as error:


        await auth.get_current_user(credentials=credentials, db=db)



    assert error.value.status_code == 401




@pytest.mark.asyncio


async def test_health_all_services_ok(monkeypatch):


    class FakeConnection:


        async def __aenter__(self):


            return self



        async def __aexit__(self, *args):


            return False



        async def execute(self, query):


            return True



    fake_engine = MagicMock()


    fake_engine.connect.return_value = FakeConnection()



    fake_mongo = MagicMock()


    fake_redis = MagicMock()


    fake_redis.ping.return_value = True



    monkeypatch.setattr(health, "engine", fake_engine)


    monkeypatch.setattr(health, "client", fake_mongo)


    monkeypatch.setattr(


        health.Redis, "from_url", lambda *a, **k: fake_redis


    )



    result = await health.health()



    assert result["status"] == "ok"


    assert all(value == "ok" for value in result["checks"].values())




@pytest.mark.asyncio


async def test_health_postgres_failure(monkeypatch):


    class FakeConnection:


        async def __aenter__(self):


            raise RuntimeError("Database unavailable")



        async def __aexit__(self, *args):


            return False



    fake_engine = MagicMock()


    fake_engine.connect.return_value = FakeConnection()



    fake_mongo = MagicMock()


    fake_redis = MagicMock()


    fake_redis.ping.return_value = True



    monkeypatch.setattr(health, "engine", fake_engine)


    monkeypatch.setattr(health, "client", fake_mongo)


    monkeypatch.setattr(


        health.Redis, "from_url", lambda *a, **k: fake_redis


    )



    result = await health.health()



    assert result["status"] == "degraded"


    assert result["checks"]["postgres"] == "error"


