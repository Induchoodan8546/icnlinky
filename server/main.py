from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from .database import SessionLocal, engine
from . import models
import string
import random

# Create DB tables
models.Base.metadata.create_all(bind=engine)

BASE_URL = "https://dy.ceal.in/"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development, allow all. Change to specific origins in production.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Generate random code
def generate_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


# Create short URL
@app.post("/shorten")
def shorten_url(url: str, alias: str = None):
    db: Session = SessionLocal()

    # If alias provided
    if alias:
        existing = db.query(models.URL).filter(models.URL.short_code == alias).first()
        if existing:
            raise HTTPException(status_code=400, detail="Alias already taken")
        code = alias
    else:
        code = generate_code()

    new_url = models.URL(
        original_url=url,
        short_code=code
    )

    db.add(new_url)
    db.commit()
    db.refresh(new_url)

    return {
        "short_url": f"{BASE_URL}{code}"
    }


# Redirect endpoint
@app.get("/{code}")
def redirect_url(code: str):
    db: Session = SessionLocal()

    url_entry = db.query(models.URL).filter(models.URL.short_code == code).first()

    if not url_entry:
        raise HTTPException(status_code=404, detail="URL not found")

    return RedirectResponse(url_entry.original_url)