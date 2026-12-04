"""Utilidades compartidas por todos los servidores MCP del proyecto."""

from .http import ApiError, get_json

__all__ = ["ApiError", "get_json"]
