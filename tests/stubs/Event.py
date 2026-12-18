# Minimal stand-in for the game's Event class.
# Like the real one (WoT 2.4.2.2), it logs a delegate exception and then RE-RAISES it.
class Event(list):

    def __iadd__(self, delegate):
        if delegate not in self:
            self.append(delegate)
        return self

    def __isub__(self, delegate):
        if delegate in self:
            self.remove(delegate)
        return self

    def __call__(self, *args, **kwargs):
        for delegate in self[:]:
            try:
                delegate(*args, **kwargs)
            except:
                raise
