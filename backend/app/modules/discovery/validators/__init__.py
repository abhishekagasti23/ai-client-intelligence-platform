"""Discovery validators package."""
from .phone import PhoneValidator
from .email import EmailValidator, EmailValidationResult

__all__ = ["PhoneValidator", "EmailValidator", "EmailValidationResult"]
