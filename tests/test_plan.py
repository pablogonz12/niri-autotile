import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'
loader = importlib.machinery.SourceFileLoader('niri_autotile', str(SCRIPT))
spec = importlib.util.spec_from_loader('niri_autotile', loader)
autotile = importlib.util.module_from_spec(spec)
loader.exec_module(autotile)

CONFIG = dict(autotile.DEFAULTS)
WIDE, NARROW = 2560, 2057


def window(id, column, width, row=1, app_id='foot', floating=False):
    return {'id': id, 'app_id': app_id, 'is_floating': floating,
            'layout': {'pos_in_scrolling_layout': None if floating else [column, row],
                       'tile_size': [width, 1000]}}


class PlanTest(unittest.TestCase):
    def test_user_sized_column_shares_remainder(self):
        config = autotile.validate_config({'manual_resize': 'never-touch'})
        windows = [window(1, 1, 400), window(2, 1, 400, row=2), window(3, 2, 100)]
        self.assertEqual(autotile.plan(windows, 1000, config, user_sized={2}), [(3, 0.6)])

    def test_module_validation(self):
        self.assertFalse(autotile.validate_config({})['modules'].get('focus', False))
        with self.assertRaisesRegex(ValueError, 'not implemented'):
            autotile.validate_config({'modules': {'tabs': True}})
        with self.assertRaises(ValueError):
            autotile.validate_config({'workspaces': {'3': {'layout': 'master'}}})

    def test_feature_detected_fullscreen_column(self):
        a = window(1, 1, 800)
        a['is_fullscreen'] = True
        b = window(2, 2, 800)
        self.assertEqual(autotile.plan([a, b], 2000, CONFIG), [(2, 0.5)])

    def test_workspace_owner_disables_retile(self):
        class Fake:
            def query(self, kind):
                return {'Windows': [dict(window(1, 1, 500), workspace_id=1)],
                        'Workspaces': [{'id': 1, 'idx': 2, 'name': 'work', 'output': 'DP-1'}]}[kind]

        config = autotile.validate_config({'workspaces': {'work': {'layout': 'none'}}})
        self.assertTrue(autotile.retile(Fake(), 1, config, ignore_pause=True))

    def test_rules_and_output_override(self):
        config = autotile.validate_config({'rules': [
            {'app_id': '^term$', 'alone_width': 0.67, 'min_output_width': 3000},
            {'app_id': '^steam$', 'title': 'chat', 'width': 0.28},
            {'app_id': '^ignore$', 'skip': True},
        ], 'outputs': {'DP-1': {'max_columns': 4}}})
        self.assertEqual(autotile.plan([window(1, 1, 1000, app_id='term')], 3200, config), [(1, 0.67)])
        self.assertEqual(autotile.plan([window(1, 1, 1000, app_id='term')], 2500, config), [(1, 1.0)])
        side = window(2, 2, 1000, app_id='steam')
        side['title'] = 'chat'
        self.assertEqual(autotile.plan([window(1, 1, 1000), side], 2500, config), [(1, 0.72), (2, 0.28)])
        self.assertEqual(autotile.plan([window(1, 1, 1000, app_id='ignore')], 2500, config), [])
        self.assertEqual(len(autotile.plan([window(i, i, 100) for i in range(4)], 2500, config, output_name='DP-1')), 4)

    def test_invalid_configs(self):
        for value in ({'rules': [{'app_id': '[', 'skip': True}]},
                      {'rules': [{'app_id': 'x', 'width': 0}]},
                      {'rules': [{'app_id': 'x', 'skip': 1}]},
                      {'outputs': {'DP-1': {'max_columns': True}}},
                      {'debounce': 'fast'}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                autotile.validate_config(value)
    def test_single_window_fills_monitor(self):
        self.assertEqual(autotile.plan([window(1, 1, 1280)], WIDE, CONFIG, 1), [(1, 1.0)])

    def test_two_columns_split_in_halves(self):
        windows = [window(1, 1, 2560), window(2, 2, 1280)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 2), [(1, 0.5)])

    def test_three_columns_on_wide_monitor(self):
        windows = [window(i, i, 1280) for i in (1, 2, 3)]
        self.assertEqual(sorted(autotile.plan(windows, WIDE, CONFIG, 3)),
                         [(1, 1 / 3), (2, 1 / 3), (3, 1 / 3)])

    def test_narrow_monitor_overflows_after_two(self):
        windows = [window(1, 1, 1028), window(2, 2, 1028), window(3, 3, 685)]
        self.assertEqual(autotile.plan(windows, NARROW, CONFIG, 3), [(3, 0.5)])

    def test_overflow_only_sizes_new_column(self):
        windows = [window(i, i, 853) for i in (1, 2, 3)] + [window(4, 4, 1280)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 4), [(4, 1 / 3)])

    def test_overflow_close_changes_nothing(self):
        windows = [window(i, i, 853) for i in (1, 2, 3, 4)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, None), [])

    def test_stacked_windows_count_as_one_column(self):
        windows = [window(1, 1, 1280), window(2, 1, 1280, row=2), window(3, 2, 1280)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 3), [])

    def test_floating_windows_are_ignored(self):
        windows = [window(1, 1, 1280), window(2, None, 600, floating=True)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 2), [(1, 1.0)])

    def test_game_workspace_is_left_alone(self):
        windows = [window(1, 1, 1280), window(2, 2, 2560, app_id='gamescope')]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 1), [])

    def test_columns_already_sized_are_skipped(self):
        windows = [window(1, 1, 1270), window(2, 2, 1270)]
        self.assertEqual(autotile.plan(windows, WIDE, CONFIG, 2), [])

    def test_unknown_config_key_is_rejected(self):
        path = Path(self._testMethodName + '.toml')
        path.write_text('max_colums_wide = 4\n')
        try:
            with self.assertRaises(ValueError):
                autotile.load_config(path)
        finally:
            path.unlink()


if __name__ == '__main__':
    unittest.main()
