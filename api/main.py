import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import JSON, create_engine, select, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

if os.getenv("DB_HOST"):
    url = URL.create("postgresql+psycopg", "atlas", os.environ["DB_PASSWORD"], os.environ["DB_HOST"], 5432, "atlas")
else:
    url = "sqlite:///./local.db"
engine = create_engine(url, pool_pre_ping=True)

class Base(DeclarativeBase):
    pass

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    category: Mapped[str]
    info: Mapped[str]
    price: Mapped[int]
    image: Mapped[str]

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    items: Mapped[list] = mapped_column(JSON)
    total: Mapped[int]

SEED = [
    ("Casque sans fil", "Audio", "Autonomie de 30 heures", 399, "casque"),
    ("Clavier mécanique", "Accessoires", "Disposition AZERTY", 549, "clavier"),
    ("Souris ergonomique", "Accessoires", "Sans fil et silencieuse", 199, "souris"),
    ("Sac pour ordinateur", "Transport", "Pour écran de 15,6 pouces", 299, "sac"),
    ("Écran 24 pouces", "Écrans", "Full HD avec port HDMI", 1290, "ecran"),
    ("Clé USB 128 Go", "Stockage", "USB 3.2", 129, "cle"),
]

def init_db():
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as s:
            if not s.scalar(select(Product).limit(1)):
                for i, (n, c, d, p, img) in enumerate(SEED, 1):
                    s.add(Product(id=i, name=n, category=c, info=d, price=p, image=img))
                s.commit()
    except IntegrityError:
        pass  # another replica seeded first

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title="Atlas Tech API", lifespan=lifespan)

class Item(BaseModel):
    id: int
    quantity: int = Field(gt=0, le=20)

class NewOrder(BaseModel):
    items: list[Item] = Field(min_length=1)

@app.get("/api/health")
def health():
    with engine.connect() as c:
        c.execute(text("SELECT 1"))
    return {"status": "ok"}

@app.get("/api/products")
def products():
    with Session(engine) as s:
        rows = s.scalars(select(Product).order_by(Product.id))
        return [{k: getattr(p, k) for k in ("id", "name", "category", "info", "price", "image")} for p in rows]

@app.post("/api/orders", status_code=201)
def create_order(order: NewOrder):
    with Session(engine) as s:
        total = 0
        for item in order.items:
            product = s.get(Product, item.id)
            if not product:
                raise HTTPException(404, "Produit inconnu")
            total += product.price * item.quantity
        row = Order(items=[i.model_dump() for i in order.items], total=total)
        s.add(row)
        s.commit()
        return {"id": row.id, "total": total}
