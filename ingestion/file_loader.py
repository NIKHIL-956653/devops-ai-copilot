# ingestion/file_loader.py
import os

SUPPORTED_EXTENSIONS = {
    ".yaml", ".yml",
    ".sh", ".env",
    ".groovy",
    ".py",
    ".txt",
    ".json",
}
SUPPORTED_FILENAMES  = {"Jenkinsfile", "Dockerfile"}

def is_relevant_file(filename: str) -> bool:
    name, ext = os.path.splitext(filename)
    return filename in SUPPORTED_FILENAMES or ext in SUPPORTED_EXTENSIONS

def load_files(data_dir: str) -> list:
    loaded = []
    for root, _, files in os.walk(data_dir):
        for filename in files:
            if not is_relevant_file(filename):
                continue
            full_path = os.path.join(root, filename)
            rel_path  = os.path.relpath(full_path, data_dir)
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().strip()
                if not content:
                    continue
                loaded.append({
                    "path":      rel_path,
                    "file_type": _detect_type(filename),
                    "content":   content,
                })
            except Exception as e:
                print(f"[WARN] Could not read {full_path}: {e}")
    return loaded

def _detect_type(filename: str) -> str:
    lower = filename.lower()
    if "jenkinsfile" in lower: return "jenkinsfile"
    if "dockerfile"  in lower: return "dockerfile"
    ext = os.path.splitext(filename)[1].lower()
    return {
        ".yaml": "yaml", ".yml": "yaml",
        ".sh":   "shell", ".env": "env", ".groovy": "groovy",
        ".py":   "python",
        ".txt":  "text",
        ".json": "json",
    }.get(ext, "unknown")