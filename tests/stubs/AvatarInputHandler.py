# Minimal stand-in for the game's AvatarInputHandler (signature as in WoT 2.4.0.0 - 2.4.2.2).
class AvatarInputHandler(object):

    def __init__(self):
        self.receivedEvents = []

    def handleMouseEvent(self, event):
        self.receivedEvents.append(event)
        return True
