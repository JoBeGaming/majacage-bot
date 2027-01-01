# Discord.py version parser and other utilities for mixins.

# (c) JoBe, 2026


import functools
import typing

lazy import discord

__all__ = [
    "parse_discord_version",
]


@typing.final
@functools.total_ordering
class DiscordVersionInfo(typing.NamedTuple):
    """
    Simple structure similar to :attr:`sys.version_info`, but it only supports
    the attributes :attr:`major`, :attr:`minor` and :attr:`micro`. Total-ordering
    is also supported, and for convenience, the class-methods :meth:`from_str` and
    :meth:`from_tuple` are exposed. Different to how :attr:`sys.version_info` does
    it however, we allow the actual type of instances of this class to be accessed,
    instead of a proxy such as `discord.__version__` where we could set attributes
    such as `__module__` and similar, because it is fairly tricky to overwrite some
    `type(obj)` call, although `obj.__class__` itself is pretty simple, if a custom
    `__getattribute__` is used.
    """

    __match_args__ = ("major", "minor", "micro")

    major: int
    minor: int
    micro: int

    @classmethod
    def from_str(cls, string: str, /) -> typing.Self:
        sections: list[int] = []
        for section in string.split("."):
            sections.append(int(section))

        return cls.from_tuple(tuple(sections)) # type: ignore

    @classmethod
    def from_tuple(cls, tup: tuple[int, int] | tuple[int, int, int], /) -> typing.Self:
        # Note: In theory, we could accept tuples with any size above 1. Their
        #       indices after the 2nd one would just be skipped. We don't allow
        #       this in the type-system though, so users can immediately be aware
        #       which size of tuples are expected. We also perform no checks about
        #       the elements being (non-negative) integers.

        length = len(tup)
        major = tup[0] if length > 0 else None
        minor = tup[1] if length > 1 else None
        # Pyright doesn't know that length forces to tuple to have the index 2.
        micro = tup[2] if length > 2 else 0     # type: ignore

        msg = "cannot create DiscordVersionInfo with no {attr} version part"
        if major is None:
            raise ValueError(msg.format(attr="major"))
        if minor is None:
            raise ValueError(msg.format(attr="minor"))

        return cls(major, minor, micro)

    def __repr__(self) -> str:
        return f"{self.major}.{self.minor}.{self.micro}"

    def __hash__(self) -> int:
        return hash((self.major, self.minor, self.micro))

    def __gt__(self, other: object) -> bool:
        if isinstance(other, str):
            other = type(self).from_str(other)

        elif isinstance(other, tuple):
            other = type(self).from_tuple(other) # type: ignore

        if not isinstance(other, DiscordVersionInfo):
            return NotImplemented

        return (self.major > other.major
                or self.minor > other.minor
                or self.micro > other.micro)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            other = type(self).from_str(other)

        elif isinstance(other, tuple):
            other = type(self).from_tuple(other) # type: ignore

        if not isinstance(other, DiscordVersionInfo):
            return NotImplemented

        return (self.major == other.major
                and self.minor == other.minor
                and self.micro == other.micro)


def parse_discord_version(version: str | None = None) -> DiscordVersionInfo:
    """
    Parse the :attr:`discord.__version__` into a struct similar to sys.version_info.
    """

    if version is None:
        version = discord.__version__

    return DiscordVersionInfo.from_str(version)
