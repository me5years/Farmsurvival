# -*- coding: utf-8 -*-
"""Пути к папкам игры (без зависимостей — можно импортировать где угодно)."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SAVE_DIR = os.path.join(ROOT, "saves")
SETTINGS_PATH = os.path.join(SAVE_DIR, "settings.json")


def ensure_save_dir():
    try:
        os.makedirs(SAVE_DIR, exist_ok=True)
    except OSError:
        pass
    return SAVE_DIR
