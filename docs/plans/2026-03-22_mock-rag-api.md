# Mock RAG API + Expanded Tools — Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a mock RAG API service with realistic codebase data so the agent can be tested end-to-end, and expand the tool surface beyond semantic_search/get_file.

**Architecture:** A new `apps/mock-rag/` FastAPI service with in-memory mock data representing a fictional e-commerce microservices codebase ("ShopFast"). Supports semantic search (keyword matching), file retrieval, symbol lookup, and symbol references. Added as a 4th Docker Compose service. The backend tools are expanded to include `get_symbol` and `get_symbol_references`. The mock data is structured as Python dicts — no database needed.

**Tech Stack:** FastAPI (mock service), httpx (tool client), Docker Compose

---

## File Structure

### Create
- `apps/mock-rag/main.py` — FastAPI app with mock endpoints
- `apps/mock-rag/data.py` — Mock codebase data (files, symbols, references)
- `apps/mock-rag/Dockerfile` — Simple Python container
- `apps/mock-rag/requirements.txt` — fastapi + uvicorn
- `apps/mock-rag/.dockerignore`

### Modify
- `apps/backend/app/tools/mcp_rag_client.py` — Add get_symbol + get_symbol_references tools
- `compose.yml` — Add mock-rag service, update RAG_API_BASE_URL
- `.env.example` — Update RAG_API_BASE_URL default

---

## Chunk 1: Mock RAG Service

### Task 1: Mock codebase data

**Files:**
- Create: `apps/mock-rag/data.py`

- [ ] **Step 1: Create `apps/mock-rag/data.py`**

This file contains the entire mock codebase. The fictional project is "ShopFast" — an e-commerce platform with 5 microservices.

```python
"""Mock codebase data for the ShopFast e-commerce platform.

A fictional microservices architecture with: auth, gateway, products, orders, payments.
"""

FILES: dict[str, str] = {
    "services/auth/app.py": '''\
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
''',
    "services/auth/models.py": '''\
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
''',
    "services/gateway/app.py": '''\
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
''',
    "services/products/app.py": '''\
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
''',
    "services/products/models.py": '''\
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
''',
    "services/orders/app.py": '''\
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
''',
    "services/orders/models.py": '''\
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
''',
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
    "shared/database.py": '''\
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
''',
    "shared/config.py": '''\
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
''',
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
        {"file": "services/gateway/app.py", "line": 14, "context": "async def proxy_request(..., user=Depends(get_current_user))"},
        {"file": "services/gateway/app.py", "line": 23, "context": "async def products_proxy(..., user=Depends(get_current_user))"},
        {"file": "services/gateway/app.py", "line": 28, "context": "async def orders_proxy(..., user=Depends(get_current_user))"},
    ],
    "get_db": [
        {"file": "services/products/app.py", "line": 10, "context": "def list_products(..., db: Session = Depends(get_db))"},
        {"file": "services/products/app.py", "line": 15, "context": "def get_product(..., db: Session = Depends(get_db))"},
        {"file": "services/products/app.py", "line": 22, "context": "def create_product(..., db: Session = Depends(get_db))"},
        {"file": "services/orders/app.py", "line": 9, "context": "async def create_order(..., db: Session = Depends(get_db))"},
        {"file": "services/orders/app.py", "line": 35, "context": "def get_order(..., db: Session = Depends(get_db))"},
    ],
    "request_payment": [
        {"file": "services/orders/app.py", "line": 24, "context": "payment_result = await request_payment(order.id, total, user_id)"},
    ],
    "verify_password": [
        {"file": "services/auth/app.py", "line": 35, "context": "if not verify_password(password, ...)"},
    ],
    "create_access_token": [
        {"file": "services/auth/app.py", "line": 37, "context": "token = create_access_token({\"sub\": username, ...})"},
    ],
    "Base": [
        {"file": "services/auth/models.py", "line": 7, "context": "class User(Base):"},
        {"file": "services/products/models.py", "line": 7, "context": "class Product(Base):"},
        {"file": "services/orders/models.py", "line": 8, "context": "class Order(Base):"},
        {"file": "services/orders/models.py", "line": 19, "context": "class OrderItem(Base):"},
    ],
    "Order": [
        {"file": "services/orders/app.py", "line": 13, "context": "order = Order(user_id=user_id, total_amount=total, status=\"pending\")"},
        {"file": "services/orders/app.py", "line": 36, "context": "order = db.query(Order).filter(Order.id == order_id).first()"},
    ],
    "Product": [
        {"file": "services/products/app.py", "line": 11, "context": "return db.query(Product).offset(skip).limit(limit).all()"},
        {"file": "services/products/app.py", "line": 16, "context": "product = db.query(Product).filter(Product.id == product_id).first()"},
        {"file": "services/products/app.py", "line": 23, "context": "product = Product(name=name, price=price, description=description)"},
    ],
}
```

