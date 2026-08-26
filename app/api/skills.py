import hashlib
import json
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dependencies import document_user_header, ensure_skill_belongs_to_org, ensure_version_belongs_to_skill, get_current_user
from app.database import get_db
from app.models.audit_log import AuditLog
from app.models.skill import Skill
from app.models.skill_version import SkillVersion
from app.schemas.audit import AuditLogRead
from app.schemas.skill import SkillCreate, SkillRead, SkillUpdate
from app.schemas.skill_version import SkillVersionActivationResult, SkillVersionCreate, SkillVersionRead

router = APIRouter(
    prefix="/skills",
    tags=["skills"],
    dependencies=[Depends(document_user_header)],
)

audit_router = APIRouter(
    tags=["skills"],
    dependencies=[Depends(document_user_header)],
)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SkillRead)
def create_skill(
    payload: SkillCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    skill_id = f"skill-{hashlib.sha256(f'{user.organization_id}:{payload.name}:{datetime.utcnow().timestamp()}'.encode()).hexdigest()[:16]}"
    skill = Skill(
        id=skill_id,
        organization_id=user.organization_id,
        name=payload.name,
        description=payload.description,
        department=payload.department,
        status="draft",
        review_status="pending",
        created_by=user.id,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    version_id = f"ver-{hashlib.sha256(f'{skill.id}:{payload.instructions}:{datetime.utcnow().timestamp()}'.encode()).hexdigest()[:16]}"
    version = SkillVersion(
        id=version_id,
        skill_id=skill.id,
        organization_id=skill.organization_id,
        version_number=1,
        instructions=payload.instructions,
        requested_tools=json.dumps(payload.requested_tools),
        status="draft",
        created_by=user.id,
        content_hash=hashlib.sha256(payload.instructions.encode()).hexdigest(),
    )
    db.add(version)
    db.commit()
    db.refresh(skill)
    skill.versions = [version]
    return skill


@router.get("", response_model=List[SkillRead])
def list_skills(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skills = db.query(Skill).filter(Skill.organization_id == user.organization_id).all()
    result = []
    for skill in skills:
        skill.versions = db.query(SkillVersion).filter(SkillVersion.skill_id == skill.id).order_by(SkillVersion.version_number).all()
        result.append(skill)
    return result


@router.get("/audit", response_model=List[AuditLogRead])
def list_audit_logs(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    logs = db.query(AuditLog).filter(AuditLog.organization_id == user.organization_id).order_by(AuditLog.created_at.desc()).all()
    return logs


@audit_router.get("/audit", response_model=List[AuditLogRead])
def list_audit_logs_legacy(request: Request, db: Session = Depends(get_db)):
    return list_audit_logs(request, db)


@router.get("/{skill_id}", response_model=SkillRead)
def get_skill(skill_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skill = ensure_skill_belongs_to_org(db, skill_id, user.organization_id)
    skill.versions = db.query(SkillVersion).filter(SkillVersion.skill_id == skill.id).order_by(SkillVersion.version_number).all()
    return skill


@router.post("/{skill_id}/review")
def review_skill(skill_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skill = ensure_skill_belongs_to_org(db, skill_id, user.organization_id)
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owners may review skills")
    skill.review_status = "approved"
    db.add(skill)
    db.commit()
    return {"status": "reviewed", "skill_id": skill.id, "review_status": skill.review_status}


@router.post("/{skill_id}/versions", response_model=SkillVersionRead)
def create_skill_version(skill_id: str, payload: SkillVersionCreate, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skill = ensure_skill_belongs_to_org(db, skill_id, user.organization_id)
    next_number = (db.query(func.max(SkillVersion.version_number)).filter(SkillVersion.skill_id == skill.id).scalar() or 0) + 1
    version = SkillVersion(
        id=f"ver-{hashlib.sha256(f'{skill.id}:{next_number}:{datetime.utcnow().timestamp()}'.encode()).hexdigest()[:16]}",
        skill_id=skill.id,
        organization_id=skill.organization_id,
        version_number=next_number,
        instructions=payload.instructions,
        requested_tools=json.dumps(payload.requested_tools),
        status="draft",
        created_by=user.id,
        content_hash=hashlib.sha256(payload.instructions.encode()).hexdigest(),
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    db.add(
        AuditLog(
            id=f"audit-{hashlib.sha256(f'{version.id}:VERSION_CREATED:{datetime.utcnow().timestamp()}'.encode()).hexdigest()[:12]}",
            organization_id=user.organization_id,
            actor_id=user.id,
            event_type="VERSION_CREATED",
            skill_id=skill.id,
            version_id=version.id,
            event_metadata=json.dumps({"version_number": version.version_number}),
        )
    )
    db.commit()
    return version


@router.post("/{skill_id}/versions/{version_id}/activate", response_model=SkillVersionActivationResult)
def activate_skill_version(skill_id: str, version_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owners may activate a skill version")
    skill = ensure_skill_belongs_to_org(db, skill_id, user.organization_id)
    version = ensure_version_belongs_to_skill(db, skill_id, version_id, user.organization_id)
    if skill.status == "disabled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Disabled skills cannot be activated")
    if skill.review_status != "approved":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill must be reviewed before activation")
    if version.status == "active":
        return {"skill_id": skill.id, "version_id": version.id, "status": "active", "organization_id": user.organization_id}
    active_versions = db.query(SkillVersion).filter(SkillVersion.skill_id == skill.id, SkillVersion.is_active.is_(True)).all()
    for existing in active_versions:
        existing.is_active = False
        existing.status = "inactive"
    version.is_active = True
    version.status = "active"
    version.activated_at = datetime.utcnow()
    skill.status = "active"
    db.add(version)
    db.add(skill)
    db.add(
        AuditLog(
            id=f"audit-{hashlib.sha256(f'{version.id}:VERSION_ACTIVATED:{datetime.utcnow().timestamp()}'.encode()).hexdigest()[:12]}",
            organization_id=user.organization_id,
            actor_id=user.id,
            event_type="VERSION_ACTIVATED",
            skill_id=skill.id,
            version_id=version.id,
            event_metadata=json.dumps({"version_number": version.version_number}),
        )
    )
    db.commit()
    return {"skill_id": skill.id, "version_id": version.id, "status": "active", "organization_id": user.organization_id}


@router.post("/{skill_id}/disable")
def disable_skill(skill_id: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skill = ensure_skill_belongs_to_org(db, skill_id, user.organization_id)
    if user.role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only owners may disable a skill")
    skill.status = "disabled"
    for version in db.query(SkillVersion).filter(SkillVersion.skill_id == skill.id).all():
        version.status = "inactive"
        version.is_active = False
    db.add(skill)
    db.commit()
    return {"status": "disabled", "skill_id": skill.id}


