"""Backwards-compatible setup.py for pip install -e . support."""

from setuptools import setup, find_packages

setup(
    name="nexus-research",
    version="4.0.0",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "click>=8.1.0",
        "rich>=13.0.0",
        "pyyaml>=6.0",
        "chromadb>=0.4.0",
        "requests>=2.31.0",
        "httpx>=0.25.0",
        "feedparser>=6.0.0",
        "schedule>=1.2.0",
        "jinja2>=3.1.0",
        "pydantic>=2.0.0",
        "beautifulsoup4>=4.12.0",
        "lxml>=4.9.0",
        "python-dateutil>=2.8.0",
    ],
    entry_points={
        "console_scripts": [
            "nexus=nexus.cli:cli",
        ],
    },
)
