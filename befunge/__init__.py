"""Пакет интерпретатора языка Befunge-93."""

from .debugger import run_debugger
from .interpreter import Befunge, H, W
from .reader import Reader

__all__ = ["Befunge", "Reader", "H", "W", "run_debugger"]
