from base64 import b64decode, b64encode
from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Product
from app.schemas import ProductCreate, ProductResponse, ProductListResponse

# create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="CodeVector Product API")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/products", response_model=ProductResponse, status_code=201)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    new_product = Product(**product.model_dump())
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    return new_product


# ---------------- CURSOR HELPERS ----------------

def encode_cursor(created_at: datetime, product_id: int) -> str:
    raw = f"{created_at.isoformat()}|{product_id}"
    return b64encode(raw.encode()).decode()


def decode_cursor(cursor: str):
    raw = b64decode(cursor.encode()).decode()
    created_at_str, product_id = raw.split("|")
    return datetime.fromisoformat(created_at_str), int(product_id)


# ---------------- PRODUCTS LIST (CURSOR PAGINATION) ----------------

@app.get("/products", response_model=ProductListResponse)
def list_products(
    category: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(Product)

    if category:
        query = query.where(Product.category == category)

    query = query.order_by(Product.created_at.desc(), Product.id.desc())

    if cursor:
        created_at, product_id = decode_cursor(cursor)
        query = query.where(
            (Product.created_at < created_at)
            | ((Product.created_at == created_at) & (Product.id < product_id))
        )

    query = query.limit(limit + 1)

    results = db.execute(query).scalars().all()

    next_cursor = None

    if len(results) > limit:
        last = results[limit - 1]
        next_cursor = encode_cursor(last.created_at, last.id)
        results = results[:limit]

    return {
        "items": results,
        "next_cursor": next_cursor
    }


@app.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product