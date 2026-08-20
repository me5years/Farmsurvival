#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FARM SURVIVAL — точка входа.

    python main.py                     обычный запуск (лобби)
    python main.py --host              сразу поднять LAN-игру
    python main.py --join 192.168.1.5  сразу подключиться к другу (можно ip:порт)
    python main.py --build             пересобрать все ассеты (спрайты + музыка)
    python main.py --build --no-music   только спрайты
    python main.py --load 1            сразу загрузить мир из слота 1
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)


def need_assets():
    return not os.path.isdir(os.path.join(ROOT, "assets", "sprites"))


def build_assets(music=True):
    from tools import build_assets as ba
    print("Генерирую спрайты (это ~20 секунд, всё рисуется кодом)...")
    ba.build_sprites()
    if music:
        print("Генерирую саундтрек (~1-2 минуты, синтез из кода)...")
        ba.build_music()


def main():
    ap = argparse.ArgumentParser(description="Farm Survival")
    ap.add_argument("--build", action="store_true", help="пересобрать ассеты и выйти")
    ap.add_argument("--no-music", action="store_true", help="не собирать музыку")
    ap.add_argument("--host", action="store_true", help="сразу создать LAN-игру")
    ap.add_argument("--join", metavar="IP[:ПОРТ]", help="сразу подключиться к хосту")
    ap.add_argument("--load", type=int, metavar="СЛОТ", help="загрузить сохранение 1..6")
    ap.add_argument("--name", help="имя игрока")
    ap.add_argument("--seed", type=int, help="сид мира")
    ap.add_argument("--windowed", action="store_true", help="запустить в окне")
    a = ap.parse_args()

    if a.build:
        build_assets(music=not a.no_music)
        return
    if need_assets():
        print("Ассетов нет — собираю при первом запуске.")
        build_assets(music=True)

    autostart = None
    if a.host:
        autostart = ("host",)
    elif a.join:
        host, _, port = a.join.partition(":")
        from game import net
        autostart = ("join", host.strip(), int(port) if port else net.DEFAULT_PORT)
    elif a.load:
        autostart = ("load", a.load)

    from game.app import main as run
    run(autostart=autostart, nick=a.name, seed=a.seed, windowed=a.windowed)


if __name__ == "__main__":
    main()
