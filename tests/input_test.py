#!/usr/bin/env python3
"""Headless regression tests for modal UI input routing."""
import os
import sys
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
from game.app import Game, W, H
from game.assets import Assets
from game.ui import Settings


class ModalInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((W, H))
        cls.assets = Assets()
        cls.assets.load()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        with patch("game.app.net.Discovery"):
            self.g = Game(self.screen, self.assets, Mock(), Settings())
        self.g.world = Mock()
        self.g.world.game_over = False
        self.g.world.player.sel = 0
        self.g.act_attack = Mock()
        self.g.act_use = Mock()
        self.g.act_sel = Mock()
        self.g.act_interact = Mock()

    def key(self, key):
        self.g.on_key(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))

    def click(self, button=1, pos=(20, 20)):
        self.g.on_click(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos))

    def assert_no_actions(self):
        for action in (self.g.act_attack, self.g.act_use, self.g.act_sel,
                       self.g.act_interact):
            action.assert_not_called()

    def test_help_blocks_covered_menu(self):
        self.g.show_help = True
        self.g.menu_action = Mock()
        self.key(pygame.K_RETURN)
        self.click(pos=self.g.menu_buttons()[0].rect.center)
        self.g.menu_action.assert_not_called()
        self.assertTrue(self.g.show_help)

    def test_help_dismissal_preserves_game_state(self):
        for state in ("lobby", "play", "pause"):
            for key in (pygame.K_ESCAPE, pygame.K_h):
                with self.subTest(state=state, key=key):
                    self.g.state, self.g.show_help = state, True
                    self.key(key)
                    self.assertFalse(self.g.show_help)
                    self.assertEqual(self.g.state, state)

    def test_help_blocks_held_movement_and_attack(self):
        self.g.state, self.g.show_help = "play", True
        with patch("pygame.key.get_pressed", return_value={
            pygame.K_d: True, pygame.K_RIGHT: False, pygame.K_a: False,
            pygame.K_LEFT: False, pygame.K_s: False, pygame.K_DOWN: False,
            pygame.K_w: False, pygame.K_UP: False, pygame.K_LSHIFT: False,
            pygame.K_RSHIFT: False,
        }), patch("pygame.mouse.get_pressed", return_value=(True, False, False)):
            self.g.update(.01)
        self.assertEqual(self.g.world.update.call_args.args[1], (0, 0))
        self.g.world.player_attack.assert_not_called()

    def test_mouse_does_not_leak_through_overlays(self):
        self.g.state = "play"
        for overlay in ("help", "chat", "sign", "inv", "craft:hand", "shop:trader"):
            with self.subTest(overlay=overlay):
                for action in (self.g.act_attack, self.g.act_use, self.g.act_sel,
                               self.g.act_interact):
                    action.reset_mock()
                self.g.show_help = overlay == "help"
                self.g.chat_open = overlay == "chat"
                self.g.editing = "sign" if overlay == "sign" else None
                self.g.ui = overlay if overlay in ("inv", "craft:hand", "shop:trader") else None
                self.g.cur_recipes = Mock(return_value=[])
                self.g.world.shop_lines.return_value = ([], [])
                for button in (1, 3, 4, 5):
                    self.click(button)
                self.assert_no_actions()

    def test_panels_block_world_action_keys(self):
        self.g.state, self.g.ui = "play", "inv"
        for key in (pygame.K_e, pygame.K_f, pygame.K_1, pygame.K_0):
            self.key(key)
        self.assert_no_actions()

    def test_inventory_and_crafting_keep_their_click_actions(self):
        self.g.state, self.g.ui = "play", "inv"
        self.g.slot_at = Mock(return_value=2)
        self.click()
        self.g.act_sel.assert_called_once_with(2)
        self.g.ui = "craft:hand"
        self.g.cur_recipes = Mock(return_value=[("wood", 1, {}, "hand")])
        self.g.act_craft = Mock()
        self.click(pos=(900, 160))
        self.g.act_craft.assert_called_once_with(0)
        self.g.act_attack.assert_not_called()

    def test_unobstructed_gameplay_keeps_mouse_controls(self):
        self.g.state = "play"
        self.click(1)
        self.click(3)
        self.click(4)
        self.g.act_attack.assert_called_once()
        self.g.act_use.assert_called_once()
        self.g.act_sel.assert_called_once_with(9)


if __name__ == "__main__":
    unittest.main()
