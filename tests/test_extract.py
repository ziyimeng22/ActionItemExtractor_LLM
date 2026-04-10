import os
import pytest

from ..app.services.extract import extract_action_items, extract_action_items_llm


def test_extract_bullets_and_checkboxes():
    text = """
    Notes from meeting:
    - [ ] Set up database
    * implement API extract endpoint
    1. Write tests
    Some narrative sentence.
    """.strip()

    items = extract_action_items(text)
    assert "Set up database" in items
    assert "implement API extract endpoint" in items
    assert "Write tests" in items


# --- Unit tests for extract_action_items_llm ---

def test_llm_bullet_list():
    text = """
    - Buy groceries
    - Clean the house
    - Walk the dog"""
    items = extract_action_items_llm(text)
    items_lower = [item.lower() for item in items]

    assert len(items) >= 3
    assert any("groceries" in item for item in items_lower)
    assert any("clean" in item for item in items_lower)
    assert any("dog" in item for item in items_lower)


def test_llm_keyword_prefixed():
    text = """todo: Set up database
    action: Email the client"""
    items = extract_action_items_llm(text)
    items_lower = [item.lower() for item in items]

    assert len(items) >= 2
    assert any("database" in item for item in items_lower)
    assert any("email" in item or "client" in item for item in items_lower)

def test_llm_empty_input():
    items = extract_action_items_llm("")

    assert items == []

def test_llm_natural_sentences():
    text = (
        "Met with Sarah. She needs the report by Friday. "
        "Also, the server has been slow and someone should look into it."
    )
    items = extract_action_items_llm(text)
    items_lower = [item.lower() for item in items]

    assert len(items) >= 1
    assert any("report" in item for item in items_lower)
    assert any("server" in item or "investigate" in item or "look into" in item for item in items_lower)
