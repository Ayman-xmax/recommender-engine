"""
Setup file for the recommendation engine package
Allows installation via: pip install -e .
Or: pip install recommender
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="recommender-engine",
    version="1.0.0",
    author="Your Name",
    author_email="your.email@example.com",
    description="Framework-agnostic ML recommendation engine for e-commerce",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/recommender-engine",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21.0",
        "pandas>=1.3.0",
        "scikit-learn>=1.0.0",
    ],
    extras_require={
        "fastapi": ["fastapi>=0.100.0", "uvicorn>=0.23.0"],
        "django": ["django>=3.2"],
        "flask": ["flask>=2.0.0"],
        "dev": [
            "pytest>=7.0",
            "pytest-cov>=3.0",
            "black>=22.0",
            "flake8>=4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "recommender-cli=recommender.cli:main",
        ],
    },
)
