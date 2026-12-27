from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.catalog import normalize_allergens, normalize_city

DIET_PATTERN = "^(veg|nonveg|jain|eggetarian)$"


def _street_address(value: Optional[dict]) -> dict:
    line1 = str((value or {}).get("line1") or "").strip()
    if not line1 or len(line1) > 200:
        raise ValueError("a delivery address of 1 to 200 characters is required")
    return {**value, "line1": line1}


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    type: Optional[str] = None


class UserSignup(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=72)
    name: Optional[str] = None
    diet: str = Field(default="veg", pattern=DIET_PATTERN)
    allergens: List[str] = Field(default_factory=list)
    default_budget: Optional[int] = Field(default=None, ge=0)
    city: Optional[str] = None
    address: dict

    @field_validator("address")
    @classmethod
    def check_address(cls, value: dict) -> dict:
        return _street_address(value)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, value: List[str]) -> List[str]:
        return normalize_allergens(value)

    @field_validator("city")
    @classmethod
    def check_city(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else normalize_city(value)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    diet: Optional[str] = Field(default=None, pattern=DIET_PATTERN)
    allergens: Optional[List[str]] = None
    default_budget: Optional[int] = Field(default=None, ge=0)
    city: Optional[str] = None
    address: Optional[dict] = None

    # Validators skip omitted fields, so these only reject an explicit null.
    @field_validator("address")
    @classmethod
    def check_address(cls, value: Optional[dict]) -> dict:
        return _street_address(value)

    @field_validator("diet")
    @classmethod
    def diet_not_null(cls, value: Optional[str]) -> str:
        if value is None:
            raise ValueError("diet cannot be null")
        return value

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, value: Optional[List[str]]) -> List[str]:
        if value is None:
            raise ValueError("allergens cannot be null; send [] to clear")
        return normalize_allergens(value)

    @field_validator("city")
    @classmethod
    def check_city(cls, value: Optional[str]) -> Optional[str]:
        return None if value is None else normalize_city(value)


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
    diet: str = Field(default="veg", pattern=DIET_PATTERN)
    allergens: List[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: Optional[int] = Field(default=500, ge=0)
    name: Optional[str] = None

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, value: List[str]) -> List[str]:
        return normalize_allergens(value)

    @field_validator("city")
    @classmethod
    def check_city(cls, value: str) -> str:
        return normalize_city(value)


class EvalTokenResponse(BaseModel):
    token: str
    user_id: UUID
    profile: UserOut