"""Mock codebase data for the ShopFast e-commerce platform.

A fictional microservices architecture with: auth, gateway, products, orders, payments.
"""

FILES: dict[str, str] = {
    "services/auth/app.py": """\
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from datetime import datetime, timedelta

app = FastAPI(title="Auth Service")
pwd_context = CryptContext(schemes=["bcrypt"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
SECRET_KEY = "shopfast-secret-key-change-in-prod"
ALGORITHM = "HS256"


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: timedelta = timedelta(hours=1)) -> str:
    to_encode = data.copy()
    to_encode["exp"] = datetime.utcnow() + expires_delta
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    return {"user_id": user_id, "email": payload.get("email")}


@app.post("/token")
async def login(username: str, password: str):
    # In production, look up user from DB
    if not verify_password(password, "$2b$12$fake_hashed_password"):
        raise HTTPException(status_code=401, detail="Incorrect credentials")
    token = create_access_token({"sub": username, "email": f"{username}@shopfast.io"})
    return {"access_token": token, "token_type": "bearer"}
""",
    "services/auth/models.py": """\
from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from shared.database import Base
import uuid
from datetime import datetime


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
""",
    "services/gateway/app.py": """\
from fastapi import FastAPI, Request, Depends
import httpx
from services.auth.app import get_current_user

app = FastAPI(title="API Gateway")

SERVICE_URLS = {
    "products": "http://products:8001",
    "orders": "http://orders:8002",
    "payments": "http://payments:8003",
}


async def proxy_request(service: str, path: str, request: Request, user=Depends(get_current_user)):
    url = f"{SERVICE_URLS[service]}{path}"
    async with httpx.AsyncClient() as client:
        response = await client.request(
            method=request.method,
            url=url,
            headers={"X-User-Id": user["user_id"]},
            content=await request.body(),
        )
    return response.json()


@app.api_route("/api/products/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def products_proxy(path: str, request: Request, user=Depends(get_current_user)):
    return await proxy_request("products", f"/{path}", request, user)


@app.api_route("/api/orders/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def orders_proxy(path: str, request: Request, user=Depends(get_current_user)):
    return await proxy_request("orders", f"/{path}", request, user)
""",
    "services/products/app.py": """\
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from services.products.models import Product
from shared.database import get_db

app = FastAPI(title="Product Service")


@app.get("/products")
def list_products(skip: int = 0, limit: int = 20, db: Session = Depends(get_db)):
    return db.query(Product).offset(skip).limit(limit).all()


@app.get("/products/{product_id}")
def get_product(product_id: str, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products")
def create_product(name: str, price: float, description: str = "", db: Session = Depends(get_db)):
    product = Product(name=name, price=price, description=description)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product
""",
    "services/products/models.py": """\
from sqlalchemy import Column, String, Float, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID
from shared.database import Base
import uuid
from datetime import datetime


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    description = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
""",
    "services/orders/app.py": """\
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from services.orders.models import Order, OrderItem
from services.payments.client import request_payment
from shared.database import get_db

app = FastAPI(title="Order Service")


@app.post("/orders")
async def create_order(user_id: str, items: list[dict], db: Session = Depends(get_db)):
    total = sum(item["price"] * item["quantity"] for item in items)

    order = Order(user_id=user_id, total_amount=total, status="pending")
    db.add(order)
    db.flush()

    for item in items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item["product_id"],
            quantity=item["quantity"],
            unit_price=item["price"],
        )
        db.add(order_item)

    # Request payment
    payment_result = await request_payment(order.id, total, user_id)
    if payment_result["status"] == "approved":
        order.status = "confirmed"
    else:
        order.status = "payment_failed"

    db.commit()
    db.refresh(order)
    return order


@app.get("/orders/{order_id}")
def get_order(order_id: str, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order
""",
    "services/orders/models.py": """\
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from shared.database import Base
import uuid
from datetime import datetime


class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    total_amount = Column(Float, nullable=False)
    status = Column(String(50), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    items = relationship("OrderItem", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    order = relationship("Order", back_populates="items")
""",
    "services/payments/app.py": '''\
from fastapi import FastAPI, HTTPException
import httpx

app = FastAPI(title="Payment Service")
STRIPE_API_URL = "https://api.stripe.com/v1"
STRIPE_SECRET_KEY = "sk_test_fake_key"


@app.post("/payments/charge")
async def charge(order_id: str, amount: float, user_id: str):
    """Process a payment via Stripe."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{STRIPE_API_URL}/charges",
                headers={"Authorization": f"Bearer {STRIPE_SECRET_KEY}"},
                data={"amount": int(amount * 100), "currency": "usd", "source": "tok_visa"},
            )
            response.raise_for_status()
            return {"status": "approved", "order_id": order_id, "charge_id": response.json()["id"]}
    except httpx.HTTPError:
        return {"status": "declined", "order_id": order_id, "reason": "Payment processor error"}
''',
    "services/payments/client.py": '''\
import httpx

PAYMENT_SERVICE_URL = "http://payments:8003"


async def request_payment(order_id: str, amount: float, user_id: str) -> dict:
    """Client for the payment service — called by the order service."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{PAYMENT_SERVICE_URL}/payments/charge",
            json={"order_id": str(order_id), "amount": amount, "user_id": str(user_id)},
        )
        response.raise_for_status()
        return response.json()
''',
    "shared/database.py": """\
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://app:password@db:5432/shopfast")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
""",
    "shared/config.py": """\
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://app:password@db:5432/shopfast"
    redis_url: str = "redis://redis:6379"
    jwt_secret: str = "shopfast-secret-key-change-in-prod"
    stripe_secret_key: str = "sk_test_fake_key"
    environment: str = "development"

    class Config:
        env_file = ".env"

settings = Settings()
""",
}

