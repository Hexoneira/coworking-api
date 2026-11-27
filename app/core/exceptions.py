from fastapi import HTTPException, status


class AppException(HTTPException):
    def __init__(self, status_code: int, message: str, error_code: str, **extra):
        self.message = message
        self.error_code = error_code
        self.extra = extra
        super().__init__(status_code=status_code, detail=message)


def not_found(message: str = "Recurso no encontrado") -> AppException:
    return AppException(status.HTTP_404_NOT_FOUND, message, "NOT_FOUND")


def access_denied(message: str = "Acceso denegado") -> AppException:
    return AppException(status.HTTP_403_FORBIDDEN, message, "ACCESS_DENIED")
