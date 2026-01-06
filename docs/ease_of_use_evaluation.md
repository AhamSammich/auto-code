# Ease-of-Use Evaluation: auto-code

**Date:** 2026-01-05
**Evaluator:** Claude Code
**Codebase Size:** ~3,614 lines (docs + code)

## Executive Summary

**Overall Rating: 7.5/10** - Good usability with room for improvement

The project has made significant strides in usability with the recent CLI restructure. The subcommand pattern, worktree support, and comprehensive documentation provide a solid foundation. However, there are opportunities to improve discoverability, error messages, and onboarding.

---

## Detailed Analysis

### 1. CLI Ergonomics ⭐⭐⭐⭐⭐ (5/5)

**Strengths:**
- ✅ **Subcommand pattern** - Follows git/docker convention (`auto-code build`, `auto-code extend`)
- ✅ **Short aliases** - `-o`, `-p`, `-n` for common options
- ✅ **Sensible defaults** - Rich output, auto-continues sessions, detects providers
- ✅ **Help text quality** - Includes examples in epilogs
- ✅ **Environment variables** - Allows persistent preferences

**Recent Improvements (commit 581cca0):**
- Changed from `--mode build --spec file` → `build file`
- Added `-o` shorthand for `--output`
- Default output changed to `rich` for better UX

**Example:**
```bash
# Old (verbose)
auto-code --mode build --spec spec.txt --project-dir ./out

# New (ergonomic)
auto-code build spec.txt -o ./out
```

**Recommendation:** Consider adding bash completion for subcommands/options.

---

### 2. Documentation Quality ⭐⭐⭐⭐ (4/5)

**Strengths:**
- ✅ Comprehensive README with examples
- ✅ CLAUDE.md for AI assistant guidance
- ✅ Inline docstrings in code
- ✅ Table-based option reference
- ✅ Troubleshooting section

**Weaknesses:**
- ⚠️ **Missing quickstart video/GIF** - Long-running process benefits from visual demo
- ⚠️ **No migration guide** - Users on old CLI syntax need upgrade path
- ⚠️ **No FAQ section** - Common questions scattered throughout

**Recent Additions:**
- Worktree command documentation
- Environment variables table
- Updated all examples to new CLI syntax

**Recommendation:**
1. Add a "Migration from v1" section for users on old syntax
2. Create animated GIF showing `auto-code build` → feature_list.json → tests passing
3. Add FAQ section consolidating common issues

---

### 3. Installation Experience ⭐⭐⭐⭐ (4/5)

**Strengths:**
- ✅ Standard pip installation
- ✅ Optional extras (`[google]`, `[rich]`)
- ✅ Clear prerequisite documentation
- ✅ Skill installation via `auto-code install`

**Weaknesses:**
- ⚠️ **Not published to PyPI** - Requires source installation
- ⚠️ **ripgrep dependency undocumented for Claude provider** - Only mentioned for Google
- ⚠️ **No install verification command** - No `auto-code doctor` to check setup

**Process:**
```bash
# Current
pip install -e .                    # Assumes user has cloned repo
auto-code install                    # Install skills

# Ideal
pip install auto-code               # From PyPI
auto-code doctor                    # Verify setup
```

**Recommendation:**
1. Publish to PyPI for easier installation
2. Add `auto-code doctor` command to verify setup (auth, ripgrep, etc.)
3. Consolidate all dependencies in prerequisites section

---

### 4. Error Messages & Feedback ⭐⭐⭐ (3/5)

**Strengths:**
- ✅ Validation before execution (file exists, auth present)
- ✅ Explicit error messages for auth failures
- ✅ Helpful suggestions in errors

**Weaknesses:**
- ⚠️ **No progress indicators** - Long operations appear to hang
- ⚠️ **Generic subprocess errors** - `CalledProcessError` not user-friendly
- ⚠️ **No recovery suggestions** - Errors don't explain how to fix

**Example Issues:**

```python
# Current (cli.py:432)
except subprocess.CalledProcessError as e:
    print(f"Error: Command failed: {e.cmd}")
    sys.exit(1)

# Better
except subprocess.CalledProcessError as e:
    if "git worktree add" in str(e.cmd):
        print("Error: Failed to create git worktree")
        print("Possible causes:")
        print("  - Not in a git repository")
        print("  - Path already exists")
        print("  - Branch name collision")
        print(f"\nCommand: {e.cmd}")
    else:
        print(f"Error: {e}")
```

**Recommendation:**
1. Add progress spinners for long operations
2. Parse common errors and provide actionable fixes
3. Add `--verbose` flag for debug output

