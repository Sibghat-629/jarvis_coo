import json
from typing import Generator

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.organization import Organization
from app.models.skill import Skill
from app.models.user import User
from app.models.skill_version import SkillVersion


def get_current_user_id(request) -> str:
    user_id = request.headers.get("X-User-ID")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authentication")
    return user_id


def document_user_header(user_id: str = Header(..., alias="X-User-ID")) -> str:
    return user_id


def get_current_user(request, db: Session = Depends(get_db)) -> User:
    user_id = get_current_user_id(request)
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication")
    return user


def require_owner(user: User = Depends(get_current_user)) -> User:
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owners may perform this action")
    return user


def ensure_skill_belongs_to_org(db: Session, skill_id: str, organization_id: str) -> Skill:
    skill = db.query(Skill).filter(Skill.id == skill_id, Skill.organization_id == organization_id).first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    return skill


def ensure_version_belongs_to_skill(db: Session, skill_id: str, version_id: str, organization_id: str) -> SkillVersion:
    version = (
        db.query(SkillVersion)
        .filter(
            SkillVersion.id == version_id,
            SkillVersion.skill_id == skill_id,
            SkillVersion.organization_id == organization_id,
        )
        .first()
    )
    if not version:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill version not found")
    return version


def setup_seed_data():
    from app.database import get_session_factory

    session_factory = get_session_factory()
    db = session_factory()
    try:
        if not db.query(Organization).count():
            db.add_all(
                [
                    Organization(id="abc", name="ABC Construction"),
                    Organization(id="xyz", name="XYZ Builders"),
                ]
            )
        if not db.query(User).count():
            db.add_all(
                [
                    User(id="abc-owner", organization_id="abc", name="ABC Owner", role="owner"),
                    User(id="abc-member", organization_id="abc", name="ABC Member", role="member"),
                    User(id="xyz-owner", organization_id="xyz", name="XYZ Owner", role="owner"),
                    User(id="xyz-member", organization_id="xyz", name="XYZ Member", role="member"),
                ]
            )
        db.commit()
    finally:
        db.close()
