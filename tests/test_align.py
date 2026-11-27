import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'niri-autotile'
loader = importlib.machinery.SourceFileLoader('niri_autotile_align', str(SCRIPT))
spec = importlib.util.spec_from_loader('niri_autotile_align', loader)
autotile = importlib.util.module_from_spec(spec)
loader.exec_module(autotile)

W = 2560   # 1440p monitor, gaps 10: thirds are 839 px wide


def tile(id, column, x, width=839, row=1, focused=False, floating=False):
    return {'id': id, 'workspace_id': 1, 'is_focused': focused, 'is_floating': floating,
            'layout': {'pos_in_scrolling_layout': None if floating else [column, row],
                       'tile_size': [width, 1376], 'tile_pos_in_workspace_view': None if x is None else [x, 54]}}


class ViewFixTest(unittest.TestCase):
    def test_aligned_thirds_need_nothing(self):
        windows = [tile(1, 1, 10), tile(2, 2, 859), tile(3, 3, 1708)]
        self.assertIsNone(autotile.view_fix(windows, W, 3))

    def test_third_terminal_left_view_scrolled(self):
        # The reported bug: the view scrolled right for the new half-width column,
        # then all three became thirds; column 1 hangs off the left edge.
        windows = [tile(1, 1, -410), tile(2, 2, 439), tile(3, 3, 1288, focused=True)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 1))

    def test_column_entirely_off_left(self):
        windows = [tile(1, 1, None), tile(2, 2, 439), tile(3, 3, 1288)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 1))

    def test_column_off_right(self):
        windows = [tile(1, 1, 430), tile(2, 2, 1279), tile(3, 3, None)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 3))

    def test_visible_but_off_centre_is_centred(self):
        windows = [tile(1, 1, 30, 1255), tile(2, 2, 1295, 1255)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('center',))

    def test_stacked_column_counts_once(self):
        windows = [tile(1, 1, -410), tile(4, 1, -410, row=2), tile(2, 2, 439), tile(3, 3, 1288)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 1))

    def test_overflow_scrolling_is_left_alone(self):
        windows = [tile(i, i, x) for i, x in ((1, -839), (2, 10), (3, 859), (4, 1708))]
        self.assertIsNone(autotile.view_fix(windows, W, 3))

    def test_fourth_terminal_scrolls_one_whole_column(self):
        # The 4th column opened at half width (view scrolled for it), then shrank to a
        # third with its left edge fixed: empty space at the right, column 2 cut off.
        windows = [tile(1, 1, -1262), tile(2, 2, -413), tile(3, 3, 436), tile(4, 4, 1285, focused=True)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 2))

    def test_overflow_blank_left_scrolls_other_way(self):
        windows = [tile(1, 1, 420, focused=True), tile(2, 2, 1269), tile(3, 3, 2118), tile(4, 4, 2967)]
        self.assertEqual(autotile.view_fix(windows, W, 3), ('focus', 3))

    def test_aligned_overflow_needs_nothing(self):
        windows = [tile(1, 1, -839), tile(2, 2, 10), tile(3, 3, 859), tile(4, 4, 1708, focused=True)]
        self.assertIsNone(autotile.view_fix(windows, W, 3))

    def test_overflow_left_alone_when_not_asked(self):
        windows = [tile(1, 1, -1262), tile(2, 2, -413), tile(3, 3, 436), tile(4, 4, 1285, focused=True)]
        self.assertIsNone(autotile.view_fix(windows, W, 3, overflow=False))

    def test_layout_not_filling_screen_is_left_alone(self):
        windows = [tile(1, 1, 300, 800), tile(2, 2, 1110, 800)]
        self.assertIsNone(autotile.view_fix(windows, W, 3))

    def test_single_column_is_left_to_niri(self):
        self.assertIsNone(autotile.view_fix([tile(1, 1, 400, 1265)], W, 3))

    def test_floating_windows_ignored(self):
        windows = [tile(1, 1, 10), tile(2, 2, 859), tile(3, 3, 1708), tile(9, None, 50, floating=True)]
        self.assertIsNone(autotile.view_fix(windows, W, 3))


class FakeNiri:
    def __init__(self, windows, focused=True):
        self.windows = windows
        self.focused = focused
        self.actions = []

    def query(self, what):
        return {'Workspaces': [{'id': 1, 'output': 'DP-2', 'is_focused': self.focused}],
                'Outputs': {'DP-2': {'logical': {'width': W}}},
                'Windows': self.windows}[what]

    def request(self, req):
        self.actions.append(req['Action'])
        return 'Handled'


class AlignViewTest(unittest.TestCase):
    config = autotile.validate_config({})

    def test_scrolls_back_and_keeps_focus(self):
        niri = FakeNiri([tile(1, 1, -410), tile(2, 2, 439), tile(3, 3, 1288, focused=True)])
        self.assertEqual(autotile.align_view(niri, 1, self.config, {}), 'moved')
        self.assertEqual(niri.actions, [{'FocusColumn': {'index': 1}}, {'FocusWindow': {'id': 3}}])

    def test_centres_without_touching_focus(self):
        niri = FakeNiri([tile(1, 1, 30, 1255, focused=True), tile(2, 2, 1295, 1255)])
        self.assertIs(autotile.align_view(niri, 1, self.config, {}), True)
        self.assertEqual(niri.actions, [{'CenterVisibleColumns': {}}])

    def test_waits_for_clients_to_take_new_width(self):
        import time
        niri = FakeNiri([tile(1, 1, -410), tile(2, 2, 439, width=1265), tile(3, 3, 1288)])
        sent = {(1, 2): (853.3, time.monotonic())}
        self.assertIs(autotile.align_view(niri, 1, self.config, sent), False)
        self.assertEqual(niri.actions, [])

    def test_unfocused_workspace_is_not_touched(self):
        niri = FakeNiri([tile(1, 1, -410), tile(2, 2, 439), tile(3, 3, 1288)], focused=False)
        self.assertIs(autotile.align_view(niri, 1, self.config, {}), True)
        self.assertEqual(niri.actions, [])

    def test_floating_focus_is_not_stolen(self):
        niri = FakeNiri([tile(1, 1, -410), tile(2, 2, 439), tile(3, 3, 1288),
                         tile(9, None, 50, focused=True, floating=True)])
        self.assertIs(autotile.align_view(niri, 1, self.config, {}), True)
        self.assertEqual(niri.actions, [])

    def test_can_be_disabled(self):
        self.assertFalse(autotile.validate_config({'align_view': False})['align_view'])
        with self.assertRaises(ValueError):
            autotile.validate_config({'align_view': 'yes'})


if __name__ == '__main__':
    unittest.main()
