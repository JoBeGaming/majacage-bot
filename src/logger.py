# Simple logger modified from ORE's Patrick Bot, at
# https://github.com/OpenRedstoneEngineers/Patrick/blob/main/logger.py.

import logging
import logging.handlers
import sys
import typing
lazy import _types
lazy import collections.abc
lazy import datetime

type _FormatStyle = typing.Literal["%", "{", "$"]


RESET: str = "\x1b[0m"
TIMEFMT: str = "%F %H:%M:%S"

class StreamLogFormatter(logging.Formatter):
    """
    Log formatter for terminal streams. This class will format log messages to
    be more readable. The formats use ANSI codes for formatting.
    Each ANSI code starts with `\\x1b[` (ASCII escape code) and ends with m.
    The codes are separated by semicolons. For example, the code `\\x1b[31;1m`
    is red text with bold font.

    The codes are as follows:
    - 0: reset
    - 1: bold
    - 2: dim
    - 3: italic
    - 4: underline
    - 9: strikethrough
    - 30: black text
    - 31: red text
    - 32: green text
    - 33: yellow text
    - 34: blue text
    - 35: magenta text
    - 36: cyan text
    - 37: white text
    - 40: black BG
    - 41: red BG
    - 42: green BG
    - 43: yellow BG
    - 44: blue BG
    - 45: magenta BG
    - 46: cyan BG
    - 47: white BG

    Each record also has format codes for the following:
    - %(name)s: The name of the logger
    - %(asctime)s: The human-readable time the log message was created
    - %(levelno)s: The numeric level of the log message
    - %(levelname)s: The level of the log message
    - %(filename)s: The name of the file the log message was created in
    - %(funcName)s: The name of the function the log message was created in
    These are just a few common ones. You can find the full list at
    https://docs.python.org/3/library/logging.html#logrecord-attributes.
    """

    def __init__(
        self,
        fmt: str | None = None,
        datefmt: str | None = None,
        style: _FormatStyle = "%",
        validate: bool = True,
        *,
        defaults: collections.abc.Mapping[str, typing.Any] | None = None
    ) -> None:
        self.color_names = {
            logging.DEBUG: ("\x1b[30;47;1m", "DEBUG   "),
            logging.INFO: ("\x1b[36;1m", "INFO    "),
            logging.WARNING: ("\x1b[33;1m", "WARNING "),
            logging.ERROR: ("\x1b[31;1m", "ERROR   "),
            logging.CRITICAL: ("\x1b[37;41;1m", "CRITICAL"),
        }

        self.formats = {
            level: logging.Formatter(
                # TODO: REMOVE THE 0; is unnecessary
                f"{RESET}\x1b[0;30;1m%(asctime)s{RESET} \x1b[37;1m{code}{name}"
                f"{RESET} \x1b[0;95;1m%(name)s \x1b[37;1m%(message)s",
                datefmt="%F %H:%M:%S"
            )
            for level, (code, name) in self.color_names.items()
        }

        super().__init__(fmt, datefmt, style, validate, defaults=defaults)

    def format(self, record: logging.LogRecord) -> str:
        log_fmt = self.formats.get(record.levelno, self.formats[logging.INFO])

        if record.exc_info:
            text = log_fmt.formatException(record.exc_info)
            record.exc_text = f"\x1b[31m{text}{RESET}"

        record.exc_info = None

        dt = datetime.datetime.fromtimestamp(record.created)
        record.asctime = dt.strftime(TIMEFMT)

        return log_fmt.format(record)


class FileLogFormatter(logging.Formatter):
    """
    Log formatter for file streams. This class will format log messages to be
    more readable. Unlike the StreamLogFormatter, this class does not use ANSI
    codes for formatting. The formats use the same format as the StreamLogFormatter,
    but without the ANSI codes.
    """

    def __init__(
        self,
        fmt: str | None = None,
        datefmt: str | None = None,
        style: _FormatStyle = "%",
        validate: bool = True,
        *,
        defaults: collections.abc.Mapping[str, typing.Any] | None = None
    ) -> None:
        self.names = {
            logging.DEBUG: "DEBUG",
            logging.INFO: "INFO ",
            logging.WARNING: "WARN ",
            logging.ERROR: "ERROR",
            logging.CRITICAL: "CRIT ",
        }

        self.formats = {
            level: logging.Formatter(
                f"%(asctime)s %(name)s %(levelno)s {name}  %(message)s"
            )
            for level, name in self.names.items()
        }

        super().__init__(fmt, datefmt, style, validate, defaults=defaults)

    def format(self, record: logging.LogRecord) -> str:
        log_fmt = self.formats.get(record.levelno, self.formats[logging.INFO])

        if record.exc_info:
            record.exc_text = log_fmt.formatException(record.exc_info)

        record.exc_info = None

        dt = datetime.datetime.fromtimestamp(record.created)
        record.asctime = dt.strftime(TIMEFMT)

        return log_fmt.format(record)


def setup_logger(
    name: str,
    level: int | str = logging.INFO,
    **logging_settings: typing.Unpack[_types.LoggingSettings]
) -> logging.Logger:
    """
    Setup a logger with the given name and level.
    """

    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Create console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(level)
    ch.setFormatter(StreamLogFormatter())
    logger.addHandler(ch)

    if logging_settings.get("file", ""):
        # Create file handler
        fh = logging.handlers.TimedRotatingFileHandler(
            logging_settings.get("file", "latest.log"),
            when="midnight",
            backupCount=logging_settings.get("amount_files", 7),
        )
        fh.setLevel(level)
        fh.setFormatter(FileLogFormatter())
        logger.addHandler(fh)

    return logger
