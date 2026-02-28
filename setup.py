from setuptools import setup, find_packages
import os


base_dir = os.path.abspath(os.path.dirname(__file__))

# Path to requirements.txt
req_path = os.path.join(base_dir, "requirements.txt")

# Read requirements
with open(req_path, encoding="utf-8") as f:
    requirements = f.read().splitlines()

setup(
    name="ERP Bot System",
    description="ERP Bot System",
    version="0.0.1",
    author="CQAI Engineering",
    packages=find_packages(),
    install_requires=requirements,
    python_requires="==3.12.2"
)