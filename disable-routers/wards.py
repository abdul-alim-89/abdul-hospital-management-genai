from fastapi import APIRouter

router = APIRouter(tags=["Wards"])

@router.get("/available")
def available_wards():
    pass