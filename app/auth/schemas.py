

from uuid import UUID



from pydantic import BaseModel, Field




class RegisterRequest(BaseModel):


    tenant_name: str = Field(min_length=2, max_length=200)


    email: str = Field(min_length=5, max_length=255)


    password: str = Field(min_length=8, max_length=72)




class LoginRequest(BaseModel):


    tenant_id: UUID


    email: str = Field(min_length=5, max_length=255)


    password: str = Field(min_length=1, max_length=72)




class TokenResponse(BaseModel):


    access_token: str


    token_type: str = "bearer"




class RegisterResponse(BaseModel):


    message: str


    tenant_id: UUID


    user_id: UUID




class UserResponse(BaseModel):


    id: UUID


    tenant_id: UUID


    email: str


    is_active: bool



