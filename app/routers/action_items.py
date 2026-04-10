from __future__ import annotations

import sqlite3
from typing import List, Optional

from fastapi import APIRouter, HTTPException

from .. import db
from ..services.extract import extract_action_items, extract_action_items_llm
from ..schemas import (
    ExtractRequest,
    ExtractResponse,
    ActionItemResponse,
    ActionItemDetailResponse,
    MarkDoneRequest,
    MarkDoneResponse,
)


router = APIRouter(prefix="/action-items", tags=["action-items"])


@router.post("/extract")
def extract(payload: ExtractRequest) -> ExtractResponse:
    # Validate text is not empty after stripping whitespace
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    try:
        note_id: Optional[int] = None
        if payload.save_note:
            note_id = db.insert_note(text)

        items = extract_action_items(text)
        ids = db.insert_action_items(items, note_id=note_id)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while extracting action items")

    return ExtractResponse(
        note_id=note_id,
        items=[ActionItemResponse(id=i, text=t) for i, t in zip(ids, items)],
    )


@router.post("/extract-llm")
def extract_llm(payload: ExtractRequest) -> ExtractResponse:
    """Extract action items using the LLM-powered extraction."""
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="text is required")

    try:
        note_id: Optional[int] = None
        if payload.save_note:
            note_id = db.insert_note(text)

        items = extract_action_items_llm(text)
        ids = db.insert_action_items(items, note_id=note_id)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while extracting action items")

    return ExtractResponse(
        note_id=note_id,
        items=[ActionItemResponse(id=i, text=t) for i, t in zip(ids, items)],
    )


@router.get("")
def list_all(note_id: Optional[int] = None) -> List[ActionItemDetailResponse]:
    try:
        rows = db.list_action_items(note_id=note_id)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while listing action items")

    return [
        ActionItemDetailResponse(
            id=r["id"],
            note_id=r["note_id"],
            text=r["text"],
            done=bool(r["done"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/{action_item_id}/done")
def mark_done(action_item_id: int, payload: MarkDoneRequest) -> MarkDoneResponse:
    # Check if the action item exists before updating
    item = db.get_action_item(action_item_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Action item {action_item_id} not found")

    try:
        db.mark_action_item_done(action_item_id, payload.done)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while updating action item")

    return MarkDoneResponse(id=action_item_id, done=payload.done)