---

### 5. Discoverability ⭐⭐⭐ (3/5)

**Strengths:**
- ✅ `--help` at every level (main, subcommand)
- ✅ Examples in epilogs
- ✅ Intuitive command names

**Weaknesses:**
- ⚠️ **Worktree workflow unclear** - When/why to use it?
- ⚠️ **No guided setup** - First-time users don't know where to start
- ⚠️ **Hidden features** - MCP config, debug-log, env vars not prominent

**Discovery Path Analysis:**

| User Goal | Current Steps | Ideal Steps |
|-----------|---------------|-------------|
| "Build my first app" | 1. Read README<br>2. Find spec example<br>3. Write spec<br>4. Run command | 1. `auto-code init`<br>2. Edit generated spec<br>3. `auto-code build spec.txt` |
| "Try in isolation" | 1. Google "git worktree"<br>2. Manual setup<br>3. Copy files | 1. `auto-code worktree ../test` |
| "Configure MCP" | 1. Read README section<br>2. Create JSON<br>3. Add to command | 1. `auto-code config mcp add supabase` |

**Recommendation:**
1. Add `auto-code init` to generate example spec
2. Add `--dry-run` to show what will happen
3. Improve `auto-code --help` with workflow hints

---

### 6. Common Workflows ⭐⭐⭐⭐ (4/5)

**Strengths:**
- ✅ **Worktree command** - Huge improvement for experimentation
- ✅ **Auto-continue** - No manual session restarts
- ✅ **Resume support** - Ctrl+C and resume works
- ✅ **Multiple output formats** - JSON for automation

**Example Workflow (excellent):**
```bash
# Experiment workflow (new in this evaluation)
auto-code worktree ../experiment --run
# Creates isolated environment, installs deps, runs agent

# Production workflow
auto-code build spec.txt -n 5 --format rich
# Builds with progress bars, auto-continues
```

**Weaknesses:**
- ⚠️ **No diff preview** - Can't see what changed between sessions
- ⚠️ **No rollback** - If session goes wrong, manual git revert
- ⚠️ **No parallel sessions** - Can't run multiple in same repo

**Recommendation:**
1. Add `auto-code diff` to show changes
2. Add `auto-code rollback <session-id>`
3. Document worktree for parallel sessions

---

### 7. Onboarding ⭐⭐⭐ (3/5)

**First 5 Minutes Experience:**

```
New User: "I want to build an app with AI"
↓
Finds auto-code on GitHub
↓
Reads README (5 min)
↓
⚠️ Confused: "What's a spec? Where do I start?"
↓
Searches for examples in claude-quickstarts
↓
Writes basic spec
↓
❌ Error: "ANTHROPIC_API_KEY not set"
↓
⚠️ Confused: "Where do I get this?"
↓
Finds console.anthropic.com
↓
Sets API key
↓
Runs: auto-code build spec.txt
↓
⚠️ Confusion: "It's not doing anything..." (actually generating features)
↓
Waits 3 minutes
↓
✅ Success: Features appear, builds app
```

**Problems:**
1. 15+ minutes to first success
2. Multiple points of confusion
3. No guided path

**Ideal Flow:**

```
New User: "I want to build an app with AI"
↓
npm install -g auto-code  (or pip install auto-code)
↓
auto-code init
> "Let's get started! First, we need an API key..."
> "Visit console.anthropic.com and paste your key:"
> [saves to config]
> "Great! Now let's create your first spec..."
> [opens editor with template]
↓
auto-code build
> "Building your app... This takes 5-10 minutes for first session"
> "Session 1/∞: Generating feature list... [■■■■□□□□] 52%"
↓
✅ Success in 5 minutes
```

**Recommendation:**
1. Create `auto-code init` command
2. Add progress indicators
3. Save API key in config file
4. Include example specs in package

---

### 8. Error Recovery ⭐⭐⭐ (3/5)

**Strengths:**
- ✅ Cleanup on worktree failure
- ✅ Git commits preserve progress
- ✅ Can resume after Ctrl+C

**Weaknesses:**
- ⚠️ **No session list** - Can't see past sessions
- ⚠️ **No session cleanup** - Old sessions accumulate
- ⚠️ **Hard to debug failures** - Need to read debug log

**Missing Commands:**
```bash
auto-code sessions list        # Show all sessions
auto-code sessions clean       # Clean old sessions
auto-code sessions resume 3    # Resume specific session
auto-code sessions logs 3      # Show logs for session
```

