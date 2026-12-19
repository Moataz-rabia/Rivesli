from fastapi import APIRouter

from ...schemas.home import HomeOut
from ..deps import HomeServiceDep

router = APIRouter(prefix="/api/home", tags=["home"])


@router.get("", response_model=HomeOut)
async def get_home(service: HomeServiceDep):
    return await service.get_home()
