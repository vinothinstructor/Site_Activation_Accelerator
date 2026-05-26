from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.graph import build_graph
from app.routers.activations import router as activations_router
from app.routers.health import router as health_router
from app.routers.streams import router as streams_router
from app.routers.system import router as system_router
from app.streaming.manager import ActivationManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.graph = build_graph()
    app.state.activations = ActivationManager()
    print(f"LangGraph supervisor ready. LLM_MODE={settings.llm_mode}")
    yield


app = FastAPI(
    title="Site Activation Accelerator API",
    version="0.3.0",
    description="Agentic backend for the IQVIA Site Activation Accelerator prototype.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"http://localhost:\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(activations_router)
app.include_router(streams_router)
app.include_router(system_router)
