from fastapi import APIRouter

router = APIRouter()

@router.post("/apply")
async def apply_to_job():
    return {"message": "Apply endpoint placeholder"}
