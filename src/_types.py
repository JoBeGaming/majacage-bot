# Shared types, mainly to get around having to use private types of discord.py

# (c) JoBe, 2026


# pylint: disable=C0115


import collections.abc
import typing

from discord.ext import commands

# -- Mostly copied from discord.py --

P = typing.ParamSpec('P')
T = typing.TypeVar("T")
ContextT_co = typing.TypeVar("ContextT_co",
                             bound=commands.Context[typing.Any],
                             covariant=True)

CogT = typing.TypeVar('CogT', bound=commands.Cog | None)

type Coro[R] = collections.abc.Coroutine[typing.Any, typing.Any, R]

class Check(typing.Protocol[ContextT_co]):  # type: ignore # TypeVar is expected to be invariant
    predicate: collections.abc.Callable[[ContextT_co], Coro[bool]]

    def __call__(self, coro_or_commands: T) -> T: ...


class LoggingSettings(typing.TypedDict):
    file:           typing.NotRequired[str]
    amount_files:   typing.NotRequired[int]
