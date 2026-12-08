from enum import Enum


class Priority(Enum):
    LOW = 1
    HIGH = 2


class Order:
    def __init__(self, amounts, priority=Priority.LOW):
        self.amounts = amounts
        self.priority = priority

    def total(self) -> int:
        return sum(self.amounts)
