from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import document_user_header, get_current_user
from app.database import get_db
from app.models.organization import Organization

router = APIRouter(
    prefix="/organizations",
    tags=["organizations"],
    dependencies=[Depends(document_user_header)],
)


@router.get("")
def list_organizations(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    return db.query(Organization).filter(Organization.id == user.organization_id).all()
