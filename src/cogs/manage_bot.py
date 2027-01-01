# Cog to allow for management of the bot without having access to console.

# (c) JoBe, 2026


from __future__ import annotations

import logging
import typing
lazy import sys

from discord.ext import commands

import _fakeio
import utils

if typing.TYPE_CHECKING:
    from majacage import Majacage


class Management(commands.Cog):
    """
    Cog to add commands like :meth:`reload` and :meth:`stop` to the bot. These
    commands can only be used by staff/administrators.
    """

    def __init__(self, bot: Majacage) -> None:
        self.bot = bot

    @commands.command(help="Reload the bot's extensions and config.")
    @utils.has_permissions("Staff")
    async def reload(
        self,
        ctx: commands.Context[Majacage],
        /,
        *what: str
    ) -> None:
        await ctx.message.reply(
            f"Reloading {", ".join(what) or "config and extensions"}...",
            delete_after=4.0
        )

        if not what or "config" in what:
            await self.bot.reload_config()

        if not what:
            await self.bot.reload_extensions()

        else:
            cogs = set(what)
            if "config" in what:
                cogs.remove("config")

            for cog in cogs.copy():
                cogs.remove(cog)
                cogs.add(cog.replace("-", "_"))

            if cogs and not cogs & set(self.bot.loaded_extensions):
                await ctx.message.reply(f"Error: Found no cogs with the given "
                                        f"name(s): {", ".join(cogs)}.")
                return

            for extension in cogs & set(self.bot.loaded_extensions):
                if await self.bot.try_unload_extension(extension):
                    self.bot.loaded_extensions.remove(extension)

            if cogs & set(self.bot.loaded_extensions):
                self.bot.logger.error("Couldn't unload %s extension(s)",
                                      len(cogs & set(self.bot.loaded_extensions)))

            for extension in cogs & set(self.bot.all_extensions):
                if await self.bot.try_load_extension(extension):
                    self.bot.loaded_extensions.append(extension)

            self.bot.logger.info("Loaded %s out of %s extensions",
                                 # We take the intersection as loaded_extensions
                                 # might have had elements before the reload.
                                 len(cogs & set(self.bot.loaded_extensions)),
                                 len(cogs & set(self.bot.all_extensions)))

        await ctx.message.delete(delay=3.0)

    @commands.command(help="Stop the bot.")
    @utils.has_permissions("Admin")
    async def stop(self, ctx: commands.Context[Majacage], /) -> None:
        await ctx.message.reply("Stopping bot, saving logs...",
                                delete_after=5.0)

        self.bot.logger.info("Issued stop command, exiting program...")

        for handler in self.bot.logger.handlers:
            if isinstance(handler, logging.FileHandler):
                handler.close()

        sys.stderr = _fakeio.FakeTextIO()
        raise KeyboardInterrupt()


async def setup(bot: Majacage) -> None:
    await bot.add_cog(Management(bot))
