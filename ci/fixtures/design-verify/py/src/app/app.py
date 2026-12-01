from core import notifier
from core.order import Order


class App:
    def __init__(self, notifiers: "list[notifier.Notifier]"):
        self.notifiers = notifiers

    def run(self, order: Order) -> None:
        for n in self.notifiers:
            n.notify(f"total {order.total()}")


def format_total(order: Order) -> str:
    return f"total {order.total()}"
