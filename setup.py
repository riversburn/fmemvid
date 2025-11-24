"""
Setup script for fmemvid - Flutter Orchestrator Python/Memvid
Following /Users/kckc/Desktop/fmemvid/memvid-env protocol
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="fmemvid",
    version="1.0.0",
    author="Flutter Orchestrator Team",
    description="Python-based Flutter Orchestrator with Memvid integration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/kckc/fmemvid",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Code Generators",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "fmemvid=fmemvid.server:main",
            "fmemvid-server=fmemvid.server:run_server",
        ],
    },
    include_package_data=True,
    package_data={
        "fmemvid": [
            "templates/*.jinja2",
            "templates/*.dart",
            "web/*.html",
            "web/assets/*",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/kckc/fmemvid/issues",
        "Source": "https://github.com/kckc/fmemvid",
    },
)