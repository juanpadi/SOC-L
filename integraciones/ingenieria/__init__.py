"""Interoperabilidad de ingeniería del centro avanzado. La autoridad sigue en SOCL."""

from .lector import yamcs
from .perfil import analizar, decode_tm, encode_tm, xmldb
from .web import registrar

__all__ = ["analizar", "decode_tm", "encode_tm", "registrar", "xmldb", "yamcs"]
