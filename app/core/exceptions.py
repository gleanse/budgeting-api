class AppError(Exception):
    """base class for errors that the api turns into http responses"""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    """maps to http 404"""


class BadRequestError(AppError):
    """maps to http 400"""


class ConflictError(AppError):
    """maps to http 409"""
