from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserRegistration(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    display_name: str | None = Field(default=None, max_length=80)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "email": "person@example.com",
                    "password": "<12-128 character passphrase>",
                    "display_name": "Personal account",
                }
            ]
        },
    )

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "email": "person@example.com",
                    "password": "<account passphrase>",
                }
            ]
        },
    )


class UserProfileUpdate(BaseModel):
    email: EmailStr | None = None
    display_name: str | None = Field(default=None, max_length=80)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "email": "person@example.com",
                    "display_name": "Personal account",
                }
            ]
        },
    )

    @model_validator(mode="after")
    def validate_update(self) -> "UserProfileUpdate":
        if not self.model_fields_set:
            raise ValueError("at least one profile field must be provided")
        if "email" in self.model_fields_set and self.email is None:
            raise ValueError("email cannot be null")
        return self

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "current_password": "<current passphrase>",
                    "new_password": "<new 12-128 character passphrase>",
                }
            ]
        },
    )

    @model_validator(mode="after")
    def require_new_password(self) -> "PasswordChange":
        if self.current_password == self.new_password:
            raise ValueError("new password must differ from current password")
        return self


class UserResponse(BaseModel):
    user_id: str
    email: EmailStr
    display_name: str | None
    email_verified: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuthSessionResponse(BaseModel):
    user: UserResponse
    csrf_token: str

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "user": {
                        "user_id": "user_example",
                        "email": "person@example.com",
                        "display_name": "Personal account",
                        "created_at": "2026-01-01T00:00:00Z",
                    },
                    "csrf_token": "<session-bound token>",
                }
            ]
        }
    )


class RegistrationResponse(BaseModel):
    message: str

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": (
                        "If the address can be registered, a verification email "
                        "will be sent."
                    )
                }
            ]
        }
    )


class EmailAddressRequest(BaseModel):
    email: EmailStr

    model_config = ConfigDict(extra="forbid")


class EmailTokenRequest(BaseModel):
    token: str = Field(min_length=32, max_length=128)

    model_config = ConfigDict(extra="forbid")


class PasswordResetRequest(EmailAddressRequest):
    pass


class PasswordResetConfirmation(EmailTokenRequest):
    new_password: str = Field(min_length=12, max_length=128)


class EmailActionResponse(BaseModel):
    message: str
