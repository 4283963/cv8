import os
from pathlib import Path
from typing import List, Dict, Optional


SUPPORTED_EXTENSIONS = {
    ".py": "python",
    ".go": "go",
}

DEFAULT_IGNORE_DIRS = {
    ".git", ".svn", ".hg", ".idea", ".vscode", "__pycache__",
    "node_modules", "dist", "build", "target", "vendor",
    ".venv", "venv", "env", ".env", ".tox", ".pytest_cache",
    ".mypy_cache", ".eggs", "*.egg-info",
}

DEFAULT_IGNORE_FILES = {
    "*.pyc", "*.pyo", "*.pyd", "*.so", "*.dll", "*.exe",
    "*.min.js", "*.min.css", "*.bak", "*.swp", "*.tmp",
}


def should_ignore_path(path: Path, root: Path,
                       extra_ignore_dirs: Optional[set] = None,
                       extra_ignore_files: Optional[set] = None) -> bool:
    ignore_dirs = DEFAULT_IGNORE_DIRS.copy()
    ignore_files = DEFAULT_IGNORE_FILES.copy()
    if extra_ignore_dirs:
        ignore_dirs.update(extra_ignore_dirs)
    if extra_ignore_files:
        ignore_files.update(extra_ignore_files)

    try:
        rel_path = path.relative_to(root)
    except ValueError:
        rel_path = path

    for part in rel_path.parts[:-1]:
        if part in ignore_dirs or part.startswith("."):
            return True

    name = path.name
    for pattern in ignore_files:
        if pattern.startswith("*."):
            ext = pattern[1:]
            if name.endswith(ext):
                return True
        elif name == pattern:
            return True

    return False


def scan_project(root_path: str,
                 extra_ignore_dirs: Optional[list] = None,
                 extra_ignore_files: Optional[list] = None) -> List[Dict]:
    root = Path(root_path).resolve()

    if not root.exists():
        raise FileNotFoundError(f"路径不存在: {root_path}")
    if not root.is_dir():
        raise NotADirectoryError(f"路径不是目录: {root_path}")

    ext_ignore_dirs = set(extra_ignore_dirs) if extra_ignore_dirs else None
    ext_ignore_files = set(extra_ignore_files) if extra_ignore_files else None

    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        current_dir = Path(dirpath)

        dirnames[:] = [
            d for d in dirnames
            if not should_ignore_path(current_dir / d, root, ext_ignore_dirs, ext_ignore_files)
        ]

        for filename in filenames:
            file_path = current_dir / filename
            if should_ignore_path(file_path, root, ext_ignore_dirs, ext_ignore_files):
                continue

            ext = file_path.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            try:
                stat = file_path.stat()
                size = stat.st_size

                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                line_count = len(content.splitlines())

                if line_count == 0:
                    continue

                files.append({
                    "path": str(file_path),
                    "relative_path": str(file_path.relative_to(root)),
                    "filename": filename,
                    "language": SUPPORTED_EXTENSIONS[ext],
                    "extension": ext,
                    "size": size,
                    "lines": line_count,
                    "content": content,
                })
            except (PermissionError, OSError):
                continue

    return files
