# Google ADK Built-in Tools Implementation Plan

## Overview

This document describes the implementation plan for adding robust built-in tools to the Google ADK provider, matching the functionality of Claude SDK's built-in tools: **Read**, **Write**, **Edit**, **Glob**, **Grep**, **Bash**, and **List**.

## Decision Log

### Questions & Answers

| Question | Answer |
|----------|--------|
| **Dependency on ripgrep**: Should we use Python stdlib, shell out to rg, or require ripgrep? | Require `ripgrep` as a dependency. The pip package installs the `rg` binary. |
| **Image file handling**: For Read, how should we handle images? | Return base64 encoded content with MIME type as data URI: `data:<mime>;base64,<content>` |
| **Edit tool behavior**: If `old_string` appears multiple times? | Require more context via `occurrence` parameter. Default (0) returns error listing all occurrences if multiple found. |
| **List tool**: Should we add it? | Yes, show all details: type (d/f/l), size (human readable), mtime, and name (like `ls -la`). |
| **Bash timeout**: What should the default be? | 2 minutes (120000ms), max 10 minutes (600000ms). |
| **Error handling**: Return string or raise exception? | Return error strings that the agent can reason about. |
| **Commit strategy**: All at once or after each tool? | Commit after each major tool. |
| **Integration testing**: Test complete Google provider flow? | Yes, will test with `GOOGLE_API_KEY` (already exported in shell). |
| **Documentation**: Update README? | Yes, document Google provider and its tools. |

---

## File Structure

```
src/autonomous_coding/
├── providers/
│   ├── tools/                    # NEW DIRECTORY
│   │   ├── __init__.py          # Tool factory exports
│   │   ├── base.py              # Path validation, utilities
│   │   ├── read.py              # Read file tool
│   │   ├── write.py             # Write file tool
│   │   ├── edit.py              # Edit file tool
│   │   ├── glob_tool.py         # Glob pattern matching (uses rg)
│   │   ├── grep.py              # Regex content search (uses rg)
│   │   ├── bash.py              # Bash execution with security
│   │   └── list.py              # Directory listing tool
│   └── google.py                 # MODIFY: Update _build_tools()
├── ...
docs/
└── google-adk-tools-implementation-plan.md  # THIS FILE
tests/
└── test_tools.py                 # NEW: Comprehensive tool tests
pyproject.toml                    # MODIFY: Add ripgrep dependency
README.md                         # MODIFY: Add Google provider docs
```

---

## Tool Specifications

### 1. Base Utilities (`base.py`)

**Purpose**: Common utilities for path validation and file handling.

**Functions**:
- `validate_path(file_path, project_dir)` -> `(is_valid, error_msg, resolved_path)`
- `is_binary_file(file_path)` -> `bool`
- `is_image_file(file_path)` -> `bool`
- `get_mime_type(file_path)` -> `str`
- `truncate_output(text, max_chars)` -> `str`
- `human_readable_size(bytes)` -> `str`

**Security**: All path operations validate that resolved paths are within `project_dir` to prevent path traversal attacks.

---

### 2. Read Tool (`read.py`)

**Signature**:
```python
def read(file_path: str, offset: int = 0, limit: int = 2000) -> str
```

**Parameters**:
- `file_path`: Absolute path to the file to read
- `offset`: Line number to start reading from (0-based)
- `limit`: Maximum number of lines to read (default 2000)

**Returns**:
- Text files: Contents with line numbers (cat -n format)
- Images: `data:<mime>;base64,<encoded_content>`
- Other binary: `"Error: Binary file - cannot display contents"`

**Errors**:
- `"Error: File not found: <path>"`
- `"Error: Access denied - path outside project directory"`
- `"Error: Permission denied: <path>"`

**Implementation Notes**:
- Truncate lines > 2000 characters with `[truncated]` indicator
- Handle encoding errors gracefully (try utf-8, then latin-1)
- Use `mimetypes.guess_type()` for MIME detection

---

### 3. Write Tool (`write.py`)

**Signature**:
```python
def write(file_path: str, content: str) -> str
```

**Parameters**:
- `file_path`: Absolute path to the file to write
- `content`: Content to write to the file

**Returns**:
- `"Successfully wrote <N> bytes to <path>"`

**Errors**:
- `"Error: Access denied - path outside project directory"`
- `"Error: Permission denied: <path>"`
- `"Error: Failed to create directory: <path>"`

**Implementation Notes**:
- Create parent directories with `mkdir -p` equivalent
- Write with UTF-8 encoding
- Return byte count for confirmation

---

### 4. Edit Tool (`edit.py`)

**Signature**:
```python
def edit(file_path: str, old_string: str, new_string: str, occurrence: int = 0) -> str
```

