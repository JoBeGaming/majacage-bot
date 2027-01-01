# Extension-loader mixin, adding some utility functions to load, unload and reload
# extensions for the bot.

# (c) JoBe, 2026

# pylint: disable=C0115, W0212

lazy import collections.abc
lazy import logging
lazy import pathlib

from discord.ext import commands

import mixins
import mixins._utils

EXTENSION_SUFFIXES: list[str] = [
    ".py", ".python",
]

# By default, all "extensions" are assumed to be located in a directory `/cogs`,
# which is within the bot's root directory. E.g. for some bot "MyBot":
#
# mybot/
#   cogs/
#     cog1.py
#     cog2.py
#   mybot.py
REL_COGS_PATH: str = f"{__file__.replace("\\", "/").rsplit("/", 2)[0]}/cogs" # TODO


def _ext_defaultfactory() -> list[str]:
    path = pathlib.Path(REL_COGS_PATH)

    extensions: list[str] = []
    for ext in path.iterdir():
        if ext.is_file() and ext.suffix in EXTENSION_SUFFIXES:
            pth = ext.resolve().relative_to(path.parent)
            ext_path = str(pth).replace("\\", "/")

            # Can't just removesuffix(file_extension), as there are multiple
            # possible suffixes.
            modname = ext_path.replace("/", ".").rsplit(".", 1)[0]

            # Skip "private" extensions, or cog utiities which are within the
            # same directory. Also skip any module which cannot be imported by
            # python (i.e. the name isn't a valid identifier).
            if not (any(not part.isidentifier() for part in modname.split("."))
                    or modname.rsplit(".", 1)[-1].startswith("_")):
                extensions.append(modname)

    return extensions


MIXIN_REQUIRES: list[str] = []

class ExtensionLoaderMixin(mixins.BotMixin):
    _mixin_names = (
        "try_load_extension",
        "try_unload_extension",
        "load_extensions",
        "unload_extensions",
        "reload_extensions",
    )

    logger: logging.Logger
    loaded_extensions: collections.abc.MutableSequence[str]
    all_extensions: collections.abc.Sequence[str]

    @classmethod
    def use_mixin(
        cls,
        subcls: type[mixins.BotMixin],
        /,
        lateinit: bool = False
    ) -> None:
        cls.check_mixin_attribute(subcls, "logger", lateinit)
        cls.check_mixin_attribute(subcls, "loaded_extensions",
                                  lateinit, defaultfactory=list)
        cls.check_mixin_attribute(subcls, "all_extensions",
                                  lateinit, defaultfactory=_ext_defaultfactory)

        subcls.mixins_contribute.extend(cls._mixin_names)

    async def try_load_extension(
        self,
        extension: str,
        *,
        package: str | None = None,
        default_setup:  None = None,
        setup_name: str = "setup"
    ) -> bool:
        try:
            if mixins._utils.parse_discord_version() >= (3, 0):
                await self.load_extension(
                    extension,
                    package=package,
                    default_setup=default_setup,
                    setup_name=setup_name
                )
            else:
                await self.load_extension(
                    extension,
                    package=package
                )
        except commands.ExtensionAlreadyLoaded:
            return True
        except (commands.ExtensionFailed,
                commands.ExtensionNotFound,
                commands.NoEntryPointError) as err:
            self.logger.error(err)
            return False
        return True

    async def try_unload_extension(
        self,
        extension: str,
        *,
        package: str | None = None,
        ignore_ext_not_loaded: bool = True,
        ignore_ext_not_found: bool = False
    ) -> bool:
        try:
            await self.unload_extension(
                extension,
                package=package,
            )
        except commands.ExtensionNotLoaded:
            return ignore_ext_not_loaded
        except commands.ExtensionNotFound as err:
            self.logger.error(err)
            return ignore_ext_not_found
        return True

    async def load_extensions(self, full_reset: bool = False) -> None:
        if full_reset:
            await self.unload_extensions()

        for extension in self.all_extensions:
            if await self.try_load_extension(extension):
                self.loaded_extensions.append(extension)

        self.logger.info("Loaded %s out of %s extensions",
                         len(self.loaded_extensions),
                         len(self.all_extensions))

    async def unload_extensions(self) -> None:
        for extension in self.loaded_extensions[:]:
            if await self.try_unload_extension(extension):
                self.loaded_extensions.remove(extension)

        if self.loaded_extensions:
            self.logger.error("Couldn't unload %s extension(s)",
                              len(self.loaded_extensions))

    async def reload_extensions(self):
        await self.unload_extensions()
        await self.load_extensions()

        self.logger.info("Reloaded all extensions.")
