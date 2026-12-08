from app.app import App
from channels.email import EmailNotifier
from channels.sms import SmsNotifier
from core.order import Order


def main() -> None:
    App([EmailNotifier(), SmsNotifier()]).run(Order([1, 2]))
