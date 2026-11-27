import json
import os
import socket
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'


class ScratchpadTest(unittest.TestCase):
    def invoke(self, windows, workspaces, command, extra_config=''):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / 'niri.sock')
            server = socket.socket(socket.AF_UNIX)
            server.bind(path)
            server.listen()
            config = Path(tmp) / 'niri-autotile'
            config.mkdir()
            (config / 'config.toml').write_text(
                '[modules]\nscratchpad = true\n[scratchpads.term]\n'
                'app_id = "^test$"\ncommand = ["/bin/true"]\n' + extra_config)
            actions = []

            def serve():
                conn, _ = server.accept()
                with conn, conn.makefile('rwb') as stream:
                    for line in stream:
                        req = json.loads(line)
                        if req == 'Windows':
                            reply = {'Windows': windows}
                        elif req == 'Workspaces':
                            reply = {'Workspaces': workspaces}
                        else:
                            actions.append(req['Action'])
                            reply = 'Handled'
                        stream.write((json.dumps({'Ok': reply}) + '\n').encode())
                        stream.flush()

            thread = threading.Thread(target=serve)
            thread.start()
            env = dict(os.environ, NIRI_SOCKET=path, XDG_RUNTIME_DIR=tmp, XDG_CONFIG_HOME=tmp)
            proc = subprocess.run([str(SCRIPT), 'scratchpad', *command], env=env,
                                  capture_output=True, text=True, timeout=8, check=False)
            thread.join(5)
            server.close()
            self.assertFalse(thread.is_alive())
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return proc.stdout, actions

    def test_spawn_absent(self):
        output, actions = self.invoke([], [{'id': 1, 'is_focused': True}], ['toggle', 'term'])
        self.assertIn('started', output)
        self.assertEqual(actions, [])

    def test_hide_and_recover(self):
        workspaces = [{'id': 1, 'is_focused': True}, {'id': 2, 'name': 'scratchpad'}]
        window = {'id': 7, 'app_id': 'test', 'workspace_id': 1}
        _, actions = self.invoke([window], workspaces, ['toggle', 'term'])
        self.assertEqual(actions[0]['MoveWindowToWorkspace']['reference'], {'Id': 2})
        window['workspace_id'] = 2
        output, _ = self.invoke([window], workspaces, ['list'])
        self.assertIn('hidden', output)
        _, actions = self.invoke([window], workspaces, ['toggle', 'term'])
        self.assertEqual(actions[0]['MoveWindowToWorkspace']['reference'], {'Id': 1})
        self.assertEqual(actions[-1], {'FocusWindow': {'id': 7}})
        _, actions = self.invoke([window], workspaces, ['show-all'])
        self.assertEqual(actions[0]['MoveWindowToWorkspace']['reference'], {'Id': 1})

    def test_missing_workspace_fallback(self):
        window = {'id': 7, 'app_id': 'test', 'workspace_id': 1}
        output, actions = self.invoke([window], [{'id': 1, 'is_focused': True}], ['toggle', 'term'])
        self.assertIn('missing', output)
        self.assertFalse(any('MoveWindowToWorkspace' in a for a in actions))
        self.assertTrue(any('CenterWindow' in a for a in actions))


if __name__ == '__main__':
    unittest.main()
