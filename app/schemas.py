from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


# --- Request schemas ---


class ExtractRequest(BaseModel):
    """Request body for extracting action items from text."""
    text: str
    save_note: bool = False


class MarkDoneRequest(BaseModel):
    """Request body for marking an action item as done/undone."""
    done: bool = True


class CreateNoteRequest(BaseModel):
    """Request body for creating a new note."""
    content: str


# --- Response schemas ---


class ActionItemResponse(BaseModel):
    """A single action item."""
    id: int
    text: str


class ExtractResponse(BaseModel):
    """Response from the extract endpoint."""
    note_id: Optional[int] = None
    items: List[ActionItemResponse]


class MarkDoneResponse(BaseModel):
    """Response from the mark done endpoint."""
    id: int
    done: bool


class ActionItemDetailResponse(BaseModel):
    """A single action item with full details."""
    id: int
    note_id: Optional[int] = None
    text: str
    done: bool
    created_at: str


class NoteResponse(BaseModel):
    """Response for a single note."""
    id: int
    content: str
    created_at: str
