from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.dependencies import setup_seed_data
from app.api.organizations import router as organizations_router
from app.api.runtime import router as runtime_router
from app.api.skills import audit_router, router as skills_router
from app.database import Base, get_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=get_engine())
    setup_seed_data()
    yield


app = FastAPI(title="Jarvis AI COO Skill Registry", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(organizations_router)
app.include_router(skills_router)
app.include_router(audit_router)
app.include_router(runtime_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
