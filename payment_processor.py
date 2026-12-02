"""Configurable Payment Processing System using the Strategy Pattern."""

from abc import ABC, abstractmethod
from datetime import datetime
import functools
import uuid


class Receipt:
    """Represents the outcome of a payment transaction."""

    def __init__(self, txn_id, amount, method, status, timestamp=None):
        self.txn_id = txn_id
        self.amount = amount
        self.method = method
        self.status = status
        self.timestamp = timestamp or datetime.now()

    def __str__(self):
        return (
            f"Receipt[{self.txn_id}] | Method: {self.method} | "
            f"Amount: {self.amount:.2f} | Status: {self.status} | "
            f"Time: {self.timestamp:%Y-%m-%d %H:%M:%S}"
        )

    def __repr__(self):
        return (
            f"Receipt(txn_id={self.txn_id!r}, amount={self.amount!r}, "
            f"method={self.method!r}, status={self.status!r}, "
            f"timestamp={self.timestamp!r})"
        )


def log_transaction(func):
    """Decorator to log before and after each payment attempt."""

    @functools.wraps(func)
    def wrapper(self, amount, *args, **kwargs):
        method_name = self.strategy.name if self.strategy else "None"
        print(f"[LOG] Initiating payment of {amount:.2f} via {method_name}...")
        receipt = func(self, amount, *args, **kwargs)
        print(f"[LOG] Completed {receipt.txn_id} with status: {receipt.status}")
        return receipt

    return wrapper


class PaymentStrategy(ABC):
    """Abstract base strategy defining the payment interface."""

    name = "Generic Payment"

    @abstractmethod
    def validate(self) -> bool:
        """Validate payment credentials/details."""

    @abstractmethod
    def pay(self, amount: float) -> Receipt:
        """Process the payment and return a Receipt."""

    def _make_receipt(self, amount: float, status: str) -> Receipt:
        txn_id = f"TXN-{uuid.uuid4().hex[:8].upper()}"
        return Receipt(
            txn_id=txn_id,
            amount=amount,
            method=self.name,
            status=status,
            timestamp=datetime.now(),
        )

    def _execute(self, amount: float) -> Receipt:
        status = "SUCCESS" if amount > 0 and self.validate() else "FAILED"
        return self._make_receipt(amount, status)


class CreditCardPayment(PaymentStrategy):
    name = "Credit Card"

    def __init__(self, card_number: str, cvv: str, expiry: str):
        self.card_number = card_number
        self.cvv = cvv
        self.expiry = expiry

    def validate(self) -> bool:
        digits = self.card_number.replace(" ", "").replace("-", "")
        return (
            digits.isdigit()
            and len(digits) == 16
            and self.cvv.isdigit()
            and len(self.cvv) in (3, 4)
            and bool(self.expiry.strip())
        )

    def pay(self, amount: float) -> Receipt:
        return self._execute(amount)


class PayPalPayment(PaymentStrategy):
    name = "PayPal"

    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password

    def validate(self) -> bool:
        return "@" in self.email and "." in self.email and len(self.password) >= 6

    def pay(self, amount: float) -> Receipt:
        return self._execute(amount)


class UPIPayment(PaymentStrategy):
    name = "UPI"

    def __init__(self, upi_id: str):
        self.upi_id = upi_id

    def validate(self) -> bool:
        parts = self.upi_id.strip().split("@")
        return len(parts) == 2 and all(parts)

    def pay(self, amount: float) -> Receipt:
        return self._execute(amount)


class NetBankingPayment(PaymentStrategy):
    name = "Net Banking"

    def __init__(self, bank_name: str, account_number: str):
        self.bank_name = bank_name
        self.account_number = account_number

    def validate(self) -> bool:
        return (
            bool(self.bank_name.strip())
            and self.account_number.isdigit()
            and len(self.account_number) >= 6
        )

    def pay(self, amount: float) -> Receipt:
        return self._execute(amount)


class PaymentProcessor:
    """Context class delegating payment processing to the active strategy."""

    _registry = {}

    def __init__(self, strategy: PaymentStrategy = None):
        self.strategy = strategy

    def set_strategy(self, strategy: PaymentStrategy) -> None:
        self.strategy = strategy
        print(f"[CONFIG] Active strategy switched to: {strategy.name}")

    @log_transaction
    def process_payment(self, amount: float) -> Receipt:
        if self.strategy is None:
            raise ValueError("No payment strategy is configured.")
        return self.strategy.pay(amount)

    @classmethod
    def register_strategy(cls, key: str, s_cls: type) -> None:
        if not issubclass(s_cls, PaymentStrategy):
            raise TypeError(f"{s_cls.__name__} must inherit from PaymentStrategy.")
        cls._registry[key] = s_cls
        print(f"[REGISTRY] Registered '{key}' -> {s_cls.__name__}")

    @classmethod
    def available_methods(cls) -> list:
        return list(cls._registry.keys())

    @classmethod
    def create(cls, key: str, **kwargs) -> "PaymentProcessor":
        if key not in cls._registry:
            raise KeyError(
                f"Unknown payment method '{key}'. Available: {cls.available_methods()}"
            )
        s_cls = cls._registry[key]
        print(f"[CONFIG] Creating PaymentProcessor with '{key}'")
        return cls(s_cls(**kwargs))


if __name__ == "__main__":
    # Register all four payment strategies
    PaymentProcessor.register_strategy("credit_card", CreditCardPayment)
    PaymentProcessor.register_strategy("paypal", PayPalPayment)
    PaymentProcessor.register_strategy("upi", UPIPayment)
    PaymentProcessor.register_strategy("net_banking", NetBankingPayment)

    print(f"[REGISTRY] Available methods: {PaymentProcessor.available_methods()}\n")

    # Build a processor dynamically via registered key
    processor = PaymentProcessor.create("upi", upi_id="user@bank")
    receipt = processor.process_payment(1500)
    print(receipt, "\n")

    # Switch at runtime to Credit Card
    processor.set_strategy(CreditCardPayment("4111222233334444", "123", "12/28"))
    receipt = processor.process_payment(2499.50)
    print(receipt, "\n")

    # Switch at runtime to Net Banking
    processor.set_strategy(NetBankingPayment("HDFC Bank", "1234567890"))
    receipt = processor.process_payment(5000)
    print(receipt, "\n")

    # Demonstrate intentionally invalid strategy details -> FAILED receipt
    processor.set_strategy(UPIPayment("invalid-upi-id"))
    receipt = processor.process_payment(750)
    print(receipt)
