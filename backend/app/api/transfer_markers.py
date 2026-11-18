from pathlib import Path

from fastapi import APIRouter

from app.api.deps import DbPath
from app.core.categorize import apply_rules_in
from app.core.transfers import effective_markers, recompute_transfers_in
from app.db import connect, get_transfer_markers, replace_transfer_markers
from app.schemas import TransferMarkers, TransferMarkersOut

router = APIRouter(prefix="/api/transfer-markers", tags=["transfers"])


def _current(db_path: Path) -> TransferMarkersOut:
    with connect(db_path) as conn:
        return TransferMarkersOut(markers=effective_markers(conn), is_default=not get_transfer_markers(conn))


@router.get("")
def list_markers(db_path: DbPath) -> TransferMarkersOut:
    return _current(db_path)


@router.put("")
def update_markers(body: TransferMarkers, db_path: DbPath) -> TransferMarkersOut:
    """Replace the markers (an empty list restores the built-in default), re-pair transfers and
    re-apply the rules (a row that stops or starts being a transfer changes category), in one transaction."""
    with connect(db_path) as conn:
        replace_transfer_markers(conn, body.markers)
        recompute_transfers_in(conn)
        apply_rules_in(conn)
    return _current(db_path)
