from core.notifier import Notifier


class EmailNotifier(Notifier):
    def notify(self, message: str) -> None:
        print(f"email: {message}")
