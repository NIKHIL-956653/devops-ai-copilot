# ingestion/chunker.py
#
# PURPOSE:
#   Take raw file dicts (from file_loader.py) and split them into
#   meaningful semantic chunks — not fixed-size windows.
#
# Each chunk is a dict:
#   {
#     "source":   "project_06/Jenkinsfile",
#     "type":     "jenkinsfile" | "yaml" | "shell" | "dockerfile" | "env",
#     "label":    "stage: Build & Push Docker Image",
#     "content":  "stage('Build & Push Docker Image') {\n  steps { ... }\n}"
#   }

import re
import yaml  # pip install pyyaml


# ════════════════════════════════════════════════════════════════════
# PUBLIC ENTRY POINT
# ════════════════════════════════════════════════════════════════════

def chunk_file(file_dict: dict) -> list[dict]:
    """
    Route a loaded file to the correct chunker based on its type.
    Returns a list of chunk dicts.
    """
    ftype   = file_dict["file_type"]
    content = file_dict["content"]
    source  = file_dict["path"]

    if ftype in ("jenkinsfile", "groovy"):
        return _chunk_jenkinsfile(content, source)

    if ftype == "yaml":
        return _chunk_yaml(content, source)

    if ftype == "shell":
        return _chunk_shell(content, source)

    if ftype in ("dockerfile", "env"):
        # Small self-contained files → one chunk each
        return [_make_chunk(source, ftype, ftype.capitalize(), content)]

    if ftype == "python":
        return _chunk_python(content, source)

    # Fallback for unknown types
    return [_make_chunk(source, ftype, "full-file", content)]


def chunk_all(file_list: list[dict]) -> list[dict]:
    """Chunk every loaded file and return a flat list of all chunks."""
    all_chunks = []
    for f in file_list:
        chunks = chunk_file(f)
        all_chunks.extend(chunks)
    return all_chunks


# ════════════════════════════════════════════════════════════════════
# JENKINSFILE CHUNKER  →  one chunk per stage('...') { } block
# ════════════════════════════════════════════════════════════════════

def _chunk_jenkinsfile(content: str, source: str) -> list[dict]:
    """
    Split a Jenkinsfile into one chunk per stage.

    Strategy:
      1. Find every stage('SomeName') header via regex.
      2. Collect everything from that header until the next stage
         header (or end of file), preserving nested braces as-is.
      3. Also grab any pipeline-level preamble (agent, environment).

    Falls back to whole file if no stages are found.
    """
    chunks = []

    stage_pattern = re.compile(r"stage\s*\(['\"](.+?)['\"]\)", re.IGNORECASE)
    matches       = list(stage_pattern.finditer(content))

    if not matches:
        return [_make_chunk(source, "jenkinsfile", "full-pipeline", content)]

    # Grab pipeline-level preamble before the first stage
    preamble_end = matches[0].start()
    preamble     = content[:preamble_end].strip()
    if preamble:
        chunks.append(_make_chunk(source, "jenkinsfile", "pipeline-preamble", preamble))

    # Extract each stage block
    for i, match in enumerate(matches):
        stage_name = match.group(1)
        start      = match.start()
        end        = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        block      = content[start:end].strip()

        chunks.append(_make_chunk(
            source  = source,
            ftype   = "jenkinsfile",
            label   = f"stage: {stage_name}",
            content = block,
        ))

    return chunks


# ════════════════════════════════════════════════════════════════════
# YAML CHUNKER  →  one chunk per Kubernetes resource (kind:)
# ════════════════════════════════════════════════════════════════════

def _chunk_yaml(content: str, source: str) -> list[dict]:
    """
    Split a YAML file into logical sections.

    Strategy:
      • Split on --- (YAML multi-document separator).
      • For each document, parse it to extract:
            kind + metadata.name  (Kubernetes style)
            or top-level keys     (generic YAML)
      • Falls back to raw text chunk if YAML parsing fails.
    """
    chunks = []

    raw_docs = re.split(r"^---\s*$", content, flags=re.MULTILINE)
    raw_docs = [d.strip() for d in raw_docs if d.strip()]

    if not raw_docs:
        return [_make_chunk(source, "yaml", "full-yaml", content)]

    for doc_text in raw_docs:
        label = _yaml_label(doc_text)
        chunks.append(_make_chunk(source, "yaml", label, doc_text))

    return chunks


def _yaml_label(doc_text: str) -> str:
    """Build a human-readable label from a YAML document."""
    try:
        doc = yaml.safe_load(doc_text)
        if not isinstance(doc, dict):
            return "yaml-document"

        kind = doc.get("kind", "")
        if kind:
            name = ""
            meta = doc.get("metadata", {})
            if isinstance(meta, dict):
                name = meta.get("name", "")
            return f"{kind}: {name}".strip(": ")

        # Generic YAML: show top-level keys
        keys = list(doc.keys())[:3]
        return "yaml: " + ", ".join(str(k) for k in keys)

    except Exception:
        return "yaml-document"


