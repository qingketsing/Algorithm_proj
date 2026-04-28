import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers.api import router

app = FastAPI(title="Delivery Route Optimizer")

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
