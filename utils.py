"""
utility module containing multi-use functions and local helpers used throughout the project scope
this module provides common utility functions and helper methods that are used across different parts of the project
"""


# python's built-in function wrappers
from functools import lru_cache

# pip install colorama
# cross-platform terminal colored inputs
from colorama import Fore, Style

# pip install babel
# server-side internationalisation (i18n) and localisation (l10n)
# lower-level babel library for loading compiled .mo translation files directly
from babel.support import Translations

# importing base config parameters
import config


# prints colored terminal output using colorama
def sprint(color: str, content: str) -> None:
    """
    print colored terminal text using colorama

    args:
        color (str): color to print the text in, must be a valid "colorama.Fore" color name
        content (str): actual text to print in color
    """
    print(f"{getattr(Fore, color.upper(), Fore.RESET)}{content}{Style.RESET_ALL}")


@lru_cache(maxsize=None)
def _initialize(locale: str) -> Translations:
    """
    load and cache the compiled .mo translation catalogs, decorated with lru_cache so each locale's file is read from disk exactly once per process lifetime
    """
    # normalize to base lang (en-US -> en)
    locale = locale.split("-")[0]

    # load and return the compiled translation catalog for the given locale
    return Translations.load(config.APP_TRANSLATIONS, [locale])


def translate(string: str, locale: str) -> str:
    """
    translate a string using a specified locale catalog
    """
    try:
        # use the initialized catalog to get the translated string
        return _initialize(locale).ugettext(string)
    except Exception:
        # fallback to the original string if translation loading fails
        return string