**Parameters**:
- `file_path`: Absolute path to the file to edit
- `old_string`: Exact string to find (must match exactly, including whitespace)
- `new_string`: String to replace it with
- `occurrence`: Which occurrence to replace (1-based). 0 = auto-detect.

**Returns**:
- `"Successfully replaced text at line <N> in <path>"`

**Errors**:
- `"Error: Access denied - path outside project directory"`
- `"Error: File not found: <path>"`
- `"Error: String not found in file"`
- `"Error: Found <N> occurrences at lines [<list>]. Please specify 'occurrence' parameter (1-<N>) to indicate which one to replace."`
- `"Error: Occurrence <N> requested but only <M> occurrences found"`

**Implementation Notes**:
- Find all occurrences with line numbers before replacing
- If `occurrence=0` and multiple found, return helpful error with context
- Show surrounding context in error to help identify correct occurrence

---

### 5. List Tool (`list.py`)

**Signature**:
```python
def list_directory(path: str = "", pattern: str = "") -> str
```

**Parameters**:
- `path`: Directory path to list (defaults to project directory)
- `pattern`: Optional glob pattern to filter results

**Returns**:
```
d    4.0K  2024-12-31 10:30  src/
f    1.2K  2024-12-31 09:15  README.md
f  156.0B  2024-12-30 14:22  .gitignore
l     24B  2024-12-30 12:00  link -> target
```

**Errors**:
- `"Error: Access denied - path outside project directory"`
- `"Error: Directory not found: <path>"`
- `"Error: Not a directory: <path>"`

**Implementation Notes**:
- Type indicators: `d`=directory, `f`=file, `l`=symlink
- Human-readable sizes (B, K, M, G)
- Sort: directories first, then files, alphabetically

---

### 6. Glob Tool (`glob_tool.py`)

**Signature**:
```python
def glob(pattern: str, path: str = "") -> str
```

**Parameters**:
- `pattern`: Glob pattern (e.g., `"**/*.py"`, `"src/**/*.ts"`)
- `path`: Directory to search in (defaults to project directory)

**Returns**:
- Newline-separated list of matching file paths, sorted by modification time
- `"No files found matching pattern: <pattern>"` if no matches

**Errors**:
- `"Error: Access denied - path outside project directory"`
- `"Error: Directory not found: <path>"`
- `"Error: ripgrep (rg) not found. Install with: pip install ripgrep"`

**Implementation Notes**:
- Use `rg --files -g "<pattern>"` for glob matching
- Sort by mtime (most recently modified first)
- Respects `.gitignore` patterns (rg default behavior)

---

### 7. Grep Tool (`grep.py`)

**Signature**:
```python
def grep(pattern: str, path: str = "", include: str = "") -> str
```

**Parameters**:
- `pattern`: Regex pattern to search for
- `path`: Directory to search in (defaults to project directory)
- `include`: File pattern filter (e.g., `"*.py"`, `"*.{ts,tsx}"`)

**Returns**:
- Matches in format: `"<file>:<line_number>: <matching_line>"`
- Sorted by file modification time
- `"No matches found for pattern: <pattern>"` if no matches

**Errors**:
- `"Error: Access denied - path outside project directory"`
- `"Error: Invalid regex pattern: <error>"`
- `"Error: ripgrep (rg) not found. Install with: pip install ripgrep"`

**Implementation Notes**:
- Use `rg "<pattern>" --line-number` for search
- Add `-g "<include>"` if include pattern specified
- Limit results to first 100 matches to prevent overwhelming output

---

### 8. Bash Tool (`bash.py`)

**Signature**:
```python
def bash(command: str, timeout: int = 120000, workdir: str = "") -> str
```

**Parameters**:
- `command`: Shell command to execute
- `timeout`: Timeout in milliseconds (default 120000, max 600000)
- `workdir`: Working directory (defaults to project directory)

**Returns**:
- Command output (stdout + stderr combined)
- Truncated to 30000 characters if longer

**Errors**:
- `"Error: Command blocked by security policy: <reason>"`
- `"Error: Command timed out after <N> seconds"`
- `"Error: Access denied - workdir outside project directory"`
- `"Error: Command failed with exit code <N>: <stderr>"`

**Implementation Notes**:
- **CRITICAL**: Run through security validation from `security.py` before execution
- Use `asyncio.subprocess` for async execution with timeout
- Combine stdout and stderr
- Cap timeout at 600000ms (10 minutes)
- Truncate output > 30000 chars

---

## Implementation Order