- [ ] **Step 2: Commit**

```bash
git add apps/mock-rag/data.py
git commit -m "feat: add mock codebase data for ShopFast e-commerce platform"
```

---

### Task 2: Mock RAG API endpoints

**Files:**
- Create: `apps/mock-rag/main.py`
- Create: `apps/mock-rag/requirements.txt`
- Create: `apps/mock-rag/Dockerfile`
- Create: `apps/mock-rag/.dockerignore`

- [ ] **Step 1: Create `apps/mock-rag/main.py`**

```python
"""Mock RAG API that serves codebase search and retrieval over mock data."""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from data import FILES, REFERENCES, SYMBOLS

app = FastAPI(title="Mock RAG API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SearchRequest(BaseModel):
    query: str
    limit: int = 5


class SearchResult(BaseModel):
    file: str
    snippet: str
    score: float


class SymbolRequest(BaseModel):
    name: str


class ReferencesRequest(BaseModel):
    symbol_name: str


def _search_files(query: str, limit: int) -> list[dict]:
    """Simple keyword search across file contents and paths."""
    query_lower = query.lower()
    keywords = query_lower.split()
    results = []

    for path, content in FILES.items():
        text = f"{path} {content}".lower()
        # Score = number of keyword matches
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            # Extract a relevant snippet (first matching line)
            lines = content.split("\n")
            snippet_lines = [
                line.strip()
                for line in lines
                if any(kw in line.lower() for kw in keywords)
            ]
            snippet = "\n".join(snippet_lines[:5]) if snippet_lines else lines[0]
            results.append({"file": path, "snippet": snippet, "score": score / len(keywords)})

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/search")
def semantic_search(body: SearchRequest):
    results = _search_files(body.query, body.limit)
    return {"query": body.query, "results": results, "total": len(results)}


@app.get("/api/files")
def get_file(path: str = Query(...)):
    content = FILES.get(path)
    if content is None:
        raise HTTPException(status_code=404, detail=f"File not found: {path}")
    return {"path": path, "content": content, "language": "python"}


@app.post("/api/symbols")
def get_symbol(body: SymbolRequest):
    sym = SYMBOLS.get(body.name)
    if sym is None:
        raise HTTPException(status_code=404, detail=f"Symbol not found: {body.name}")
    return {
        "name": body.name,
        **sym,
        "source": _get_symbol_source(sym),
    }


@app.post("/api/symbol-references")
def get_symbol_references(body: ReferencesRequest):
    refs = REFERENCES.get(body.symbol_name, [])
    return {
        "symbol": body.symbol_name,
        "references": refs,
        "total": len(refs),
    }


def _get_symbol_source(sym: dict) -> str:
    """Extract the source code for a symbol from its file."""
    content = FILES.get(sym["file"], "")
    lines = content.split("\n")
    start = max(0, sym["line"] - 1)
    # Grab lines until next top-level definition or end of file
    end = start + 1
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if line and not line[0].isspace() and (line.startswith("def ") or line.startswith("class ") or line.startswith("@")):
            break
        end = i + 1
    return "\n".join(lines[start:end])
```

- [ ] **Step 2: Create `apps/mock-rag/requirements.txt`**

```txt
fastapi~=0.115
uvicorn[standard]~=0.34
pydantic~=2.10
```

- [ ] **Step 3: Create `apps/mock-rag/Dockerfile`**

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

EXPOSE 9000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9000"]
```

- [ ] **Step 4: Create `apps/mock-rag/.dockerignore`**

```dockerignore
__pycache__
*.pyc
.venv
Dockerfile
.dockerignore
```

- [ ] **Step 5: Commit**

```bash
git add apps/mock-rag/
git commit -m "feat: add mock RAG API service with search, file, and symbol endpoints"
```

---

## Chunk 2: Expand Backend Tools + Docker Integration

### Task 3: Expand backend tools

**Files:**
- Modify: `apps/backend/app/tools/mcp_rag_client.py`

- [ ] **Step 1: Replace `mcp_rag_client.py` with expanded tool surface**

```python
import json

