"""agent_ingestion — trigger and repo ingestion.

`from agent_ingestion import collect_py_files, parse_event` is the
entry point: collect what to scan locally, or parse a GitHub
webhook into a ScanRequest and clone the repo in production.
"""

from .clone import clone_repo, workspace
from .diff import changed_files, changed_py_files
from .git_history import git_blame_line, git_log
from .parsers import ScanRequest, parse_event, verify_signature
from .walker import SKIP_DIRS, collect_py_files, read_file, repo_summary

__all__ = [
    "collect_py_files",
    "read_file",
    "repo_summary",
    "SKIP_DIRS",
    "git_log",
    "git_blame_line",
    "changed_files",
    "changed_py_files",
    "ScanRequest",
    "parse_event",
    "verify_signature",
    "clone_repo",
    "workspace",
]
