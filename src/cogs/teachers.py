# Cog to allow teachers to remove messages in some channels.

# (c) JoBe, 2027


from __future__ import annotations

import typing

import discord
from discord.ext import commands

import utils

if typing.TYPE_CHECKING:
    from majacage import Majacage


class Teachers(commands.Cog):
    """
    Cog used to give teachers permissions to delete messages in some channels
    only.
    """

    def __init__(self, bot: Majacage) -> None:
        self.bot = bot

    def _fetch_channel_and_role(
        self,
        current: discord.ForumChannel | discord.TextChannel,
        /
    ) -> tuple[discord.guild.GuildChannel, discord.Role] | None:
        for language, lang_channel in self.bot.language_channels.items():
            if lang_channel.id == current.id:
                return lang_channel, self.bot.language_teacher_roles[language]

        return None

    @commands.command(help="Remove the message from this channel.",
                      aliases=["delete", "del", "rem", "rm"])
    @utils.has_permissions("Teacher", "Staff")
    async def remove(
        self,
        ctx: commands.Context[Majacage],
        *reason: str
    ) -> None:
        message = ctx.message
        if message.type != discord.MessageType.reply:
            await ctx.reply("Cannot use this command without replying to a message...",
                            delete_after=10.0)
            await message.delete(delay=5.0)
            return

        ref = message.reference
        if ref is None:
            # Shouldn't be the case due to the previous check. This is more of
            # a way to tell tooling to shut up.
            return

        if (not isinstance(ref.resolved, discord.DeletedReferencedMessage)
            and not ref.resolved is None):
            channel = ref.resolved.channel
            content = ref.resolved.content
            mauthor = ref.resolved.author
            if not isinstance(channel, (discord.TextChannel, discord.Thread)):
                raise TypeError("Invalid channel type")

            if isinstance(channel, discord.Thread):
                check = channel.parent
                if check is None:
                    await ctx.reply("Trying to delete message in thread with no parent...")
                    return

            else:
                check = channel

            result = self._fetch_channel_and_role(check)
            if result is None:
                self.bot.logger.error("Couldn't fetch channel/role for channel %s (%s)",
                                      check.name, check.id)
                await ctx.reply("An error occurred...")
                return

            channel, role = result
            if not isinstance(ctx.author, discord.Member):
                await ctx.reply("Cannot use commands outside of the server...")
                return

            if not role in ctx.author.roles and not utils.has_staff(ctx.author, self.bot):
                await ctx.reply("You don't have the necessary permissions to do this...")
                return

            await self.bot.staff_log_channel.send(
                f"Message in channel {channel.mention} got deleted by {ctx.author.mention}"
                f"{': ' + ' '.join(reason) if reason else '.'}\nOriginal message "
                f"content was:\n> {content}\n\n(Sent by {mauthor.mention})"
            )

            await ref.resolved.delete()
            await message.delete()
            return

        await ctx.reply("Invalid usage...")
        return


async def setup(bot: Majacage) -> None:
    await bot.add_cog(Teachers(bot))