import httpx
from langchain_core.tools import tool

from app.config import settings

_TIMEOUT = 30.0


@tool
def semantic_search(query: str) -> str:
    """Search the codebase semantically for relevant code, files, and documentation.

    Args:
        query: Natural language search query describing what you're looking for.
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/search",
                json={"query": query, "limit": 5},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"Search unavailable: {exc}"


@tool
def get_file(file_path: str) -> str:
    """Retrieve the content of a specific file from the codebase.

    Args:
        file_path: The path to the file to retrieve (e.g. 'services/auth/app.py').
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.get(
                f"{settings.rag_api_base_url}/api/files",
                params={"path": file_path},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"File retrieval unavailable: {exc}"


@tool
def get_symbol(name: str) -> str:
    """Look up a symbol (function, class, variable) by name and get its definition.

    Args:
        name: The symbol name to look up (e.g. 'create_order', 'User', 'get_db').
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/symbols",
                json={"name": name},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"Symbol lookup unavailable: {exc}"


@tool
def get_symbol_references(symbol_name: str) -> str:
    """Find all references to a symbol across the codebase.

    Args:
        symbol_name: The name of the symbol to find references for.
    """
    try:
        with httpx.Client(timeout=_TIMEOUT) as client:
            resp = client.post(
                f"{settings.rag_api_base_url}/api/symbol-references",
                json={"symbol_name": symbol_name},
            )
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except httpx.HTTPError as exc:
        return f"References unavailable: {exc}"


def get_default_tools() -> list:
    """Return the default set of RAG tools."""
    return [semantic_search, get_file, get_symbol, get_symbol_references]
```

- [ ] **Step 2: Run ruff + backend tests**

```bash
cd apps/backend && ruff format . && ruff check --fix . && python -m pytest tests/ -v
```

Expected: 17 PASSED (tools are only used via mock in tests, not live).

- [ ] **Step 3: Commit**

```bash
git add apps/backend/app/tools/mcp_rag_client.py
git commit -m "feat: expand RAG tools — add get_symbol and get_symbol_references"
```

---

### Task 4: Docker Compose integration

**Files:**
- Modify: `compose.yml`
- Modify: `.env.example`

- [ ] **Step 1: Update `compose.yml` — add mock-rag service, update RAG_API_BASE_URL**

Add the mock-rag service and change the backend's `RAG_API_BASE_URL` to point to it:

```yaml
name: codebase-agent-poc

services:
  frontend:
    build:
      context: ./apps/frontend
      dockerfile: Dockerfile
      args:
        NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
    environment:
      NODE_ENV: production
      NEXT_PUBLIC_BACKEND_URL: ${NEXT_PUBLIC_BACKEND_URL:-http://localhost:8000}
      BACKEND_INTERNAL_URL: http://backend:8000
    ports:
      - "3000:3000"
    depends_on:
      backend:
        condition: service_healthy
    restart: unless-stopped

  backend:
    build:
      context: ./apps/backend
      dockerfile: Dockerfile
    environment:
      APP_ENV: production
      HOST: 0.0.0.0
      PORT: 8000

      DATABASE_URL: ${DATABASE_URL:-postgresql+psycopg://app:change-me@postgres:5432/codebase_agent}

      CORS_ALLOW_ORIGINS: ${CORS_ALLOW_ORIGINS:-http://localhost:3000}
      RAG_API_BASE_URL: ${RAG_API_BASE_URL:-http://mock-rag:9000}

      OPENAI_API_KEY: ${OPENAI_API_KEY:-}
      OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4.1}

      LANGSMITH_TRACING: ${LANGSMITH_TRACING:-true}
      LANGSMITH_API_KEY: ${LANGSMITH_API_KEY:-}
      LANGSMITH_PROJECT: ${LANGSMITH_PROJECT:-codebase-agent-poc}
    extra_hosts:
      - "host.docker.internal:host-gateway"
    depends_on:
      postgres:
        condition: service_healthy
      mock-rag:
        condition: service_healthy
    ports:
      - "8000:8000"
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 10s
    restart: unless-stopped

  mock-rag:
    build:
      context: ./apps/mock-rag
      dockerfile: Dockerfile
    ports:
      - "9000:9000"
    healthcheck:
      test: ["CMD-SHELL", "curl -f http://localhost:9000/health || exit 1"]
      interval: 5s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  postgres:
    image: postgres:17
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-codebase_agent}
      POSTGRES_USER: ${POSTGRES_USER:-app}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-change-me}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-app} -d ${POSTGRES_DB:-codebase_agent}"]
      interval: 5s
      timeout: 5s
      retries: 10
    restart: unless-stopped

volumes:
  postgres_data:
```

Key changes:
- Added `mock-rag` service on port 9000
- Changed `RAG_API_BASE_URL` default from `http://host.docker.internal:9000` to `http://mock-rag:9000`
- Backend `depends_on` now includes `mock-rag: condition: service_healthy`

- [ ] **Step 2: Update `.env.example`**

Change the RAG_API_BASE_URL line:

```bash
# Mock RAG API (runs inside Compose by default)
RAG_API_BASE_URL=http://mock-rag:9000
```

- [ ] **Step 3: Commit**

```bash
git add compose.yml .env.example
git commit -m "feat: add mock-rag service to Docker Compose and update RAG URL"
```

---

### Task 5: E2E verification

- [ ] **Step 1: Build and start**

```bash
cp .env.example .env
# Add OPENAI_API_KEY to .env
docker compose up --build -d
```

- [ ] **Step 2: Wait for services**

```bash
for i in $(seq 1 30); do curl -sf http://localhost:8000/health && break; sleep 2; done
```

- [ ] **Step 3: Run migration**

```bash
docker compose exec backend alembic upgrade head
```

- [ ] **Step 4: Test mock RAG API directly**

```bash
# Search
curl -s -X POST http://localhost:9000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "authentication"}' | python3 -m json.tool | head -30

# Get file
curl -s "http://localhost:9000/api/files?path=services/auth/app.py" | python3 -m json.tool | head -20

# Get symbol
curl -s -X POST http://localhost:9000/api/symbols \
  -H "Content-Type: application/json" \
  -d '{"name": "create_order"}' | python3 -m json.tool

# Get references
curl -s -X POST http://localhost:9000/api/symbol-references \
  -H "Content-Type: application/json" \
  -d '{"symbol_name": "get_current_user"}' | python3 -m json.tool
```

Each should return structured JSON with realistic data.

- [ ] **Step 5: Test the full agent flow (if OPENAI_API_KEY is set)**

Open `http://localhost:3000/chat` and ask:
- "Where is authentication handled in this codebase?"
- "How does the order creation flow work?"
- "What calls the request_payment function?"

The agent should use the tools, get real results from the mock RAG, and provide grounded answers.

- [ ] **Step 6: Tear down**

```bash
docker compose down
```

---

## Verification Summary

| Check | Command | Expected |
|-------|---------|----------|
| Backend tests | `python -m pytest tests/ -v` | 17 PASSED |
| Mock RAG health | `curl http://localhost:9000/health` | `{"ok":true}` |
| Mock search | `POST /api/search {"query":"auth"}` | Results with auth files |
| Mock file | `GET /api/files?path=services/auth/app.py` | File content |
| Mock symbol | `POST /api/symbols {"name":"create_order"}` | Symbol definition |
| Mock refs | `POST /api/symbol-references {"symbol_name":"get_db"}` | 5 references |
| Agent chat | Ask about auth in browser | Grounded answer with evidence |

---

## Pitfalls

1. **Mock RAG port:** The service runs on port 9000 inside Docker. The backend reaches it via `http://mock-rag:9000`. For local dev outside Docker, use `http://localhost:9000`.
2. **Search is keyword-based:** The mock search uses simple keyword matching, not real semantic search. It's good enough for demo purposes — queries like "authentication" or "payment" return relevant results.
3. **Symbol source extraction:** The `_get_symbol_source` function grabs lines from the symbol's start until the next top-level definition. This is approximate but works for the mock data.
4. **Tool response format:** Tools now return `json.dumps(resp.json(), indent=2)` instead of `resp.text` for cleaner output in the agent's evidence.
