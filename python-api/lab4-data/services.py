import os

from sqlalchemy import select, update

from models import Order, Product, User


class OutOfStockError(Exception):
    pass


class InsufficientFundsError(Exception):
    pass


def _reserve_with_locks(session, user_id, product_id):
    user = session.get(User, user_id, with_for_update=True, populate_existing=True)
    if user is None:
        raise LookupError("Пользователь не найден")
    product = session.get(
        Product, product_id, with_for_update=True, populate_existing=True
    )
    if product is None:
        raise LookupError("Товар не найден")
    if product.stock <= 0:
        raise OutOfStockError("Товара нет в наличии")
    if user.balance < product.price:
        raise InsufficientFundsError("Недостаточно средств")

    user.balance -= product.price
    product.stock -= 1
    return product.price


def _reserve_with_updates(session, user_id, product_id):
    price = session.scalar(select(Product.price).where(Product.id == product_id))
    if price is None:
        raise LookupError("Товар не найден")

    debit = (
        update(User)
        .where(User.id == user_id, User.balance >= price)
        .values(balance=User.balance - price)
        .returning(User.id)
    )
    if session.scalar(debit) is None:
        if session.scalar(select(User.id).where(User.id == user_id)) is None:
            raise LookupError("Пользователь не найден")
        raise InsufficientFundsError("Недостаточно средств")

    reserve = (
        update(Product)
        .where(Product.id == product_id, Product.stock > 0)
        .values(stock=Product.stock - 1)
        .returning(Product.id)
    )
    if session.scalar(reserve) is None:
        # Исключение выйдет из session.begin() и отменит списание.
        raise OutOfStockError("Товара нет в наличии")
    return price


def create_order(session, user_id, product_id):
    method = os.getenv("ORDER_METHOD", "update")
    with session.begin():
        if method == "update":
            price = _reserve_with_updates(session, user_id, product_id)
        elif method == "lock":
            price = _reserve_with_locks(session, user_id, product_id)
        else:
            raise ValueError("ORDER_METHOD должен быть lock или update")
        session.add(Order(user_id=user_id, product_id=product_id, amount=price))
