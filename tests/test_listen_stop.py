import queue
import threading

from ui.desktop import JarvisUI


class DummyButton:
    def __init__(self):
        self.text = "🎤 Listen"
        self.state = "normal"
        self.calls = []

    def configure(self, **kwargs):
        self.calls.append(kwargs)
        if "text" in kwargs:
            self.text = kwargs["text"]
        if "state" in kwargs:
            self.state = kwargs["state"]


class DummyLabel:
    def configure(self, **kwargs):
        self.kwargs = kwargs


class DummyRoot:
    def after(self, *_args, **_kwargs):
        pass


def test_listen_button_sets_stop_event_while_listening():
    ui = JarvisUI.__new__(JarvisUI)
    ui.is_listening = True
    ui.stop_event = threading.Event()
    ui.listen_button = DummyButton()
    ui.status_label = DummyLabel()
    ui.root = DummyRoot()
    ui.message_queue = queue.Queue()
    ui.current_mode = "t"

    ui._on_listen_button()

    assert ui.stop_event.is_set() is True