**Recommendation:**
1. Add session management commands
2. Auto-clean sessions older than 7 days
3. Better failure messages with recovery steps

---

### 9. Testing & Reliability ⭐⭐⭐⭐ (4/5)

**Strengths:**
- ✅ Security tests exist (`test_security.py`)
- ✅ Linting with ruff
- ✅ Type checking with pyright
- ✅ Defense-in-depth security model

**Weaknesses:**
- ⚠️ **No CLI integration tests** - Commands not tested end-to-end
- ⚠️ **No worktree tests** - New module untested
- ⚠️ **No CI/CD** - Tests not run automatically

**Recommendation:**
1. Add pytest tests for CLI commands
2. Add tests for worktree.py functions
3. Set up GitHub Actions CI

---

### 10. Developer Experience ⭐⭐⭐⭐ (4/5)

**Strengths:**
- ✅ Clean code structure
- ✅ Good separation of concerns
- ✅ Comprehensive CLAUDE.md
- ✅ Type hints throughout

**Example - Well-structured code:**
```python
# cli.py - clear separation
def _add_worktree_arguments(parser):  # Configuration
def run_worktree_command(args):       # Orchestration
# worktree.py - business logic
def setup_worktree(...):              # Implementation
```

**Weaknesses:**
- ⚠️ **No CONTRIBUTING.md** - New contributors don't know how to help
- ⚠️ **No dev setup docs** - How to run from source?

**Recommendation:**
1. Add CONTRIBUTING.md with dev setup
2. Add pre-commit hooks
3. Add development installation instructions

---

## Priority Recommendations

### High Priority (implement soon)

1. **Add progress indicators** - Users think it's hung
   ```python
   # In agent.py
   with renderer.progress("Generating features..."):
       # long operation
   ```

2. **Publish to PyPI** - Easier installation
   ```bash
   pip install auto-code  # vs git clone + pip install -e .
   ```

3. **Add `auto-code init` command** - Onboarding
   ```bash
   auto-code init
   > Creates example spec
   > Checks auth
   > Runs first build
   ```

### Medium Priority (next iteration)

4. **Better error messages** - Parse and explain
5. **Add `auto-code doctor`** - Verify setup
6. **Migration guide** - For old CLI users
7. **Session management** - List/clean/resume

### Low Priority (future)

8. **Bash completion** - Tab complete commands
9. **Config file** - ~/.auto-code/config.json
10. **Animated demo** - Show it in action

---

## Competitive Analysis

### vs. Direct LLM Coding

| Feature | auto-code | Direct LLM | Winner |
|---------|-----------|------------|--------|
| Long sessions | ✅ Multi-session | ❌ Context limit | auto-code |
| Autonomy | ✅ Runs alone | ❌ Needs prompts | auto-code |
| Setup | ⚠️ Installation | ✅ Open browser | LLM |
| Cost | ⚠️ API costs | ⚠️ API costs | Tie |

### vs. GitHub Copilot

| Feature | auto-code | Copilot | Winner |
|---------|-----------|---------|--------|
| Complete apps | ✅ From spec | ❌ Code assist | auto-code |
| IDE integration | ❌ CLI only | ✅ Editor plugin | Copilot |
| Learning curve | ⚠️ Medium | ✅ Low | Copilot |

### vs. Devin/SWE-Agent

| Feature | auto-code | Devin/SWE | Winner |
|---------|-----------|-----------|--------|
| Open source | ✅ MIT | ❌ Closed | auto-code |
| Extensibility | ✅ MCP servers | ⚠️ Limited | auto-code |
| Polish | ⚠️ Good | ✅ Excellent | Devin |
| Cost | ⚠️ Pay-per-use | ❌ Expensive | auto-code |

---

## Conclusion

**auto-code is well-positioned but needs polish for mainstream adoption.**

**What works:**
- Solid CLI design (subcommands, options)
- Worktree support is excellent for experimentation
- Good documentation foundation
- Strong security model

**What needs work:**
- First-run experience (15 min → 5 min goal)
- Progress feedback (appears to hang)
- Error messages (technical → actionable)
- Discoverability (init command, examples)

**Target audiences:**
1. **Power users (current):** 8/10 - Works great
2. **Developers (potential):** 6/10 - Needs onboarding
3. **Non-technical (future):** 3/10 - Too complex

**Next steps:**
1. Implement high-priority recommendations
2. User testing with 5 new developers
3. Iterate on onboarding flow
4. Publish to PyPI

---

**Final Score: 7.5/10** - Good foundation, strong potential, needs UX refinement