# ════════════════════════════════════════════════════════════════════
# SHELL SCRIPT CHUNKER  →  split on functions or comment dividers
# ════════════════════════════════════════════════════════════════════

def _chunk_shell(content: str, source: str) -> list[dict]:
    """
    Split a shell script into meaningful blocks.

    Priority order:
      1. Named functions:    function build_image() { ... }
                             build_image() { ... }
      2. Section dividers:   # --- Section Name ---
                             # ===== style comment headers
      3. Fallback:           whole script as one chunk
    """
    chunks = []

    # -- Try function-based splitting --
    func_pattern = re.compile(
        r"^(function\s+\w+\s*\(\)|[\w_]+\s*\(\))\s*\{",
        re.MULTILINE
    )
    func_matches = list(func_pattern.finditer(content))

    if func_matches:
        # Preamble before first function (shebang, global vars)
        preamble = content[:func_matches[0].start()].strip()
        if preamble:
            chunks.append(_make_chunk(source, "shell", "script-header", preamble))

        for i, match in enumerate(func_matches):
            func_sig  = match.group(0)
            func_name = re.search(r"[\w_]+", func_sig).group(0)
            start     = match.start()
            end       = func_matches[i + 1].start() if i + 1 < len(func_matches) else len(content)
            block     = content[start:end].strip()

            chunks.append(_make_chunk(
                source  = source,
                ftype   = "shell",
                label   = f"function: {func_name}",
                content = block,
            ))

        return chunks

    # -- Try comment-divider splitting --
    divider_pattern = re.compile(
        r"^#+\s*[-=]{3,}.*$|^#+\s{0,2}[A-Z][\w\s]{3,}$",
        re.MULTILINE
    )
    divider_matches = list(divider_pattern.finditer(content))

    if len(divider_matches) >= 2:
        for i, match in enumerate(divider_matches):
            section_header = match.group(0).strip("# -=\n").strip()
            start = match.start()
            end   = divider_matches[i + 1].start() if i + 1 < len(divider_matches) else len(content)
            block = content[start:end].strip()

            chunks.append(_make_chunk(
                source  = source,
                ftype   = "shell",
                label   = f"section: {section_header or 'block-' + str(i+1)}",
                content = block,
            ))

        return chunks

    # -- Fallback: whole file --
    return [_make_chunk(source, "shell", "full-script", content)]


# ════════════════════════════════════════════════════════════════════
# HELPERS
# ════════════════════════════════════════════════════════════════════

def _make_chunk(source: str, ftype: str, label: str, content: str) -> dict:
    """Build a standardised chunk dict."""
    return {
        "source":  source,
        "type":    ftype,
        "label":   label,
        "content": content,
    }


# ════════════════════════════════════════════════════════════════════
# PYTHON CHUNKER  →  split on def / class definitions
# ════════════════════════════════════════════════════════════════════

def _chunk_python(content: str, source: str) -> list[dict]:
    """
    Split Python files into meaningful chunks.
    Split by functions and classes.
    """
    chunks = []

    func_pattern = re.compile(
        r"^(def\s+\w+|class\s+\w+)",
        re.MULTILINE
    )
    matches = list(func_pattern.finditer(content))

    if not matches:
        return [_make_chunk(source, "python", "full-script", content)]

    # Preamble before first function
    preamble = content[:matches[0].start()].strip()
    if preamble:
        chunks.append(_make_chunk(source, "python", "imports", preamble))

    # Each function/class as chunk
    for i, match in enumerate(matches):
        name  = match.group(0).strip()
        start = match.start()
        end   = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        block = content[start:end].strip()

        chunks.append(_make_chunk(
            source  = source,
            ftype   = "python",
            label   = name,
            content = block,
        ))

    return chunks


# ════════════════════════════════════════════════════════════════════
# SELF-TEST
# ════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import sys
    sys.path.insert(0, ".")
    from ingestion.file_loader import load_files

    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    files    = load_files(data_dir)
    chunks   = chunk_all(files)

    print(f"\n{'='*60}")
    print(f"  Total chunks produced: {len(chunks)}")
    print(f"{'='*60}\n")

    for i, chunk in enumerate(chunks):
        print(f"  Chunk #{i+1}")
        print(f"    source : {chunk['source']}")
        print(f"    type   : {chunk['type']}")
        print(f"    label  : {chunk['label']}")
        preview = chunk["content"][:120].replace("\n", " ↵ ")
        print(f"    preview: {preview}…")
        print()