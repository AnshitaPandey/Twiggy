from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None


class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    name: Optional[str] = None
    diet: str = Field(default="veg", pattern="^(veg|nonveg|jain|eggetarian)$")
    allergens: List[str] = Field(default_factory=list)
    default_budget: Optional[int] = Field(default=None, ge=0)
    city: Optional[str] = None
    address: Optional[dict] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    diet: Optional[str] = Field(default=None, pattern="^(veg|nonveg|jain|eggetarian)$")
    allergens: Optional[List[str]] = None
    default_budget: Optional[int] = Field(default=None, ge=0)
    city: Optional[str] = None
    address: Optional[dict] = None


class UserOut(BaseModel):
    id: UUID
    email: str
    name: Optional[str] = None
    diet: str
    allergens: List[str]
    default_budget: Optional[int] = None
    city: Optional[str] = None
    address: Optional[dict] = None
    is_eval_user: bool = False

    model_config = {"from_attributes": True}


class EvalTokenRequest(BaseModel):
    diet: str = Field(default="veg", pattern="^(veg|nonveg|jain|eggetarian)$")
    allergens: List[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: Optional[int] = Field(default=500, ge=0)
    name: Optional[str] = None


class EvalTokenResponse(BaseModel):
    token: str
    user_id: UUID
    profile: UserOut