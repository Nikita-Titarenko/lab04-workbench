"""Entry point for Agents CLI."""

from .env import load_env_file

# Ensure .env variables (including GEMINI_API_KEY) are available before model init.
load_env_file()

from .agent import app

__all__ = ["app"]
