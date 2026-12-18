import logging

from AvatarInputHandler import AvatarInputHandler
from Event import Event

from distancemarker.utils import overrideIn


logger = logging.getLogger(__name__)

onMouseEvent = Event()

_wasErrorLogged = False


@overrideIn(AvatarInputHandler)
def handleMouseEvent(func, self, *args, **kwargs):
    # pass all arguments through unchanged, so the game's own mouse handling keeps working
    # even when WG changes this method signature again
    # (it already happened in WoT 2.4.0.0: (dx, dy, dz) -> (event), which broke the mouse)
    result = func(self, *args, **kwargs)

    # our own code must never break mouse input:
    # game's Event re-raises exceptions of its delegates, so anything raised here
    # would end up in AvatarInputHandler.handleMouseEvent and disable the mouse in battle
    try:
        dx, dy = _extractMouseDelta(args, kwargs)
        onMouseEvent(dx, dy)
    except Exception:
        _logErrorOnce()

    return result


def _extractMouseDelta(args, kwargs):
    # since WoT 2.4.0.0: handleMouseEvent(self, event)
    if len(args) == 1:
        event = args[0]
        return event.dx, event.dy

    # before WoT 2.4.0.0: handleMouseEvent(self, dx, dy, dz)
    if len(args) >= 2:
        return args[0], args[1]

    event = kwargs["event"]
    return event.dx, event.dy


def _logErrorOnce():
    # mouse events come every frame - log only once per game session to avoid log spam
    global _wasErrorLogged
    if _wasErrorLogged:
        return

    _wasErrorLogged = True
    logger.error("Error occurred in DistanceMarker mouse hook, ignoring it to keep mouse input working "
                 "(further errors of this kind are not logged)", exc_info=True)
