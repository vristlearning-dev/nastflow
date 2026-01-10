from __future__ import annotations
from typing import Any, Optional

class V3BuilderError(Exception):
    """Base exception for all V3 response engine builder errors."""
    def __init__(self, message: str, original_exception: Optional[Exception] = None):
        self.message = message
        self.original_exception = original_exception
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.original_exception:
            return f"{self.message}: Caused by {type(self.original_exception).__name__}: {self.original_exception}"
        return self.message

class SectionBuilderError(V3BuilderError):
    """Raised when there is an error during the section building process."""
    pass

class ViewAssemblerError(V3BuilderError):
    """Raised when there is an error during the view assembly process."""
    pass

class ProfileError(Exception):
    """Base exception for all V3 profile-related errors."""
    pass

class ProfileLoadError(ProfileError):
    """Raised when a response profile cannot be loaded from a given URI."""
    def __init__(self, uri: str, message: str):
        self.uri = uri
        self.message = message
        super().__init__(f"Failed to load profile from '{uri}': {message}")

class InvalidProfileFormatError(ProfileError):
    """Raised when a profile has an invalid format or fails Pydantic validation."""
    def __init__(self, uri: str, message: str):
        self.uri = uri
        self.message = message
        super().__init__(f"Invalid profile format for '{uri}': {message}")

class ProfileRegistrationError(ProfileError):
    """Raised when there is an error registering a profile."""
    pass