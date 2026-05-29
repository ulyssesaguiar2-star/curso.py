# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Python learning repository (curso = "course" in Portuguese). It contains standalone scripts written as exercises, with no build system, package manager, or test framework.

## Running Scripts

```bash
python3 "curso python.py"
python3 calculadora.py
python3 cursopython/Untitled-1.py
```

No installation step is required. `pandas` is an optional dependency in `curso python.py` — the code falls back to plain Python lists if it is not installed.

## Code Structure

- **`curso python.py`** — Person registration system. Three public functions:
  - `gerar_id(tabela)` — generates the next integer ID from a DataFrame or list-of-dicts
  - `cadastrar_pessoa(tabela)` — interactive prompt loop that validates name/age/email and appends a new record
  - `salvar_tabela(tabela)` — persists the table to `tabela.csv` / `tabela.json` (CSV+JSON for DataFrames, JSON-only for lists)
  - Both pandas DataFrames and plain `list[dict]` are accepted everywhere; pandas is imported lazily via `importlib`.

- **`calculadora.py`** (root) and **`cursopython/calculadora.py`** (duplicate) — Four arithmetic functions (`soma`, `subtrai`, `multiplica`, `divide`) plus an interactive `calculadora()` menu. **Known bug:** `calculadora()` is indented inside `divide()`, so it is unreachable at module level.

- **`cursopython/Untitled-1.py`** — Single-line greeting script. **Known bug:** leading whitespace on the `input()` line causes an `IndentationError`.

## Known Issues to Be Aware Of

- `calculadora.py:12` — `def calculadora():` is nested inside `divide()` due to missing dedent; it should be at module level.
- `curso python.py:138` — `tabela.append(novo_dado)` is called twice in the bare-except branch (lines 137–138), duplicating the record on append failure.
- `cursopython/Untitled-1.py:1` — spurious leading space causes `IndentationError` at runtime.
