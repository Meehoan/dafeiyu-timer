from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from app import DorodoroApp

class PointerTests(TestCase):
    def test_left_click_only_feedback(self):
        app=SimpleNamespace(_pointer_origin=(0,0), _dragged=False,
                            _click_feedback=Mock(), _toggle_card=Mock())
        DorodoroApp._release_pet(app,None)
        app._click_feedback.assert_called_once_with()
        app._toggle_card.assert_not_called()
        self.assertFalse(hasattr(app,'_pointer_origin'))

    def test_right_click_only_panel(self):
        app=SimpleNamespace(_click_feedback=Mock(), _toggle_card=Mock())
        self.assertEqual(DorodoroApp._right_click_pet(app,None),'break')
        app._toggle_card.assert_called_once_with()
        app._click_feedback.assert_not_called()

    def test_left_drag_only_saves_position(self):
        root=Mock()
        root.winfo_x.return_value=15; root.winfo_y.return_value=20
        app=SimpleNamespace(root=root, settings={}, _pointer_origin=(0,0),
                            _dragged=True, _click_feedback=Mock(),
                            _toggle_card=Mock(),_save_settings=Mock())
        DorodoroApp._release_pet(app,None)
        self.assertEqual(app.home_position,(15,20))
        self.assertEqual(app.settings,{'x':15,'y':20})
        app._save_settings.assert_called_once_with()
        app._click_feedback.assert_not_called()
        app._toggle_card.assert_not_called()
