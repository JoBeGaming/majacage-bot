# Mixins base-class.

# (c) JoBe, 2026


import abc
lazy import annotationlib
lazy import collections.abc
lazy import typing

from discord.ext import commands

__all__ = [
    "BotMixin",
    "MixinException",
]

class MixinException(Exception):
    """
    Base-class for mixin related exceptions. If a :class:`BotMixin` isn't supported
    by a bot subclass / instance, this exception will be raised.
    """


_mixin_ignore = sentinel("_mixin_ignore")
_not_given = sentinel("_not_given")


class BotMixin(commands.Bot, abc.ABC):
    """
    Common base-class for all bot mixins. The method :meth:`use_mixin` should be
    overwritten in subclasses, which can use it to check whether a class supports
    the given mixin. There, the mixins can e.g. check if special attributes exist
    (or will exist once the bot is initiated), and whether other mixins that are
    required or aren't supported are used by the bot. For this purpose, mixins may
    modify the :attr:`mixins_contribute`, which is a list of strings with the names
    of all attributes, methods and similar which the mixin adds to the bot. The
    functions :meth:`has_mixin_attribute` and :meth:`check_mixin_attribute` can
    be helpful for such purpose, either checking if an attribute is defined by
    any mixin or the bot itself or allowing to check whether the attribute will
    exist once the bot is running. The :meth:`check_mixin_attribute` also supports
    either attribute defaults, or default-factories for attributes, which are
    functions taking no arguments and returning the default value of the attribute,
    if it is not defined in the class' __init__. To mark attributes as being set
    in a class' __init__ function, make them visible to a call of the function
    :func:`annotationlib.get_annotations`.

    All public methods of this class have an argument `lateinit`, which is initially
    set when initiating the bot subclass. By default, the argument is set to `False`,
    but when it is truthy, mixins will ignore non-existent attributes during
    subclassing and check for their existence once the class is initiated. If a
    mixin isn't supported by the bot subclass, a :exc:`MixinException` is raised.

    The class attributes :attr:`lateinit_checks`, :attr:`lateinit_defaults` and
    :attr:`lateinit_defaultfactories` shouldn't be modified by subclasses.
    """

    mixins_contribute: typing.ClassVar[list[str]] = []
    lateinit_checks: typing.ClassVar[dict[str, type[BotMixin]]] = {}
    lateinit_defaults: typing.ClassVar[dict[str, typing.Any]] = {}
    lateinit_defaultfactories: typing.ClassVar[
        dict[str, collections.abc.Callable[[], typing.Any]]] = {}

    @classmethod
    @abc.abstractmethod
    def use_mixin(cls, subcls: type[BotMixin], /, lateinit: bool = False) -> None:
        raise NotImplementedError(f"'{cls.__name__}' subclasses should overwrite "
                                  f"the 'use_mixin' classmethod")

    @classmethod
    def has_mixin_attribute(cls, subcls: type[BotMixin], attr: str, /) -> bool:
        return (attr in subcls.mixins_contribute
                or attr in annotationlib.get_annotations(subcls))

    @classmethod
    def check_mixin_attribute(
        cls,
        subcls: type[BotMixin],
        attr: str,
        /,
        lateinit: bool = False,
        default: typing.Any = _not_given,
        defaultfactory: collections.abc.Callable[[], typing.Any] = lambda: _not_given
    ) -> None:
        if cls.has_mixin_attribute(subcls, attr):
            return

        if default is not _not_given:
            cls.lateinit_defaults[attr] = default
            lateinit = True

        # Builtin functions and some other special cases don't have a __code__.
        # In those cases we know that we didn't receive the argument-default, so
        # we can continue as if the code compared to be unequal.
        if getattr(defaultfactory, "__code__", None) != (lambda: _not_given).__code__:
            if default is not _not_given:
                raise TypeError("cannot use 'default' in combination with "
                                "'defaultfactory' argument in classmethod "
                                "'check_mixin_attribute'")

            cls.lateinit_defaultfactories[attr] = defaultfactory
            lateinit = True

        if lateinit:
            cls.lateinit_checks[attr] = cls
            cls.__init__ = cls._lateinit # type: ignore
            return

        raise MixinException(f"Cannot use mixin '{cls.__name__}' with class "
                             f"'{subcls.__name__}' which doesn't define "
                             f"'{attr}'. If you are defining the attribute "
                             f"in the __init__ method of your class, add an "
                             f"annotated form of the attribute to the class "
                             f"namespace, or use lateinit=True when subclassing "
                             f"the mixin.")

    @staticmethod
    def _lateinit(self: BotMixin, *args, **kwargs) -> None: # noqa: PLW0211 # pylint: disable=W0211 # type: ignore
        subcls = type(self)
        for attr, cls in subcls.lateinit_checks.items():
            # Try to get any defaults for the attribute.
            default = subcls.lateinit_defaults.get(attr, _mixin_ignore)

            # No default found, fall back to checking for default-factories.
            # If no default exists, but the attribute itself is defined, we
            # still evaluate the default using the defaultfactory (if any).
            if default is _mixin_ignore:
                factory = subcls.lateinit_defaultfactories.get(
                    attr,
                    lambda: _mixin_ignore
                )
                default = factory()

            # Check if the attribute exists, supplying the default if necessary.
            if getattr(self, attr, default) is _mixin_ignore:
                raise MixinException(f"Cannot use mixin '{cls.__name__}' with "
                                     f"class '{subcls.__name__}' which doesn't "
                                     f"define '{attr}'.")

            # The attribute doesn't exist, but we have a valid default. Now we'll
            # just need to set the attribute on the instance, so it can be used
            # later without having to check the defaults each time.
            if not hasattr(self, attr):
                setattr(self, attr, default)

        super().__init__(*args, **kwargs) # type: ignore

    def __init_subclass__(cls, **kwargs: typing.Any) -> None:
        lateinit = kwargs.pop("lateinit", False)

        def _raising_use_mixin(subcls: type, /, lateinit: bool = False) -> typing.Never:
            raise NotImplementedError(f"'{cls.__name__}' subclasses should overwrite "
                                      f"the 'use_mixin' classmethod")

        mro = list(cls.__mro__)
        for base in mro[:mro.index(BotMixin)]:
            if not cls is base:
                getattr(base, "use_mixin", _raising_use_mixin)(cls, lateinit=lateinit)

        return super().__init_subclass__(**kwargs)
