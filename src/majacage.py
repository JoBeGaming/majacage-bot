# Main functionality behind the bot.

# (c) JoBe, 2026


# pylint: disable=R0902


import os
import pathlib
lazy import typing

import discord
from dotenv import load_dotenv

from bot_mixins.extension_loader import ExtensionLoaderMixin
lazy import logger
lazy import utils


def _raise_no_token() -> typing.Never:
    raise ValueError(".env file has no 'TOKEN' defined")


load_dotenv(pathlib.Path(__file__).parent.parent / ".env")

TOKEN: str = os.getenv("TOKEN") or _raise_no_token()


class Majacage(ExtensionLoaderMixin):
    """
    The Majacage bot allows people with given roles to delete messages only in some channels.
    """

    staff_roles: utils.StaffRoles

    perms_roles: utils.MajacagePermissions
    all_perms: dict[str, int]

    logger: logger.logging.Logger

    def __init__(
        self,
        conf_path: str | pathlib.Path = utils.CONF_PATH,
    ) -> None:
        self.conf_path = conf_path
        self.conf = utils.load_conf(self.conf_path)

        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.guilds = True

        super().__init__(command_prefix=self.conf.get("command_prefix", (", ", ",")),   # pylint: disable=E1120 # type: ignore
                         case_insensitive=False, intents=intents)

        self.server_id: int = self.conf["server_id"]
        self.guild: discord.Guild
        self.staff_log_channel: discord.TextChannel

        self.language_channels: dict[str, discord.guild.GuildChannel] = {}
        self.language_roles: dict[str, discord.Role] = {}
        self.language_teacher_roles: dict[str, discord.Role] = {}

        self.staff_roles = self.conf.get("staff_roles", {})
        self.perms_roles = self.conf.get("base_perm_roles", {})

        self.logger = logger.setup_logger(self.conf.get("logger_name", "majacage.logger"))

    async def _set_guild(self) -> None:
        guild = self.get_guild(self.server_id)
        if guild is None:
            raise ValueError("invalid 'server_id' configured")

        self.guild = guild

    async def _set_log_channel(self) -> None:
        channel = await self.guild.fetch_channel(self.conf.get("staff_log_channel_id"))

        if not isinstance(channel, discord.TextChannel):
            raise ValueError("bad 'staff_log_channel_id' configured")  # noqa: TRY004

        self.staff_log_channel = channel

    async def load_roles(self) -> None:
        category_id = self.conf["practice_category_id"]
        languages = list(self.conf["languages"].values())

        role_names: dict[str, str] = {}
        for channel in self.guild.channels:
            if (channel.category_id == category_id
                and channel.name in languages):
                self.language_channels[channel.name] = channel

                role_names[channel.name.replace("-", " ").title()] = channel.name

        teacher_roles = self.conf["languages"]
        for role in self.guild.roles:
            if role.name in role_names:
                language = role_names[role.name]

                self.language_roles[language] = role

            elif role.id in teacher_roles:
                language = teacher_roles[role.id]

                self.language_teacher_roles[language] = role

        self.logger.info("Initialized %s channels and %s roles.",
                         len(self.language_channels),
                         len(self.language_roles) + len(self.language_teacher_roles))

    async def update_config(self, config: utils.MajacageConfig, /) -> None:
        self.conf = config

        self.server_id = self.conf["server_id"]

        await self._set_guild()
        await self._set_log_channel()

        self.staff_roles = self.conf.get("staff_roles", self.staff_roles)
        self.perms_roles = self.conf.get("perms_roles", self.perms_roles)
        self.logger.name = self.conf.get("logger_name", "majacage.logger")

    async def reload_config(self) -> None:
        await self.update_config(utils.load_conf(self.conf_path))

    async def on_ready(self) -> None:
        await self._set_guild()
        await self._set_log_channel()

        await self.load_roles()

        await self.load_extensions(full_reset=True)

        self.logger.info("Loaded all extensions.")


majacage: Majacage = Majacage()
majacage.run(TOKEN)