| Step | Files | Commit Message | Est. Lines |
|------|-------|----------------|------------|
| 1 | `docs/`, this plan | `docs: add Google ADK tools implementation plan` | ~400 |
| 2 | `providers/tools/base.py` | `feat(tools): add base utilities for path validation` | ~80 |
| 3 | `providers/tools/read.py` | `feat(tools): add Read file tool for Google ADK` | ~120 |
| 4 | `providers/tools/write.py` | `feat(tools): add Write file tool for Google ADK` | ~70 |
| 5 | `providers/tools/edit.py` | `feat(tools): add Edit file tool for Google ADK` | ~100 |
| 6 | `providers/tools/list.py` | `feat(tools): add List directory tool for Google ADK` | ~90 |
| 7 | `providers/tools/glob_tool.py` | `feat(tools): add Glob pattern matching tool for Google ADK` | ~80 |
| 8 | `providers/tools/grep.py` | `feat(tools): add Grep content search tool for Google ADK` | ~90 |
| 9 | `providers/tools/bash.py` | `feat(tools): add Bash execution tool for Google ADK` | ~130 |
| 10 | `providers/tools/__init__.py` | `feat(tools): add tool factory and exports` | ~50 |
| 11 | `providers/google.py` | `feat(providers): integrate built-in tools into Google provider` | ~60 changes |
| 12 | `pyproject.toml` | `build: add ripgrep dependency for Google provider` | ~5 changes |
| 13 | `tests/test_tools.py` | `test(tools): add comprehensive tests for Google ADK tools` | ~350 |
| 14 | Integration test | (manual test with GOOGLE_API_KEY) | - |
| 15 | `README.md` | `docs: add Google provider documentation` | ~80 changes |

**Total**: ~1700 new lines

---

## Testing Plan

### Unit Tests (`tests/test_tools.py`)

```python
class TestPathValidation:
    def test_valid_path_within_project(self): ...
    def test_reject_path_outside_project(self): ...
    def test_reject_path_traversal_attack(self): ...
    def test_reject_symlink_escape(self): ...

class TestReadTool:
    def test_read_text_file(self): ...
    def test_read_with_offset_and_limit(self): ...
    def test_read_image_returns_base64_with_mime(self): ...
    def test_read_binary_returns_error(self): ...
    def test_read_nonexistent_file(self): ...
    def test_read_truncates_long_lines(self): ...
    def test_read_outside_project_rejected(self): ...

class TestWriteTool:
    def test_write_new_file(self): ...
    def test_write_creates_parent_directories(self): ...
    def test_write_overwrites_existing(self): ...
    def test_write_outside_project_rejected(self): ...
    def test_write_returns_byte_count(self): ...

class TestEditTool:
    def test_edit_single_occurrence(self): ...
    def test_edit_multiple_occurrences_returns_error(self): ...
    def test_edit_with_occurrence_specified(self): ...
    def test_edit_string_not_found(self): ...
    def test_edit_preserves_rest_of_file(self): ...
    def test_edit_outside_project_rejected(self): ...

class TestListTool:
    def test_list_directory_contents(self): ...
    def test_list_with_pattern_filter(self): ...
    def test_list_shows_types_sizes_dates(self): ...
    def test_list_directories_first(self): ...
    def test_list_outside_project_rejected(self): ...

class TestGlobTool:
    def test_glob_finds_matching_files(self): ...
    def test_glob_respects_gitignore(self): ...
    def test_glob_no_matches(self): ...
    def test_glob_sorted_by_mtime(self): ...

class TestGrepTool:
    def test_grep_finds_matches(self): ...
    def test_grep_with_include_filter(self): ...
    def test_grep_invalid_regex_returns_error(self): ...
    def test_grep_sorted_by_mtime(self): ...

class TestBashTool:
    def test_bash_allowed_command_succeeds(self): ...
    def test_bash_blocked_command_returns_error(self): ...
    def test_bash_timeout_returns_error(self): ...
    def test_bash_captures_stdout_and_stderr(self): ...
    def test_bash_truncates_long_output(self): ...
    def test_bash_respects_workdir(self): ...
```

### Integration Test

After implementation, test the complete flow:

```bash
# Set GOOGLE_API_KEY (already exported)
auto-code --extend ./features_spec.txt --provider google
```

Verify:
1. Provider initializes correctly
2. Tools are available to the agent
3. Agent can read/write files
4. Agent can execute allowed bash commands
5. Security validation blocks dangerous commands

---

## Security Considerations

1. **Path Validation**: All file operations validate paths are within project directory
2. **Path Traversal Prevention**: Reject paths containing `..` that escape project dir
3. **Symlink Handling**: Resolve symlinks and verify final path is within project
4. **Bash Security**: Reuse existing allowlist validation from `security.py`
5. **Output Limits**: Truncate long outputs to prevent memory issues
6. **Timeout Enforcement**: Hard limit of 10 minutes for bash commands

---

## Success Criteria

1. All 7 tools implemented and tested
2. All unit tests passing
3. Integration test successful with real Google API
4. Security validation working correctly
5. README updated with provider documentation
6. Clean commit history with one commit per major component
