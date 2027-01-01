# Fake IO protocol implementations.

# (c) JoBe, 2026


import typing


class FakeBinaryIO(typing.BinaryIO):
    """
    Implementation of the :class:`typing.BinaryIO` protocol which does nothing
    at runtime.
    """

    def __enter__(self) -> typing.Self:
        return self

    def write(self, s: typing.Any, /) -> int:
        return 0


class FakeTextIO(typing.TextIO):
    """
    Implementation of the :class:`typing.TextIO` protocol which does nothing
    at runtime.
    """

    def __init__(self) -> None:
        self._buf = FakeBinaryIO()

    @property
    def buffer(self) -> FakeBinaryIO:
        return self._buf

    @property
    def encoding(self) -> str:
        return "utf-8"

    @property
    def errors(self) -> str | None:
        return None

    @property
    def line_buffering(self) -> bool:
        return False

    @property
    def newlines(self) -> typing.Any:
        return None

    def __enter__(self) -> typing.Self:
        return self
