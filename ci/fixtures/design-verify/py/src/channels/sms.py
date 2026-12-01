from ..core.notifier import Notifier


class SmsNotifier(Notifier):
    def notify(self, message: str) -> None:
        print("sms: " + message)
