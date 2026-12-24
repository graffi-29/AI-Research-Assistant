from pathlib import Path
import re
root = Path(r"e:\Python\AI-Research-Assistant\backend")
maxlen = 88
fixed = []
for p in root.rglob('*.py'):
    if 'venv' in p.parts:
        continue
    s = p.read_text(encoding='utf-8')
    orig = s
    # ensure trailing newline
    if not s.endswith('\n'):
        s = s + '\n'
    # collapse 3+ blank lines to 2
    s = re.sub(r'\n{3,}', '\n\n', s)
    # ensure at least two blank lines before top-level defs/classes
    # insert an extra blank line where only one exists
    s = re.sub(r'(?m)(?<!\n\n)\n(?=^(?:def |class |async def ))', '\n\n', s)

    lines = s.splitlines(keepends=True)
    new_lines = []
    for line in lines:
        if len(line) <= maxlen:
            new_lines.append(line)
            continue
        # try to match simple assignment to a quoted string
        m = re.match(r'^(\s*[\w\.]+\s*=\s*)(["\'])(.*)\2(\s*(#.*)?)\s*$', line)
        if not m:
            new_lines.append(line)
            continue
        prefix = m.group(1)
        quote = m.group(2)
        content = m.group(3)
        comment = m.group(4) or ''
        # skip f-strings, raw or bytes prefixes
        if prefix.strip().startswith('f') or line.lstrip().startswith(('f"','f\'','F"','F\'')):
            new_lines.append(line)
            continue
        # skip if content has braces or backslashes which may indicate formatting
        if '{' in content or '}' in content or '\\' in content:
            new_lines.append(line)
            continue
        # split content into chunks <= 80
        chunk_size = 80
        chunks = [content[i:i+chunk_size] for i in range(0, len(content), chunk_size)]
        # build parentheses with implicit concatenation
        parts = []
        parts.append(prefix + '(\n')
        indent = ' ' * (len(prefix))
        for c in chunks:
            # escape the quote if present in chunk
            c_escaped = c.replace(quote, '\\' + quote)
            parts.append(f"{indent}{quote}{c_escaped}{quote}\n")
        parts.append(')'+comment+'\n')
        new_lines.extend(parts)
        fixed.append(str(p))
    s2 = ''.join(new_lines)
    if s2 != orig:
        p.write_text(s2, encoding='utf-8')

# dedupe fixed
fixed = sorted(set(fixed))
print('Files auto-wrapped:', len(fixed))
for f in fixed:
    print(f)

# create a basic pytest smoke test
tests_dir = Path(r'e:\Python\AI-Research-Assistant\tests')
tests_dir.mkdir(exist_ok=True)
test_file = tests_dir / 'test_smoke_imports.py'
content = """import sys
import importlib
import pytest

sys.path.insert(0, r"e:\\Python\\AI-Research-Assistant")

MODULES = [
    'backend.main',
    'backend.database',
    'backend.rag.groq_client',
    'backend.rag.indexer',
]


def test_imports():
    for name in MODULES:
        try:
            importlib.import_module(name)
        except Exception as e:
            pytest.fail(f"Failed to import {name}: {e}")
"""
test_file.write_text(content, encoding='utf-8')
print('Wrote test:', test_file)
