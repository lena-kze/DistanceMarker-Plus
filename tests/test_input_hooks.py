import imp
import os
import unittest

from _support import SRC_DIR

# load only aih_hooks.py: importing the whole "hooks" package would also pull in
# vehicle_plugins_hooks / flash, which need many more game modules than the stubs provide
#
# loaded exactly once, because loading patches AvatarInputHandler (the stub class)
aih_hooks = imp.load_source('distancemarker_aih_hooks_under_test',
                            os.path.join(SRC_DIR, 'distancemarker', 'hooks', 'aih_hooks.py'))


class _MouseEvent(object):

    def __init__(self, dx, dy, dz=0):
        self.dx = dx
        self.dy = dy
        self.dz = dz


class TestMouseHook(unittest.TestCase):

    def setUp(self):
        self.aih_hooks = aih_hooks
        aih_hooks._wasErrorLogged = False
        del aih_hooks.onMouseEvent[:]

    def tearDown(self):
        del self.aih_hooks.onMouseEvent[:]

    def test_game_handler_receives_event_and_result_is_returned(self):
        from AvatarInputHandler import AvatarInputHandler
        handler = AvatarInputHandler()
        event = _MouseEvent(3, -2)

        self.assertTrue(handler.handleMouseEvent(event))
        self.assertEqual(handler.receivedEvents, [event])

    def test_mouse_delta_is_forwarded_to_subscribers(self):
        from AvatarInputHandler import AvatarInputHandler
        received = []
        self.aih_hooks.onMouseEvent += lambda dx, dy: received.append((dx, dy))

        AvatarInputHandler().handleMouseEvent(_MouseEvent(5, 7))

        self.assertEqual(received, [(5, 7)])

    def test_failing_subscriber_does_not_break_mouse_input(self):
        # the game's Event re-raises - this used to propagate into game input handling
        from AvatarInputHandler import AvatarInputHandler

        def broken(dx, dy):
            raise RuntimeError("broken subscriber")

        self.aih_hooks.onMouseEvent += broken
        handler = AvatarInputHandler()

        self.assertTrue(handler.handleMouseEvent(_MouseEvent(1, 1)))
        self.assertTrue(handler.handleMouseEvent(_MouseEvent(1, 1)))
        self.assertEqual(len(handler.receivedEvents), 2)

    def test_event_without_delta_does_not_break_mouse_input(self):
        from AvatarInputHandler import AvatarInputHandler
        handler = AvatarInputHandler()

        self.assertTrue(handler.handleMouseEvent(object()))

    def test_old_signature_delta_is_extracted(self):
        self.assertEqual(self.aih_hooks._extractMouseDelta((4, 6, 0), {}), (4, 6))

    def test_new_signature_delta_is_extracted(self):
        self.assertEqual(self.aih_hooks._extractMouseDelta((_MouseEvent(8, 9),), {}), (8, 9))
