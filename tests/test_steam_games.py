import importlib.machinery
import importlib.util
import os
import subprocess
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'
loader = importlib.machinery.SourceFileLoader('niri_autotile_steam', str(SCRIPT))
spec = importlib.util.spec_from_loader('niri_autotile_steam', loader)
autotile = importlib.util.module_from_spec(spec)
loader.exec_module(autotile)


def started(proc):
    # /proc/<pid>/environ shows the parent's environment until exec() finishes.
    for _ in range(200):
        try:
            if Path(f'/proc/{proc.pid}/cmdline').read_bytes().startswith(b'sleep'):
                return proc.pid
        except OSError:
            pass
        time.sleep(0.005)
    return proc.pid


def win(id, app_id, pid, column=1):
    return {'id': id, 'app_id': app_id, 'pid': pid, 'is_floating': False,
            'layout': {'pos_in_scrolling_layout': [column, 1], 'tile_size': [1000, 1000]}}


class SteamGamePidTest(unittest.TestCase):
    def spawn(self, **env):
        proc = subprocess.Popen(['sleep', '30'], env=dict(os.environ, **env))
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        return started(proc)

    def test_process_started_by_steam_is_a_game(self):
        self.assertTrue(autotile.steam_game_pid(self.spawn(SteamGameId='1091500')))

    def test_steam_app_id_counts_too(self):
        self.assertTrue(autotile.steam_game_pid(self.spawn(SteamAppId='620')))

    def test_zero_id_is_not_a_game(self):
        self.assertFalse(autotile.steam_game_pid(self.spawn(SteamAppId='0')))

    def test_ordinary_process_is_not_a_game(self):
        env = {k: v for k, v in os.environ.items() if k not in ('SteamGameId', 'SteamAppId')}
        proc = subprocess.Popen(['sleep', '30'], env=env)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        self.assertFalse(autotile.steam_game_pid(started(proc)))

    def test_missing_process_is_not_a_game(self):
        self.assertFalse(autotile.steam_game_pid(2 ** 22 + 12345))


class MarkSteamGamesTest(unittest.TestCase):
    def test_wayland_window_uses_its_own_pid(self):
        with mock.patch.object(autotile, 'steam_game_pid', side_effect=lambda pid: pid == 50), \
                mock.patch.object(autotile, 'xwayland_display', return_value=None):
            windows = [win(1, 'game', 50), win(2, 'foot', 60, 2)]
            autotile.mark_steam_games(windows, {})
        self.assertEqual([w['steam_game'] for w in windows], [True, False])

    def test_x11_window_is_resolved_through_the_x_server(self):
        satellite = 900
        with mock.patch.object(autotile, 'steam_game_pid', side_effect=lambda pid: pid == 77), \
                mock.patch.object(autotile, 'xwayland_display', side_effect=lambda pid: 1 if pid == satellite else None), \
                mock.patch.object(autotile, 'x11_window_pids', return_value={'victory.exe': {77}, 'steam': {12}}) as x11:
            windows = [win(1, 'victory.exe', satellite), win(2, 'steam', satellite, 2)]
            autotile.mark_steam_games(windows, {})
        self.assertEqual([w['steam_game'] for w in windows], [True, False])
        self.assertEqual(x11.call_count, 1)        # one X query per call, not per window

    def test_results_are_cached_until_app_id_changes(self):
        cache = {}
        with mock.patch.object(autotile, 'steam_game_pid', return_value=False) as check, \
                mock.patch.object(autotile, 'xwayland_display', return_value=None):
            autotile.mark_steam_games([win(1, 'a', 5)], cache)
            autotile.mark_steam_games([win(1, 'a', 5)], cache)
            self.assertEqual(check.call_count, 1)
            autotile.mark_steam_games([win(1, 'b', 5)], cache)
            self.assertEqual(check.call_count, 2)

    def test_x_server_errors_mean_not_a_game(self):
        with mock.patch.object(autotile, 'steam_game_pid', return_value=False), \
                mock.patch.object(autotile, 'xwayland_display', return_value=1), \
                mock.patch.object(autotile, 'x11_window_pids', side_effect=OSError('no X')):
            windows = [win(1, 'x', 900)]
            autotile.mark_steam_games(windows, {})
        self.assertFalse(windows[0]['steam_game'])


class PlanSkipsGamesTest(unittest.TestCase):
    def test_workspace_with_a_steam_game_is_left_alone(self):
        config = autotile.validate_config({})
        windows = [win(1, 'foot', 1), win(2, 'victory.exe', 2, 2)]
        windows[1]['steam_game'] = True
        self.assertEqual(autotile.plan(windows, 2560, config, 1), [])

    def test_option_validated(self):
        self.assertFalse(autotile.validate_config({'skip_steam_games': False})['skip_steam_games'])
        with self.assertRaises(ValueError):
            autotile.validate_config({'skip_steam_games': 1})


if __name__ == '__main__':
    unittest.main()
