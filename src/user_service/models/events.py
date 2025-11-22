# From https://medium.com/@idelossantosruiz/events-in-python-e2b3cb76ac2d
class EventDispatcher:
    def __init__(self):
        self._listeners = {}

    def add_listener(self, event_name, listener_function):
        """Registers a listener for a specific event."""
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        self._listeners[event_name].append(listener_function)

    def remove_listener(self, event_name, listener_function):
        """Unregisters a listener."""
        if (
            event_name in self._listeners
            and listener_function in self._listeners[event_name]
        ):
            self._listeners[event_name].remove(listener_function)

    def dispatch(self, event_name, *args, **kwargs):
        """Triggers an event and notifies all registered listeners."""
        if event_name in self._listeners:
            for listener in self._listeners[event_name]:
                listener(*args, **kwargs)

    def trigger_event(self, event_data=None):
        """Fire the event, passing event_data to every listener."""
        for listener in self._listeners:
            listener(event_data)


def my_listener(data):
    print("Received event with data:", data)


dispatcher = EventDispatcher()
