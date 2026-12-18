"""Local FastAPI endpoints for geographic IP-range discovery."""

import json
import logging
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .schemas import (
    AuthorizedToolScanRequest,
    AuthorizedTargetReviewRequest,
    AuthorizedTargetReviewResponse,
    GeographicDiscoveryRequest,
    GeographicDiscoveryResponse,
    IPRangeClassificationBatchRequest,
    IPRangeClassificationBatchResponse,
    IPRangeClassificationRequest,
    IPRangeClassificationResponse,
    SpiderFootInvestigationRequest,
    WorldwideAggregatesResponse,
    WorldwideCountriesResponse,
    WorldwideCountrySummariesResponse,
    WorldwideRecordsResponse,
)
from .services import (
    DiscoveryEngine,
    SpatialIndex,
    get_dataset_record_count,
    get_discovery_engine,
    get_worldwide_index,
    run_geographic_discovery,
)
from location_ip_research.services.ip_range_classifier import classify_ip_range
from .nmap_integration import (
    get_nmap_status,
    review_nmap_target,
    run_nmap_scan,
)
from .spiderfoot_integration import (
    get_spiderfoot_investigation,
    get_spiderfoot_status,
    start_spiderfoot_investigation,
)
from location_ip_research.services.adapter_errors import (
    AdapterDisabledError,
    AuthorizationRequiredError,
    InvalidModuleSelectionError,
    InvalidTargetError,
    ToolExecutionError,
    ToolTimeoutError,
    ToolUnavailableError,
    UnauthorizedTargetError,
)

logger = logging.getLogger(__name__)
FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def _validated_database_record_count(index: SpatialIndex) -> int | None:
    if index.manifest_path is None:
        return None
    try:
        return get_dataset_record_count(index.manifest_path)
    except (OSError, json.JSONDecodeError) as error:
        logger.exception("The dataset validation manifest could not be read.")
        raise HTTPException(
            status_code=500,
            detail="The dataset validation manifest could not be processed.",
        ) from error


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


@app.get("/api/intelligence/nmap/status")
def nmap_status() -> dict:
    try:
        return get_nmap_status()
    except ToolUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post(
    "/api/intelligence/nmap/target-review",
    response_model=AuthorizedTargetReviewResponse,
)
def nmap_target_review_endpoint(request: AuthorizedTargetReviewRequest) -> dict:
    try:
        return review_nmap_target(
            target=request.target,
            candidate_ip_start=request.candidate_ip_start,
            candidate_ip_end=request.candidate_ip_end,
            authorization_scope=request.authorization_scope,
            authorization_confirmed=request.authorization_confirmed,
        )
    except AuthorizationRequiredError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except UnauthorizedTargetError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except InvalidTargetError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ToolUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected Nmap target review failure.")
        raise HTTPException(
            status_code=500,
            detail="Authorized target review could not be completed.",
        ) from error


