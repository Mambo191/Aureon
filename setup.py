# setup.py
from setuptools import setup

setup(
    name="aureon",
    version="0.1",
    packages=['database', 'processor', 'ui', 'collectors'],  # Explicitly list packages
    install_requires=[
        'pynput>=1.7.6',           # For keyboard/mouse monitoring (cadence tracking)
        'numpy>=1.24.0',           # For calculations in summarize.py
        'python-dateutil>=2.8.2',  # For datetime handling
    ],
    python_requires='>=3.8',
)