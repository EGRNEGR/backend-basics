from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from db import SessionLocal
from models import Product


def main():
    stock = select(Product.stock).where(Product.id == 1)
    with SessionLocal() as session:
        before = session.execute(stock).scalar_one()
        try:
            session.execute(update(Product).where(Product.id == 1).values(stock=-1))
        except IntegrityError as error:
            session.rollback()
            if error.orig.diag.constraint_name != "ck_products_stock_nonnegative":
                raise
            print(error.orig.pgcode, error.orig.diag.constraint_name)
        else:
            session.rollback()
            raise RuntimeError("База приняла stock=-1. Проверьте миграцию.")

        after = session.execute(stock).scalar_one()
        print(f"Остаток до UPDATE: {before}, после отката: {after}")
        if before != after:
            raise RuntimeError("Остаток изменился")


if __name__ == "__main__":
    main()
