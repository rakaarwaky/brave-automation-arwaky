"""
CLI Feature Module.

Re-exports public API from the internal src/ implementation.
"""
import sys

from .src import surface_cli_command
from .src.surface_cli_command import main

sys.modules["modules.cli.src.main"] = surface_cli_command
sys.modules["modules.cli.main"] = surface_cli_command
sys.modules["modules.cli.src.surface_cli_command"] = surface_cli_command

__all__ = ["main", "surface_cli_command"]
