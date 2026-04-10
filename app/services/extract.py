from __future__ import annotations

import os
import re
from typing import List
import json
from typing import Any
from ollama import chat
from dotenv import load_dotenv

load_dotenv()

BULLET_PREFIX_PATTERN = re.compile(r"^\s*([-*•]|\d+\.)\s+")
KEYWORD_PREFIXES = (
    "todo:",
    "action:",
    "next:",
)


def _is_action_line(line: str) -> bool:
    stripped = line.strip().lower()
    if not stripped:
        return False
    if BULLET_PREFIX_PATTERN.match(stripped):
        return True
    if any(stripped.startswith(prefix) for prefix in KEYWORD_PREFIXES):
        return True
    if "[ ]" in stripped or "[todo]" in stripped:
        return True
    return False


def extract_action_items(text: str) -> List[str]:
    lines = text.splitlines()
    extracted: List[str] = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if _is_action_line(line):
            cleaned = BULLET_PREFIX_PATTERN.sub("", line)
            cleaned = cleaned.strip()
            # Trim common checkbox markers
            cleaned = cleaned.removeprefix("[ ]").strip()
            cleaned = cleaned.removeprefix("[todo]").strip()
            extracted.append(cleaned)
    # Fallback: if nothing matched, heuristically split into sentences and pick imperative-like ones
    if not extracted:
        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        for sentence in sentences:
            s = sentence.strip()
            if not s:
                continue
            if _looks_imperative(s):
                extracted.append(s)
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: List[str] = []
    for item in extracted:
        lowered = item.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        unique.append(item)
    return unique


def extract_action_items_llm(text: str) -> List[str]:
    """Extract action items from text using an LLM via Ollama.

    Sends the text to a local Ollama model and asks it to identify
    action items. Returns structured JSON output as a list of strings.
    """
    # Handle empty input
    if not text.strip():
        return []

    # Define the model to use (can be overridden via environment variable)
    model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")

    # Send the text to the LLM with a structured output schema
    # This forces the LLM to return exactly a JSON array of strings
    try:
        response = chat(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an assistant that extracts action items from notes. "
                        "Return a JSON array of strings, where each string is one action item. "
                        "If there are no action items, return an empty array []."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Extract all action items from the following notes:\n\n{text}",
                },
            ],
            format={"type": "array", "items": {"type": "string"}},
        )
    except Exception as e:
        raise RuntimeError(f"Ollama LLM request failed: {e}")

    # Parse the LLM response — schema guarantees it's a list of strings
    try:
        result = json.loads(response.message.content)
        return [str(item) for item in result]
    except (json.JSONDecodeError, AttributeError) as e:
        raise RuntimeError(f"Failed to parse LLM response: {e}")


def _looks_imperative(sentence: str) -> bool:
    words = re.findall(r"[A-Za-z']+", sentence)
    if not words:
        return False
    first = words[0]
    # Crude heuristic: treat these as imperative starters
    imperative_starters = {
        "add",
        "create",
        "implement",
        "fix",
        "update",
        "write",
        "check",
        "verify",
        "refactor",
        "document",
        "design",
        "investigate",
    }
    return first.lower() in imperative_starters