# Symbols: name -> {file, kind, line, signature, docstring}
SYMBOLS: dict[str, dict] = {
    "verify_password": {
        "file": "services/auth/app.py",
        "kind": "function",
        "line": 14,
        "signature": "def verify_password(plain: str, hashed: str) -> bool",
        "docstring": "Verify a plaintext password against a bcrypt hash.",
    },
    "create_access_token": {
        "file": "services/auth/app.py",
        "kind": "function",
        "line": 18,
        "signature": "def create_access_token(data: dict, expires_delta: timedelta = timedelta(hours=1)) -> str",
        "docstring": "Create a JWT access token with the given payload and expiration.",
    },
    "get_current_user": {
        "file": "services/auth/app.py",
        "kind": "function",
        "line": 24,
        "signature": "async def get_current_user(token: str = Depends(oauth2_scheme))",
        "docstring": "FastAPI dependency that extracts and validates the current user from a JWT token.",
    },
    "User": {
        "file": "services/auth/models.py",
        "kind": "class",
        "line": 7,
        "signature": "class User(Base)",
        "docstring": "SQLAlchemy model for user accounts.",
    },
    "proxy_request": {
        "file": "services/gateway/app.py",
        "kind": "function",
        "line": 14,
        "signature": "async def proxy_request(service: str, path: str, request: Request, user=Depends(get_current_user))",
        "docstring": "Forward an authenticated request to an internal microservice.",
    },
    "Product": {
        "file": "services/products/models.py",
        "kind": "class",
        "line": 7,
        "signature": "class Product(Base)",
        "docstring": "SQLAlchemy model for product catalog items.",
    },
    "create_order": {
        "file": "services/orders/app.py",
        "kind": "function",
        "line": 9,
        "signature": "async def create_order(user_id: str, items: list[dict], db: Session = Depends(get_db))",
        "docstring": "Create a new order, calculate total, and request payment.",
    },
    "Order": {
        "file": "services/orders/models.py",
        "kind": "class",
        "line": 8,
        "signature": "class Order(Base)",
        "docstring": "SQLAlchemy model for customer orders.",
    },
    "OrderItem": {
        "file": "services/orders/models.py",
        "kind": "class",
        "line": 19,
        "signature": "class OrderItem(Base)",
        "docstring": "SQLAlchemy model for individual items within an order.",
    },
    "charge": {
        "file": "services/payments/app.py",
        "kind": "function",
        "line": 9,
        "signature": "async def charge(order_id: str, amount: float, user_id: str)",
        "docstring": "Process a payment via Stripe.",
    },
    "request_payment": {
        "file": "services/payments/client.py",
        "kind": "function",
        "line": 6,
        "signature": "async def request_payment(order_id: str, amount: float, user_id: str) -> dict",
        "docstring": "Client for the payment service — called by the order service.",
    },
    "Base": {
        "file": "shared/database.py",
        "kind": "class",
        "line": 9,
        "signature": "class Base(DeclarativeBase)",
        "docstring": "SQLAlchemy declarative base for all models.",
    },
    "get_db": {
        "file": "shared/database.py",
        "kind": "function",
        "line": 13,
        "signature": "def get_db()",
        "docstring": "FastAPI dependency that yields a database session.",
    },
    "Settings": {
        "file": "shared/config.py",
        "kind": "class",
        "line": 4,
        "signature": "class Settings(BaseSettings)",
        "docstring": "Application configuration loaded from environment variables.",
    },
}

