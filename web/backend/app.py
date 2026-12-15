"""Local FastAPI endpoints for geographic IP-range discovery."""

import json
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .schemas import GeographicDiscoveryRequest, GeographicDiscoveryResponse
from .services import (
    DiscoveryEngine,
    get_discovery_engine,
    run_geographic_discovery,
)

logger = logging.getLogger(__name__)
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"

app = FastAPI(
    title="Location-to-IP Research API",
    description=(
        "Local geographic candidate discovery using the existing DB-IP "
        "DiscoveryEngine. Results are approximate dataset associations."
    ),
    version="1.0.0",
)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the API process is responsive, not dataset readiness."""
    return {"status": "ok"}


@app.post(
    "/api/geographic-discovery",
    response_model=GeographicDiscoveryResponse,
)
def geographic_discovery(
    request: GeographicDiscoveryRequest,
    engine: DiscoveryEngine = Depends(get_discovery_engine),
) -> dict:
    try:
        return run_geographic_discovery(
            engine,
            request.latitude,
            request.longitude,
            request.radius_km,
        )
    except json.JSONDecodeError as error:
        logger.exception("The discovery manifest could not be parsed.")
        raise HTTPException(
            status_code=500,
            detail="The discovery manifest could not be processed.",
        ) from error
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="The configured discovery dataset is unavailable.",
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected geographic discovery failure.")
        raise HTTPException(
            status_code=500,
            detail="Geographic discovery could not be completed.",
        ) from error
