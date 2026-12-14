from fastapi import HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.exc import (
    IntegrityError,
    SQLAlchemyError
)
from sqlalchemy.orm import Session

from models.services import Services, Categories as ServiceCategory

from schemas.services import (
    ServiceCreate,
    ServiceUpdate
)


def get_service_by_id(
    db: Session,
    service_id: int
):
    service = db.get(Services, service_id)

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found"
        )

    return service


def validate_category(
    db: Session,
    category_id: int
):
    category = db.get(
        ServiceCategory,
        category_id
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service category not found"
        )

    return category

def get_all_services_from_db(
    db: Session,
    page: int = 1,
    limit: int = 10,
    q: str | None = None,
    category_id: int | None = None,
    is_active: bool | None = None
):
    stmt = select(Services)

    if q:
        stmt = stmt.where(
            Services.service_name.ilike(
                f"%{q}%"
            )
        )

    if category_id is not None:
        stmt = stmt.where(
            Services.category_id == category_id
        )

    if is_active is not None:
        stmt = stmt.where(
            Services.is_active == is_active
        )

    total = db.scalar(
        select(func.count()).select_from(
            stmt.order_by(None).subquery()
        )
    )

    skip = (page - 1) * limit

    stmt = (
        stmt
        .order_by(Services.id)
        .offset(skip)
        .limit(limit)
    )

    services = db.scalars(stmt).all()

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "items": services
    }

def create_service_in_db(
    db: Session,
    payload: ServiceCreate
):
    validate_category(
        db,
        payload.category_id
    )

    service_name = payload.service_name.strip()

    if not service_name:
        raise HTTPException(
            status_code=422,
            detail="Service name cannot be empty"
        )

    existing = db.scalar(
        select(Services).where(
            func.lower(Services.service_name)
            == service_name.lower(),
            Services.category_id
            == payload.category_id
        )
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service already exists in this category"
        )

    service = Services(
        service_name=service_name,
        category_id=payload.category_id,
        price=payload.price,
        is_active=True
    )

    try:
        db.add(service)
        db.commit()
        db.refresh(service)

        return service

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service violates a database constraint"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error while creating service"
        )

def change_service_status_in_db(
    db: Session,
    service_id: int,
    is_active: bool
):
    service = get_service_by_id(
        db,
        service_id
    )

    service.is_active = is_active

    try:
        db.commit()
        db.refresh(service)

        return service

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error while updating status"
        )

from decimal import Decimal


def update_service_charge_in_db(
    db: Session,
    service_id: int,
    price: Decimal
):
    service = get_service_by_id(
        db,
        service_id
    )

    service.price = price

    try:
        db.commit()
        db.refresh(service)

        return service

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error while updating charge"
        )

def update_service_in_db(
    db: Session,
    service_id: int,
    payload: ServiceUpdate
):
    service = get_service_by_id(
        db,
        service_id
    )

    update_data = payload.model_dump(
        exclude_unset=True
    )

    for field in ("service_name", "category_id", "price"):
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null"
            )

    if "category_id" in update_data:
        validate_category(
            db,
            update_data["category_id"]
        )

    if "service_name" in update_data:
        name = update_data["service_name"].strip()

        if not name:
            raise HTTPException(
                status_code=422,
                detail="Service name cannot be empty"
            )

        update_data["service_name"] = name

    new_name = update_data.get(
        "service_name",
        service.service_name
    )

    new_category = update_data.get(
        "category_id",
        service.category_id
    )

    existing = db.scalar(
        select(Services).where(
            func.lower(Services.service_name)
            == new_name.lower(),
            Services.category_id == new_category,
            Services.id != service_id
        )
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Service already exists in this category"
        )

    for key, value in update_data.items():
        setattr(service, key, value)

    try:
        db.commit()
        db.refresh(service)

        return service

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Service update violates a database constraint"
        )

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database error while updating service"
        )