from fastapi import HTTPException, status
from models.bill_items import BillItem
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def exit_data(db: Session, model, id: int):

    data = db.get(model, id)

    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{model.__name__} not found"
        )
    
    return data

def get_count(db: Session, model):
    
    total_count = db.scalar(select(func.count()).select_from(model))

    return total_count

def get_bill_total(db: Session, bill_id: int):
    stmt = select(
        func.coalesce(
            func.sum(
                BillItem.qunatity * BillItem.unit_price
            ),
            0
        )
    ).where(BillItem.bill_id == bill_id)

    return db.scalar(stmt)