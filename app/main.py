from fastapi import FastAPI

from app.routes import listings

app = FastAPI(title="listings-demo")

app.include_router(listings.router)
