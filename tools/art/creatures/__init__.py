"""Creature modules. Importing them fills base.REG."""
import importlib
import os

MODULES = ["heroes", "heroes_small", "act1", "act2", "act3", "act4", "saltmarsh", "trench", "boneyard", "hollow"]


def load():
    here = os.path.dirname(os.path.abspath(__file__))
    for m in MODULES:
        if os.path.exists(os.path.join(here, m + ".py")):
            importlib.import_module("creatures." + m)
