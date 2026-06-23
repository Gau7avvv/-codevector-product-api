import random
from datetime import datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import DATABASE_URL
from app.models import Product, Base

engine = create_engine(DATABASE_URL)
Base.metadata.create_all(bind=engine)

categories = ["electronics", "fashion", "books", "home", "sports"]

BATCH_SIZE = 5000


def generate_batch(start, size):
    base = datetime.utcnow()
    batch = []

    for i in range(start, start + size):
        t = base - timedelta(seconds=i)
        batch.append(
            Product(
                name=f"Product {i}",
                category=random.choice(categories),
                price=random.randint(100, 5000),
                description="sample",
                created_at=t,
                updated_at=t
            )
        )

    return batch


def main():
    print("creating 200,000 products...")

    with Session(engine) as db:
        for i in range(0, 200000, BATCH_SIZE):
            batch = generate_batch(i, BATCH_SIZE)
            db.bulk_save_objects(batch)
            db.commit()
            print(f"inserted {i + BATCH_SIZE}")

    print("done")


if __name__ == "__main__":
    main()