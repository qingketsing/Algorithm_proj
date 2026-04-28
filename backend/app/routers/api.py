from fastapi import APIRouter
from app.services.route_service import generate_and_solve
from app.models.schemas import GenerateResponse

router = APIRouter(prefix="/api")


@router.post("/generate", response_model=GenerateResponse)
async def generate():
    return generate_and_solve()


@router.get("/health")
async def health():
    return {"status": "ok"}
