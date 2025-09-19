#!/usr/bin/env python3
"""
Setup script for the Bash Command Executor Flask application.
"""

from setuptools import setup, find_packages

# Read README for long description
try:
    with open("README.md", "r", encoding="utf-8") as fh:
        long_description = fh.read()
except FileNotFoundError:
    long_description = "A Flask application for executing bash commands and bash files via HTTP requests."

setup(
    name="bash-command-executor",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="A Flask application for executing bash commands and bash files via HTTP requests",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/bash-command-executor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Framework :: Flask",
    ],
    python_requires=">=3.8",
    install_requires=[
        "Flask>=2.0.0",
        "Werkzeug>=2.0.0",
        "requests>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=22.0",
            "flake8>=4.0",
            "mypy>=0.900",
        ],
    },
    entry_points={
        "console_scripts": [
            "bash-executor=cypher.app:app",
            "bash-executor-privileged=cypher.privileged_app:main",
            "bash-executor-verify=cypher.verify:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
