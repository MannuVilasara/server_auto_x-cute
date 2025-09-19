"""
Bash Command Executor Package

A Flask application for executing bash commands and bash files via HTTP requests.
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from .app import main

__all__ = ["main"]
