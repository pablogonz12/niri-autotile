import json
import os
import socket
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'


class IPCtest(unittest.TestCase):
    def test_focus_last_uses_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'niri.sock')
            server = socket.socket(socket.AF_UNIX)
            server.bind(path)
            server.listen()
            server.settimeout(5)
            config = Path(tmp) / 'niri-autotile'
            config.mkdir()
            (config / 'config.toml').write_text('[modules]\nfocus = true\n')
            actions = []

            def serve():
                conn, _ = server.accept()
                with conn, conn.makefile('rwb') as stream:
                    stream.readline()
                    windows = [{'id': 1, 'is_focused': True},
                               {'id': 2, 'focus_timestamp': {'secs': 5, 'nanos': 0}},
                               {'id': 3, 'focus_timestamp': {'secs': 4, 'nanos': 0}}]
                    stream.write((json.dumps({'Ok': {'Windows': windows}}) + '\n').encode())
                    stream.flush()
                    actions.append(json.loads(stream.readline()))
                    stream.write(b'{"Ok":"Handled"}\n')
                    stream.flush()

            thread = threading.Thread(target=serve)
            thread.start()
            env = dict(os.environ, NIRI_SOCKET=path, XDG_RUNTIME_DIR=tmp, XDG_CONFIG_HOME=tmp)
            proc = subprocess.run([str(SCRIPT), 'focus-last'], env=env, capture_output=True,
                                  text=True, timeout=8, check=False)
            thread.join(5)
            server.close()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(actions, [{'Action': {'FocusWindow': {'id': 2}}}])

    def test_event_produces_resize(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'niri.sock')
            server = socket.socket(socket.AF_UNIX)
            server.bind(path)
            server.listen()
            server.settimeout(5)
            actions = []
            errors = []
            windows = [{'id': 1, 'workspace_id': 1, 'is_floating': False,
                        'app_id': 'terminal', 'layout': {'pos_in_scrolling_layout': [1, 1],
                                                        'tile_size': [500, 800]}}]

            def serve():
                try:
                    request, _ = server.accept()
                    events, _ = server.accept()
                    with request, events, request.makefile('rwb') as r, events.makefile('rwb') as e:
                        e.readline()
                        e.write(b'{"Ok":"Handled"}\n')
                        e.flush()
                        snapshot = True
                        while True:
                            line = r.readline()
                            if not line:
                                break
                            req = json.loads(line)
                            if isinstance(req, dict):
                                actions.append(req)
                                reply = 'Handled'
                            else:
                                values = {'Windows': [] if snapshot else windows, 'Workspaces': [{'id': 1, 'output': 'DP-1'}],
                                          'Outputs': {'DP-1': {'logical': {'width': 1000}}}}
                                reply = {req: values[req]}
                            r.write((json.dumps({'Ok': reply}) + '\n').encode())
                            r.flush()
                            if snapshot and req == 'Workspaces':
                                snapshot = False
                                e.write((json.dumps({'WindowOpenedOrChanged': {'window': windows[0]}}) + '\n').encode())
                                e.flush()
                            if actions:
                                break
                except (OSError, ValueError, KeyError) as exc:
                    errors.append(exc)

            thread = threading.Thread(target=serve)
            thread.start()
            env = dict(os.environ, NIRI_SOCKET=path, XDG_RUNTIME_DIR=tmp, XDG_CONFIG_HOME=tmp)
            proc = subprocess.run([str(SCRIPT)], env=env, capture_output=True, text=True, timeout=8, check=False)
            thread.join(5)
            server.close()
            self.assertFalse(thread.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(actions[0]['Action']['SetWindowWidth']['change'], {'SetProportion': 100.0})


if __name__ == '__main__':
    unittest.main()