# References: symbol_name -> list of {file, line, context}
REFERENCES: dict[str, list[dict]] = {
    "get_current_user": [
        {
            "file": "services/gateway/app.py",
            "line": 14,
            "context": "async def proxy_request(..., user=Depends(get_current_user))",
        },
        {
            "file": "services/gateway/app.py",
            "line": 23,
            "context": "async def products_proxy(..., user=Depends(get_current_user))",
        },
        {
            "file": "services/gateway/app.py",
            "line": 28,
            "context": "async def orders_proxy(..., user=Depends(get_current_user))",
        },
    ],
    "get_db": [
        {
            "file": "services/products/app.py",
            "line": 10,
            "context": "def list_products(..., db: Session = Depends(get_db))",
        },
        {
            "file": "services/products/app.py",
            "line": 15,
            "context": "def get_product(..., db: Session = Depends(get_db))",
        },
        {
            "file": "services/products/app.py",
            "line": 22,
            "context": "def create_product(..., db: Session = Depends(get_db))",
        },
        {
            "file": "services/orders/app.py",
            "line": 9,
            "context": "async def create_order(..., db: Session = Depends(get_db))",
        },
        {
            "file": "services/orders/app.py",
            "line": 35,
            "context": "def get_order(..., db: Session = Depends(get_db))",
        },
    ],
    "request_payment": [
        {
            "file": "services/orders/app.py",
            "line": 24,
            "context": "payment_result = await request_payment(order.id, total, user_id)",
        },
    ],
    "verify_password": [
        {
            "file": "services/auth/app.py",
            "line": 35,
            "context": "if not verify_password(password, ...)",
        },
    ],
    "create_access_token": [
        {
            "file": "services/auth/app.py",
            "line": 37,
            "context": 'token = create_access_token({"sub": username, ...})',
        },
    ],
    "Base": [
        {"file": "services/auth/models.py", "line": 7, "context": "class User(Base):"},
        {
            "file": "services/products/models.py",
            "line": 7,
            "context": "class Product(Base):",
        },
        {
            "file": "services/orders/models.py",
            "line": 8,
            "context": "class Order(Base):",
        },
        {
            "file": "services/orders/models.py",
            "line": 19,
            "context": "class OrderItem(Base):",
        },
    ],
    "Order": [
        {
            "file": "services/orders/app.py",
            "line": 13,
            "context": 'order = Order(user_id=user_id, total_amount=total, status="pending")',
        },
        {
            "file": "services/orders/app.py",
            "line": 36,
            "context": "order = db.query(Order).filter(Order.id == order_id).first()",
        },
    ],
    "Product": [
        {
            "file": "services/products/app.py",
            "line": 11,
            "context": "return db.query(Product).offset(skip).limit(limit).all()",
        },
        {
            "file": "services/products/app.py",
            "line": 16,
            "context": "product = db.query(Product).filter(Product.id == product_id).first()",
        },
        {
            "file": "services/products/app.py",
            "line": 23,
            "context": "product = Product(name=name, price=price, description=description)",
        },
    ],
}
