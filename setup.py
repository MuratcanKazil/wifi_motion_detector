"""
setup.py — pip ile kurulum desteği
Kurulum: pip install -e .
"""

from setuptools import setup, find_packages

setup(
    name="wifi-motion-detector",
    version="1.0.0",
    description="Wi-Fi RSSI tabanlı gerçek zamanlı hareket algılama ve konum tahmini",
    author="RSSI Analytics",
    python_requires=">=3.9",
    packages=find_packages(),
    install_requires=[
        "PyQt6>=6.4.0",
        "matplotlib>=3.6.0",
        "numpy>=1.23.0",
    ],
    extras_require={
        "build": ["pyinstaller>=5.0"],
    },
    entry_points={
        "console_scripts": [
            "wifi-motion-detector=main:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: Information Analysis",
    ],
)
