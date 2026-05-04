class CPUException(Exception):
    def __init__(self, cause: int):
        self.cause = cause
        super().__init__(f"CPU exception: cause={cause:#04x}")
