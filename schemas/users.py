from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CreateUser(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    phone_number: str = Field(min_length=10, pattern=r"^[0-9]{10}$")
    email: EmailStr
    password: str = Field(min_length=6, pattern=r"^[A-Za-z0-9@$!%*?&._-]+$")
    role_id: int = Field(gt=0)
    is_active: bool = Field(default=True)

    @field_validator("password")
    @classmethod
    def check_password(cls, val):
        if len(val.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 UTF-8 bytes"
            )
        return val

    

class UpdateUser(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    first_name: str | None = Field(min_length=1, max_length=50, default=None)
    last_name: str | None = Field(min_length=1, max_length=50, default=None)
    phone_number: str = Field(min_length=10, pattern=r"^[0-9]{10}$", default=None)
    email: EmailStr | None = None

class GetUser(BaseModel):
    id: int
    first_name: str | None = None
    last_name: str | None = None
    phone_number: str | None = None
    email: EmailStr
    role_id: int
    is_active: bool
    model_config = ConfigDict(from_attributes=True)

