import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from fastapi import Depends

from app.api.dependencies import document_user_header, get_current_user
from app.database import get_db
from app.models.skill import Skill
from app.models.skill_version import SkillVersion

router = APIRouter(
    prefix="/runtime",
    tags=["runtime"],
    dependencies=[Depends(document_user_header)],
)


@router.get("/skills/{department}")
def get_active_skills_for_department(department: str, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    skills = (
        db.query(Skill)
        .filter(
            Skill.organization_id == user.organization_id,
            Skill.department == department,
            Skill.status == "active",
            Skill.review_status == "approved",
        )
        .all()
    )
    result = []
    for skill in skills:
        versions = (
            db.query(SkillVersion)
            .filter(
                SkillVersion.skill_id == skill.id,
                SkillVersion.organization_id == user.organization_id,
                SkillVersion.is_active.is_(True),
            )
            .all()
        )
        for version in versions:
            result.append(
                {
                    "id": skill.id,
                    "organization_id": skill.organization_id,
                    "name": skill.name,
                    "description": skill.description,
                    "department": skill.department,
                    "status": skill.status,
                    "version_id": version.id,
                    "instructions": version.instructions,
                    "requested_tools": json.loads(version.requested_tools),
                }
            )
    return result
