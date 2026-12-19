from dataclasses import dataclass

from .enums import Size


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    email: str


@dataclass(frozen=True)
class Package:
    package_id: str
    size: Size
    customer: Customer
