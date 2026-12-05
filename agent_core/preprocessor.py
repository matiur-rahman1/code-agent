"""Structured JSON preprocessor for Architecture_Documentation.md & Architecture_View.md.

Parses markdown sections, requirements tables, OpenAPI/Proto/SQL blocks, and all
PlantUML architectural views (Logical, Process, Development, Physical) into a
compact, token-efficient JSON specification for the Code Agent.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


def _parse_markdown_sections(md_text: str) -> Dict[str, str]:
    sections: Dict[str, List[str]] = {}
    current = "Preamble"
    sections[current] = []
    for line in md_text.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
        if m:
            current = m.group(2).strip()
            sections.setdefault(current, [])
        else:
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}


def _extract_tables(md_text: str) -> List[List[Dict[str, str]]]:
    tables: List[List[Dict[str, str]]] = []
    lines = md_text.splitlines()
    i = 0
    while i < len(lines) - 1:
        if "|" in lines[i] and re.match(r"^\s*\|?[\s:\-|]+\|?\s*$", lines[i + 1]):
            headers = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            rows: List[Dict[str, str]] = []
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                vals = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if len(vals) == len(headers):
                    rows.append(dict(zip(headers, vals)))
                i += 1
            if rows:
                tables.append(rows)
        else:
            i += 1
    return tables


def _extract_plantuml_diagrams(view_text: str) -> List[Dict[str, Any]]:
    diagrams: List[Dict[str, Any]] = []
    current_view = "General"
    current_heading = ""
    lines = view_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        m_view = re.match(r"^##\s+(.+)$", line)
        if m_view:
            current_view = m_view.group(1).strip()
            i += 1
            continue
        m_num = re.match(r"^(\d+\.\s+.+)$", line)
        if m_num:
            current_heading = m_num.group(1).strip()
            i += 1
            continue
        if line.startswith("```plantuml"):
            block: List[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            code = "\n".join(block).strip()
            name_m = re.search(r"@startuml\s+([^\s]+)", code)
            name = name_m.group(1) if name_m else f"Diagram_{len(diagrams)+1}"
            # Extract classes, states, participants, and packages for compact reasoning
            classes = re.findall(r"class\s+(\w+)", code)
            states = re.findall(r"state\s+(\w+)", code)
            participants = re.findall(r"participant\s+(\w+)", code)
            packages = re.findall(r"package\s+(\w+)", code)
            artifacts = re.findall(r"artifact\s+(\w+)", code)
            diagrams.append(
                {
                    "view": current_view,
                    "heading": current_heading,
                    "name": name,
                    "entities": {
                        "classes": classes,
                        "states": states,
                        "participants": participants,
                        "packages": packages,
                        "artifacts": artifacts,
                    },
                    "plantuml": code,
                }
            )
        i += 1
    return diagrams


def preprocess_architecture_inputs(
    arch_doc_path: Path,
    arch_view_path: Path,
) -> Dict[str, Any]:
    """Read both architecture markdown files and emit a structured JSON spec."""
    doc_text = arch_doc_path.read_text(encoding="utf-8", errors="replace")
    view_text = arch_view_path.read_text(encoding="utf-8", errors="replace")

    sections = _parse_markdown_sections(doc_text)
    tables = _extract_tables(doc_text)
    diagrams = _extract_plantuml_diagrams(view_text)

    # Extract concise summary, requirements traceability, and domain entities
    all_classes = sorted({c for d in diagrams for c in d["entities"]["classes"]})
    all_states = sorted({s for d in diagrams for s in d["entities"]["states"]})
    all_packages = sorted({p for d in diagrams for p in d["entities"]["packages"]})
    all_artifacts = sorted({a for d in diagrams for a in d["entities"]["artifacts"]})

    # Compact code blocks from Architecture_Documentation.md (OpenAPI / SQL / Proto)
    code_blocks = [
        {"lang": m.group(1) or "text", "content": m.group(2).strip()}
        for m in re.finditer(r"```(\w*)\n([\s\S]*?)```", doc_text)
    ]

    spec: Dict[str, Any] = {
        "project_name": "Space Fractions Desktop Application",
        "target_platform": "Windows/Cross-Platform Desktop Application with GUI (NOT web-based)",
        "source_files": {
            "architecture_documentation": arch_doc_path.name,
            "architecture_views": arch_view_path.name,
        },
        "executive_summary": sections.get("A. Executive Summary", "")[:1200],
        "architecture_overview": sections.get("C. Architecture Overview", "")[:1200],
        "requirements_and_risk_tables": tables,
        "domain_model_summary": {
            "classes": all_classes,
            "states": all_states,
            "packages": all_packages,
            "components": all_artifacts,
            "diagram_count": len(diagrams),
        },
        "uml_diagrams": diagrams,
        "interface_and_schema_blocks": code_blocks[:6],
    }
    return spec


def save_preprocessed_spec(spec: Dict[str, Any], out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path
