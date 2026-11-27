import importlib.machinery
import importlib.util
import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'
loader = importlib.machinery.SourceFileLoader('niri_autotile_rr', str(SCRIPT))
spec = importlib.util.spec_from_loader('niri_autotile_rr', loader)
autotile = importlib.util.module_from_spec(spec)
loader.exec_module(autotile)


class UserResizeTest(unittest.TestCase):
    def test_our_resize_is_not_user(self):
        self.assertFalse(autotile.is_user_resize(1280, 853, (853.3, 10.0), 10.2))

    def test_terminal_cell_rounding_is_still_ours(self):
        self.assertFalse(autotile.is_user_resize(1280, 840, (853.3, 10.0), 10.2))

    def test_slow_client_within_window_is_ours(self):
        self.assertFalse(autotile.is_user_resize(1280, 853, (853.3, 10.0), 10.9))

    def test_change_without_our_request_is_user(self):
        self.assertTrue(autotile.is_user_resize(853, 1280, None, 50.0))

    def test_change_long_after_our_request_is_user(self):
        self.assertTrue(autotile.is_user_resize(853, 1280, (853.3, 10.0), 20.0))

    def test_different_width_right_after_ours_is_user(self):
        self.assertTrue(autotile.is_user_resize(853, 1700, (853.3, 10.0), 10.1))

    def test_first_layout_and_jitter_are_ignored(self):
        self.assertFalse(autotile.is_user_resize(None, 853, None, 1.0))
        self.assertFalse(autotile.is_user_resize(853, 854, None, 1.0))

    def test_user_sized_column_is_left_alone_on_next_open(self):
        config = autotile.validate_config({'manual_resize': 'never-touch'})

        def win(id, column, width):
            return {'id': id, 'app_id': 'foot', 'is_floating': False,
                    'layout': {'pos_in_scrolling_layout': [column, 1], 'tile_size': [width, 1000]}}
        windows = [win(1, 1, 2100), win(2, 2, 900), win(3, 3, 900)]
        resizes = dict(autotile.plan(windows, 3000, config, 3, user_sized={1}))
        self.assertNotIn(1, resizes)
        self.assertAlmostEqual(resizes[2], 0.15)
        self.assertAlmostEqual(resizes[3], 0.15)


class ReconnectTest(unittest.TestCase):
    def test_request_survives_dropped_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'niri.sock')
            server = socket.socket(socket.AF_UNIX)
            server.bind(path)
            server.listen()
            server.settimeout(5)
            seen = []

            def serve():
                first, _ = server.accept()          # Niri() connects
                with first, first.makefile('rwb') as f:
                    seen.append(json.loads(f.readline()))
                # dropped without a reply: client must reconnect and resend
                second, _ = server.accept()
                with second, second.makefile('rwb') as f:
                    for line in f:
                        req = json.loads(line)
                        seen.append(req)
                        f.write((json.dumps({'Ok': {req: []}}) + '\n').encode())
                        f.flush()

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            with mock.patch.dict(os.environ, {'NIRI_SOCKET': path}):
                niri = autotile.Niri()
                calls = []
                niri.on_reconnect = lambda: calls.append(niri.query('Workspaces'))
                self.assertEqual(niri.query('Windows'), [])
                niri.file.close()
                niri.sock.close()
            thread.join(5)
            server.close()
            self.assertEqual(calls, [[]])
            self.assertEqual(seen, ['Windows', 'Workspaces', 'Windows'])


if __name__ == '__main__':
    unittest.main()
