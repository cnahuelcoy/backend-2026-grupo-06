class ErrorAplicacion(Exception):
    """Error controlado con identificador y mensaje separados."""

    def __init__(
        self, code: str, message: str, *, headers: dict[str, str] | None = None
    ):
        self.code = code
        self.message = message
        self.headers = headers or {}
        super().__init__(message)
