class DomainError(Exception):
    def __init__(self, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.code = code
        self.field = field


def slot_taken():
    return DomainError("SLOT_TAKEN", "Это время уже занято")


def unauthorized():
    return DomainError("UNAUTHORIZED", "Проверьте логин и пароль или получите новый токен")
