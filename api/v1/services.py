from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)
from sqlalchemy.orm import Session

from core.deps import require_role
from db.database import get_db
from schemas.roles import RoleName

from schemas.services import (
    ServiceCreate,
    ServiceUpdate,
    ServiceStatusUpdate,
    ServiceChargeUpdate,
    ServiceOut
)

from schemas.pagination import PaginatedResponse
from schemas.response import SuccessResponse

from services.service_service import (
    get_all_services_from_db,
    get_service_by_id,
    create_service_in_db,
    change_service_status_in_db,
    update_service_charge_in_db,
    update_service_in_db
)


router = APIRouter(
    prefix="/services",
    tags=["Services"]
)

DBSession = Annotated[
    Session,
    Depends(get_db)
]


@router.get(
    "/",
    response_model=SuccessResponse[PaginatedResponse[ServiceOut]],
    dependencies=[
        Depends(
            require_role(
                RoleName.Admin,
                RoleName.Receptionist
            )
        )
    ]
)
def all_services(
    db: DBSession,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    q: str | None = None,
    category_id: int | None = None,
    is_active: bool | None = None
):
    services = get_all_services_from_db(
        db=db,
        page=page,
        limit=limit,
        q=q,
        category_id=category_id,
        is_active=is_active
    )

    return SuccessResponse(
        message="Services fetched successfully",
        data=services
    )


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=SuccessResponse[ServiceOut],
    dependencies=[
        Depends(require_role(RoleName.Admin))
    ]
)
def create_service(
    payload: ServiceCreate,
    db: DBSession
):
    service = create_service_in_db(
        db,
        payload
    )

    return SuccessResponse(
        message="Service created successfully",
        data=service
    )


@router.get(
    "/{service_id}",
    response_model=SuccessResponse[ServiceOut],
    dependencies=[
        Depends(require_role(RoleName.Admin))
    ]
)
def single_service(
    service_id: int,
    db: DBSession
):
    service = get_service_by_id(
        db,
        service_id
    )

    return SuccessResponse(
        message="Service fetched successfully",
        data=service
    )


@router.patch(
    "/{service_id}/status",
    response_model=SuccessResponse[ServiceOut],
    dependencies=[
        Depends(
            require_role(
                RoleName.Admin,
                RoleName.Receptionist
            )
        )
    ]
)
def change_service_status(
    service_id: int,
    payload: ServiceStatusUpdate,
    db: DBSession
):
    service = change_service_status_in_db(
        db,
        service_id,
        payload.is_active
    )

    return SuccessResponse(
        message="Service status updated successfully",
        data=service
    )


@router.patch(
    "/{service_id}/charge",
    response_model=SuccessResponse[ServiceOut],
    dependencies=[
        Depends(require_role(RoleName.Admin))
    ]
)
def update_service_charge(
    service_id: int,
    payload: ServiceChargeUpdate,
    db: DBSession
):
    service = update_service_charge_in_db(
        db,
        service_id,
        payload.price
    )

    return SuccessResponse(
        message="Service charge updated successfully",
        data=service
    )


@router.put(
    "/{service_id}",
    response_model=SuccessResponse[ServiceOut],
    dependencies=[
        Depends(require_role(RoleName.Admin))
    ]
)
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    db: DBSession
):
    service = update_service_in_db(
        db,
        service_id,
        payload
    )

    return SuccessResponse(
        message="Service updated successfully",
        data=service
    )