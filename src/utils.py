# Utilities for the bot, mainly for handling the configs.

# (c) JoBe, 2026


import collections.abc
import pathlib
import typing

import discord
import yaml
from discord.ext import commands

if typing.TYPE_CHECKING:
    from _types import Check

    from majacage import Majacage


__all__ = [
    "load_conf",
]


MAX_PERMS_IN_ERR: int = 3


class MissingPermissions(commands.MissingPermissions):
    """
    Exception similar to :exc:`~commands.MissingPermissions`, but allowing for
    more control over the message.
    """

    def __init__(self, *permissions: str) -> None: # pylint: disable=W0231
        # Still set `missing_permissions` for compatibility.
        self.missing_permissions = [perm.split(":")[-1] for perm in permissions]

        length = len(self.missing_permissions)
        cut = min(MAX_PERMS_IN_ERR, length)

        perms = discord.utils._human_join(self.missing_permissions[:cut],   # type: ignore
                                          final="or")

        # Number of other options not shown.
        others = f"(or {length - MAX_PERMS_IN_ERR} other options)"

        message = f"You are missing any of the following required permissions to run " \
                  f"this command: {perms}{others if MAX_PERMS_IN_ERR < length else ""}"

        # HACK: We skip `commands.MissingPermissions` at runtime, so we can set
        #       the message ourselves.
        Exception.__init__(self, message) # pylint: disable=W0233


class MajacagePermissions(typing.TypedDict):
    """
    Majacage permissions mapped to a collection of roles for each. If no roles
    are given for some permission, everyone has that permission.
    """

    reload: typing.NotRequired[collections.abc.Container[int]]


class StaffRoles(typing.TypedDict, total=False):
    """
    Staff roles for Majacage. Users with any of these roles will be able to run
    all commands decorated with :func:`has_permissions`.
    """

    administrator: collections.abc.Container[int]
    junior_administrator: collections.abc.Container[int]
    junior_moderator: collections.abc.Container[int]
    moderator: collections.abc.Container[int]
    helper: collections.abc.Container[int]
    junion_helper: collections.abc.Container[int]
    staff: collections.abc.Container[int]


class MajacageConfig(typing.TypedDict):
    """
    Type information for Majacage's main configuration.
    """

    command_prefix: typing.NotRequired[collections.abc.Iterable[str]]
    server_id: int

    logger_name: typing.NotRequired[str]

    # General staff-roles
    staff_roles: typing.NotRequired[StaffRoles]

    # All roles giving the holder certain permissions for the bot.
    base_perm_roles: typing.NotRequired[MajacagePermissions]
    custom_perm_roles: typing.NotRequired[
        dict[str, collections.abc.Collection[int]]
    ]

    practice_category_id: int
    languages: collections.abc.Mapping[int, str]

    staff_log_channel_id: int


CONF_PATH: pathlib.Path = pathlib.Path("../config.yaml").resolve().absolute()


def load_conf(path: str | pathlib.Path = CONF_PATH) -> MajacageConfig:
    with open(path, "r") as stream:
        config = yaml.safe_load(stream)

    return config


def has_staff(
    member: discord.Member,
    bot: Majacage
) -> bool:
    """
    Check if the member has any staff role configured for the bot.
    """

    return any(
        role.id in bot.staff_roles.values() for role in member.roles
    )


def has_permissions(
    *permissions: str,
    add_name: bool = False
) -> Check[commands.Context[Majacage]]:
    """
    Decorator to apply a :class:`~Check` on a given command, such that the
    commands invoker (either message author or app-command user) has to have
    at least one of the given permissions. If add_name is `True` (default `False`)
    an additional permission with the name of the command can be looked up.
    """

    # TODO: ALLOW SOME COMMANDS IN DMS?!

    perms = [perm.replace("-", "_") for perm in permissions]

    async def predicate(ctx: commands.Context[Majacage]) -> bool:
        if not isinstance(ctx.author, discord.Member):
            # Skip for everyone who already left.
            return False

        # TODO: CACHE DIS AS MUCH AS POSSIBLE
        if add_name and ctx.command:
            perms.append(ctx.command.name)

        roles = [ctx.bot.perms_roles.get(perm, -1) for perm in perms]

        for role in ctx.author.roles:
            if role.id in roles or role.name in perms:
                return True

        raise MissingPermissions(*perms)

    return commands.check(predicate) # type: ignore
