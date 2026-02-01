from setuptools import setup, find_packages
import os
from pathlib import Path

# Read the contents of README.md
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

# Read requirements
with open('requirements.txt') as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

# Read test requirements if the file exists
test_requirements = []
if os.path.exists('test-requirements.txt'):
    with open('test-requirements.txt') as f:
        test_requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]

# Get package version
version = {}
with open("src/robo_advisor/__init__.py") as fp:
    exec(fp.read(), version)

setup(
    name="robo-advisor",
    version=version.get("__version__", "0.1.0"),
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=requirements,
    tests_require=test_requirements,
    python_requires=">=3.8,<3.12",
    
    # Metadata
    author="Robo-Advisor Team",
    author_email="support@robo-advisor.ai",
    description="An AI-powered robo-advisor for automated trading and portfolio management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/robo-advisor/robo-advisor",
    project_urls={
        "Bug Tracker": "https://github.com/robo-advisor/robo-advisor/issues",
        "Documentation": "https://robo-advisor.readthedocs.io/",
        "Source Code": "https://github.com/robo-advisor/robo-advisor",
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial",
        "Topic :: Office/Business :: Financial :: Investment",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Information Analysis",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords=[
        "trading",
        "investing",
        "algorithmic-trading",
        "quantitative-finance",
        "robo-advisor",
        "portfolio-management",
        "financial-analysis",
    ],
    # Include package data
    include_package_data=True,
    package_data={
        "": ["*.yaml", "*.json"],
    },
    # Testing
    test_suite="tests",
    # Entry points
    entry_points={
        "console_scripts": [
            "robo-advisor=robo_advisor.cli:main",
        ],
    },
)