@app.post("/api/intelligence/nmap/scans")
def nmap_scan(
    request: AuthorizedToolScanRequest,
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    try:
        result = run_nmap_scan(
            target=request.target,
            authorization_scope=request.authorization_scope,
            authorization_confirmed=request.authorization_confirmed,
        )
        if not result.get("camera_identifications"):
            return result

        index_available = index.available()
        for identification in result["camera_identifications"]:
            if not index_available:
                identification["geographic_association"] = {
                    "source": "DB-IP",
                    "status": "unavailable",
                    "reason": "The read-only DB-IP geographic index is unavailable.",
                }
                continue
            try:
                association = index.lookup_ip(identification["ip_address"])
            except sqlite3.Error:
                logger.exception("DB-IP exact-IP lookup failed after Nmap completion.")
                association = None
                identification["geographic_association"] = {
                    "source": "DB-IP",
                    "status": "unavailable",
                    "reason": "The read-only DB-IP lookup failed.",
                }
            else:
                identification["geographic_association"] = association or {
                    "source": "DB-IP",
                    "status": "unresolved",
                    "reason": (
                        "No unambiguous DB-IP range with valid coordinates matched this IP."
                    ),
                }
        return result
    except (AdapterDisabledError, ToolUnavailableError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except (AuthorizationRequiredError, UnauthorizedTargetError) as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except InvalidTargetError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ToolTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except ToolExecutionError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.get("/api/intelligence/spiderfoot/status")
def spiderfoot_status() -> dict:
    try:
        return get_spiderfoot_status()
    except ToolUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/intelligence/spiderfoot/investigations")
def spiderfoot_start(
    request: SpiderFootInvestigationRequest,
) -> dict:
    try:
        return start_spiderfoot_investigation(
            target=request.target,
            modules=request.modules,
            authorization_scope=request.authorization_scope,
            authorization_confirmed=request.authorization_confirmed,
        )
    except (AdapterDisabledError, ToolUnavailableError) as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except (AuthorizationRequiredError, UnauthorizedTargetError) as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except (InvalidTargetError, InvalidModuleSelectionError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ToolExecutionError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.post(
    "/api/classification/range",
    response_model=IPRangeClassificationResponse,
)
def classify_ip_range_endpoint(request: IPRangeClassificationRequest) -> dict:
    try:
        return classify_ip_range(request.ip_start, request.ip_end)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected SpiderFoot integration failure.")
        raise HTTPException(
            status_code=500,
            detail="SpiderFoot investigation could not be completed.",
        ) from error


@app.post(
    "/api/classification/ranges",
    response_model=IPRangeClassificationBatchResponse,
)
def classify_ip_ranges_endpoint(
    request: IPRangeClassificationBatchRequest,
) -> dict:
    record_indices = [item.record_index for item in request.ranges]
    if len(record_indices) != len(set(record_indices)):
        raise HTTPException(
            status_code=422,
            detail="record_index values must be unique within a classification batch.",
        )
    try:
        return {
            "ranges": [
                {
                    "record_index": item.record_index,
                    **classify_ip_range(item.ip_start, item.ip_end),
                }
                for item in request.ranges
            ]
        }
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected batch IP range classification failure.")
        raise HTTPException(
            status_code=500,
            detail="IP range classification could not be completed.",
        ) from error


@app.get("/api/intelligence/spiderfoot/investigations/{scan_id}")
def spiderfoot_investigation_status(scan_id: str) -> dict:
    try:
        return get_spiderfoot_investigation(scan_id)
    except (ToolUnavailableError, UnauthorizedTargetError) as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except InvalidTargetError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ToolExecutionError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected SpiderFoot status lookup failure.")
        raise HTTPException(
            status_code=500,
            detail="SpiderFoot investigation status could not be loaded.",
        ) from error


@app.post(
    "/api/geographic-discovery",
    response_model=GeographicDiscoveryResponse,
)
def geographic_discovery(
    request: GeographicDiscoveryRequest,
    engine: DiscoveryEngine = Depends(get_discovery_engine),
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    if not index.available():
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        )
    try:
        result = run_geographic_discovery(
            engine,
            index,
            request.latitude,
            request.longitude,
            request.radius_km,
        )
        result["database_record_count"] = get_dataset_record_count(
            engine.manifest_path
        )
        return result
    except json.JSONDecodeError as error:
        logger.exception("The discovery manifest could not be parsed.")
        raise HTTPException(
            status_code=500,
            detail="The discovery manifest could not be processed.",
        ) from error
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        logger.exception("Indexed geographic discovery failed.")
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error
    except Exception as error:
        logger.exception("Unexpected geographic discovery failure.")
        raise HTTPException(
            status_code=500,
            detail="Geographic discovery could not be completed.",
        ) from error


@app.get(
    "/api/worldwide/countries",
    response_model=WorldwideCountriesResponse,
)
def worldwide_countries(
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    if not index.available():
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        )
    try:
        return {"countries": index.countries(), "index_status": "available"}
    except sqlite3.Error as error:
        logger.exception("Worldwide country lookup failed.")
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error


@app.get(
    "/api/worldwide/country-summaries",
    response_model=WorldwideCountrySummariesResponse,
)
def worldwide_country_summaries(
    family: str = Query("all"),
    country: str | None = Query(None),
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    if not index.available():
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        )
    if family not in ("all", "ipv4", "ipv6"):
        raise HTTPException(
            status_code=422,
            detail="Family must be all, ipv4, or ipv6.",
        )
    try:
        summaries = index.country_summaries(country)
        return {
            "country": country,
            "family": family,
            "summary_count": len(summaries),
            "summaries": summaries,
            "database_record_count": _validated_database_record_count(index),
            "index_status": "available",
        }
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        logger.exception("Worldwide country summary lookup failed.")
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error


@app.get(
    "/api/worldwide/aggregates",
    response_model=WorldwideAggregatesResponse,
)
def worldwide_aggregates(
    west: float = Query(...),
    south: float = Query(...),
    east: float = Query(...),
    north: float = Query(...),
    zoom: int = Query(...),
    family: str = Query("all"),
    country: str | None = Query(None),
    limit: int = Query(500),
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    if not index.available():
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        )
    try:
        aggregates = index.aggregates(
            west,
            south,
            east,
            north,
            zoom,
            family,
            limit,
            country,
        )
        if aggregates:
            grid_size = aggregates[0]["grid_size"]
        else:
            from location_ip_research.services.spatial_index import grid_size_for_zoom
            grid_size = grid_size_for_zoom(zoom)
        return {
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "zoom": zoom,
            "family": family,
            "country": country,
            "grid_size": grid_size,
            "total_aggregates": len(aggregates),
            "aggregates": aggregates,
            "index_status": "available",
        }
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        logger.exception("Worldwide aggregate query failed.")
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error


@app.get(
    "/api/worldwide/records",
    response_model=WorldwideRecordsResponse,
)
def worldwide_records(
    west: float = Query(...),
    south: float = Query(...),
    east: float = Query(...),
    north: float = Query(...),
    family: str = Query("all"),
    country: str | None = Query(None),
    limit: int = Query(500),
    offset: int = Query(0),
    index: SpatialIndex = Depends(get_worldwide_index),
) -> dict:
    if not index.available():
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        )
    try:
        records, total_count, family_counts = index.records_with_counts(
            west,
            south,
            east,
            north,
            family,
            limit,
            offset,
            country,
        )
        return {
            "west": west,
            "south": south,
            "east": east,
            "north": north,
            "family": family,
            "country": country,
            "limit": limit,
            "offset": offset,
            "returned_count": len(records),
            "total_count": total_count,
            "ipv4_count": family_counts["ipv4"],
            "ipv6_count": family_counts["ipv6"],
            "truncated": offset + len(records) < total_count,
            "records": records,
            "database_record_count": _validated_database_record_count(index),
            "index_status": "available",
        }
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except sqlite3.Error as error:
        logger.exception("Worldwide record query failed.")
        raise HTTPException(
            status_code=503,
            detail="The derived worldwide spatial index is unavailable.",
        ) from error
