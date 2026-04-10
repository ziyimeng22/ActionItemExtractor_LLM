from __future__ import annotations

import sqlite3

from fastapi import APIRouter, HTTPException

from .. import db
from typing import List

from ..schemas import CreateNoteRequest, NoteResponse


router = APIRouter(prefix="/notes", tags=["notes"])


@router.post("")
def create_note(payload: CreateNoteRequest) -> NoteResponse:
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail="content is required")

    try:
        note_id = db.insert_note(content)
        note = db.get_note(note_id)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while creating note")

    if note is None:
        raise HTTPException(status_code=500, detail="Failed to retrieve note after creation")

    return NoteResponse(
        id=note["id"],
        content=note["content"],
        created_at=note["created_at"],
    )


@router.get("")
def list_notes() -> List[NoteResponse]:
    """Retrieve all notes."""
    try:
        rows = db.list_notes()
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while listing notes")

    return [
        NoteResponse(
            id=r["id"],
            content=r["content"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.get("/{note_id}")
def get_single_note(note_id: int) -> NoteResponse:
    try:
        row = db.get_note(note_id)
    except sqlite3.Error:
        raise HTTPException(status_code=500, detail="Database error while retrieving note")

    if row is None:
        raise HTTPException(status_code=404, detail="note not found")

    return NoteResponse(
        id=row["id"],
        content=row["content"],
        created_at=row["created_at"],
    )


