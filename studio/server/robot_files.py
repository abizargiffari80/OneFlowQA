"""Layanan baca/tulis file .robot untuk studio OneFlow (tahap 1).

Aturan (dari SPEC.md v1.2):
  - Parsing murni robot.api.parsing; tanpa format buatan sendiri.
  - Layer simpan memelihara EOL + BOM asli (model.save() di Windows menulis
    CRLF dan menghilangkan BOM - terverifikasi tahap 0.5).
  - Komentar dipertahankan; blok IF/FOR/TRY tampil verbatim (read-only di tahap 1).
  - Operasi step (tambah/hapus/pindah/update) hanya untuk step keyword;
    blok kode tidak diubah.
"""
from __future__ import annotations

import os
import re
import json
import shutil
from pathlib import Path

from robot.api import get_model
from robot.api.parsing import (
    Comment,
    EmptyLine,
    For,
    If,
    KeywordCall,
    LibraryImport,
    ResourceImport,
    Try,
    While,
    Token,
)

import kartu

import hashlib

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
BOM = b"\xef\xbb\xbf"


def data_root() -> Path:
    root = os.environ.get("ONEFLOW_DATA_ROOT")
    return Path(root).resolve() if root else DEFAULT_ROOT


def tests_dir() -> Path:
    return data_root() / "tests"


def _tests_root_for(rel_id: str) -> Path:
    """Folder tests/ yang benar untuk id: repo untuk project internal,
    folder project eksternal bila project terdaftar."""
    rel = (rel_id or "").replace("\\", "/").strip("/")
    first = rel.split("/")[0]
    ext = read_studio().get("external") or {}
    if first in ext and ext[first]:
        return (Path(ext[first]).resolve() / "tests").resolve()
    return tests_dir().resolve()


def _safe_path(rel_id: str) -> Path:
    """Terima id berupa path relatif posix di bawah tests/; tolak keluar root."""
    rel = rel_id.replace("\\", "/").strip("/")
    root = _tests_root_for(rel_id)
    target = (root / rel).resolve()
    if root not in target.parents and target != root:
        raise ValueError(f"Path di luar tests/: {rel_id}")
    if not target.exists() or target.suffix != ".robot":
        raise FileNotFoundError(f"File tidak ditemukan: {rel_id}")
    return target


def list_tests() -> list[dict]:
    items = []
    for path in sorted(tests_dir().rglob("*.robot")):
        rel = path.relative_to(tests_dir()).as_posix()
        # sembunyikan file internal: __init__, nama berawalan "_", dan folder probe/
        if path.name == "__init__.robot" or path.name.startswith("_") or rel.startswith("probe/"):
            continue
        items.append({"id": rel, "name": path.stem, "size": path.stat().st_size})
    return items


def _statement_lines(node) -> list[str]:
    """Rekonstruksi baris verbatim dari token sebuah node (untuk blok kode)."""
    lines: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            lines.append("    ".join(current).rstrip())
            current.clear()

    def walk_tokens(n) -> None:
        for tok in getattr(n, "tokens", []):
            if tok.type == Token.EOL:
                flush()
            elif tok.type in (Token.SEPARATOR,):
                current.append(" ")
            elif tok.type == Token.CONTINUATION:
                current.append("...")
            elif tok.value:
                current.append(str(tok.value))

    def walk(n) -> None:
        walk_tokens(n)
        for child in getattr(n, "body", []) or []:
            walk(child)
        orelse = getattr(n, "orelse", None)
        if orelse:
            if isinstance(orelse, list):
                for child in orelse:
                    walk(child)
            else:
                walk(orelse)
        finally_body = getattr(n, "finally_body", None)
        if finally_body:
            for child in finally_body or []:
                walk(child)

    walk(node)
    flush()
    return lines


def _trailing_comment(row) -> str:
    for tok in row.tokens:
        if tok.type == Token.COMMENT:
            return tok.value
    return ""


def _step_from_row(row) -> dict:
    return {
        "kind": "keyword",
        "assign": [t.value[:-1] if t.value.endswith("=") else t.value for t in row.get_tokens(Token.ASSIGN)],
        "keyword": row.keyword,
        "args": [a.value for a in row.get_tokens(Token.ARGUMENT)],
        "comment": _trailing_comment(row),
        "lineno": row.lineno,
    }


def _steps_from_body(body) -> list[dict]:
    steps: list[dict] = []
    for node in body:
        if isinstance(node, KeywordCall):
            steps.append(_step_from_row(node))
        elif isinstance(node, Comment):
            steps.append({
                "kind": "comment",
                "text": " ".join(
                    t.value for t in node.tokens if t.type == Token.COMMENT
                ).strip(),
                "lineno": node.lineno,
            })
        elif isinstance(node, (For, If, Try, While)):
            kind = type(node).__name__.lower()
            steps.append({
                "kind": "code",
                "block": kind,
                "lines": _statement_lines(node),
                "lineno": node.lineno,
            })
        else:
            steps.append({
                "kind": "code",
                "block": "other",
                "lines": _statement_lines(node),
                "lineno": getattr(node, "lineno", 0),
            })
    return steps


def build_model(path: Path) -> dict:
    model = get_model(str(path))
    imports = []
    suite_doc = ""
    for section in model.sections:
        if type(section).__name__ != "SettingSection":
            continue
        for node in section.body:
            if type(node).__name__ == "LibraryImport":
                imports.append({
                    "type": "Library",
                    "name": node.name,
                    "args": [a.value for a in node.get_tokens(Token.ARGUMENT)],
                })
            elif type(node).__name__ == "ResourceImport":
                imports.append({"type": "Resource", "name": node.name, "args": []})
            elif type(node).__name__ == "Documentation":
                suite_doc = node.value

    def test_dict(node) -> dict:
        doc = ""
        tags: list[str] = []
        for child in node.body:
            if type(child).__name__ == "Documentation":
                doc = child.value
            elif type(child).__name__ == "Tags":
                tags = [t.value for t in child.get_tokens(Token.ARGUMENT)]
        return {
            "name": node.name,
            "documentation": doc,
            "tags": tags,
            "steps": _steps_from_body(node.body),
        }

    tests: list[dict] = []
    keywords: list[dict] = []
    for section in model.sections:
        name = type(section).__name__
        if name == "TestCaseSection":
            tests.extend(test_dict(n) for n in section.body if type(n).__name__ == "TestCase")
        elif name == "KeywordSection":
            keywords.extend(test_dict(n) for n in section.body if type(n).__name__ == "Keyword")

    return {
        "suite_documentation": suite_doc,
        "imports": imports,
        "tests": tests,
        "keywords": keywords,
    }


def load_test(rel_id: str) -> dict:
    path = _safe_path(rel_id)
    return {
        "id": rel_id,
        "text": path.read_text(encoding="utf-8-sig"),
        "model": build_model(path),
    }


def _syntax_errors(model) -> list[str]:
    """Kumpulkan node Error dari AST (cara validasi RF: parser menelan error
    sintaks menjadi statement Error, bukan exception)."""
    errors: list[str] = []

    def walk(node) -> None:
        if type(node).__name__ == "Error":
            errors.append(str(getattr(node, "error", "syntax error")))
        for child in getattr(node, "body", []) or []:
            walk(child)
        for child in getattr(node, "sections", []) or []:
            walk(child)
        for child in getattr(node, "orelse", []) or []:
            walk(child)

    walk(model)
    return errors


def save_text(rel_id: str, text: str) -> dict:
    """Simpan teks baru (tab Code). Validasi parse dulu; gagal = 422 + lokasi."""
    path = _safe_path(rel_id)
    original = path.read_bytes()
    tmp = path.with_suffix(".validate.tmp")
    tmp.write_text(text, encoding="utf-8", newline="")  # pertahankan EOL apa adanya
    try:
        model = get_model(str(tmp))
        errors = _syntax_errors(model)
        if errors:
            tmp.unlink(missing_ok=True)
            raise ValueError("File .robot tidak valid: " + " | ".join(errors[:5]))
    except ValueError:
        raise
    except Exception as err:  # kegagalan teknis lain
        tmp.unlink(missing_ok=True)
        raise ValueError(f"File .robot tidak valid: {err}") from err
    # Layer simpan: EOL + BOM meniru file asli.
    eol = b"\r\n" if b"\r\n" in original else b"\n"
    data = text.replace("\r\n", "\n").replace("\n", eol.decode()).encode("utf-8")
    if original.startswith(BOM):
        data = BOM + data
    tmp.unlink(missing_ok=True)
    path.write_bytes(data)
    return {"id": rel_id, "saved": True, "bytes": len(data)}


def _find_test(model, test_name: str):
    for section in model.sections:
        if type(section).__name__ == "TestCaseSection":
            for node in section.body:
                if type(node).__name__ == "TestCase" and node.name == test_name:
                    return node
    raise ValueError(f"Test tidak ditemukan: {test_name}")


def _make_row(keyword: str, args: list[str], comment: str = "", assign: list[str] | None = None) -> KeywordCall:
    # PENTING: baris dalam body test WAJIB diawali separator (indentasi) -
    # tanpa ini baris mulai di kolom 0, dedent, dan keluar dari test.
    tokens: list[Token] = [Token(Token.SEPARATOR, "    ")]
    for var in assign or []:
        # Token ASSIGN di RF ditulis dengan '=' (konvensi assignment).
        tokens.append(Token(Token.ASSIGN, var if var.endswith("=") else var + "="))
        tokens.append(Token(Token.SEPARATOR, "    "))
    tokens.append(Token(Token.KEYWORD, keyword))
    for arg in args:
        tokens.append(Token(Token.SEPARATOR, "    "))
        tokens.append(Token(Token.ARGUMENT, arg))
    if comment:
        tokens.append(Token(Token.SEPARATOR, "    "))
        tokens.append(Token(Token.COMMENT, comment))
    tokens.append(Token(Token.EOL, "\n"))
    return KeywordCall(tokens)


def _save_model(rel_id: str, model, original: bytes) -> dict:
    path = _safe_path(rel_id)
    tmp = path.with_suffix(".save.tmp")
    model.save(str(tmp))
    data = tmp.read_bytes().replace(b"\r\n", b"\n")
    eol = b"\r\n" if b"\r\n" in original else b"\n"
    data = data.replace(b"\n", eol)
    if original.startswith(BOM) and not data.startswith(BOM):
        data = BOM + data
    tmp.unlink(missing_ok=True)
    path.write_bytes(data)
    return {"id": rel_id, "saved": True}


def op_move_step(rel_id: str, test_name: str, from_index: int, to_index: int) -> dict:
    """Pindah step keyword dalam satu test (indeks di antara step keyword saja)."""
    path = _safe_path(rel_id)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    kw_rows = [i for i, n in enumerate(test.body) if isinstance(n, KeywordCall)]
    if not (0 <= from_index < len(kw_rows)) or not (0 <= to_index < len(kw_rows)):
        raise ValueError("Indeks step di luar jangkauan")
    src, dst = kw_rows[from_index], kw_rows[to_index]
    row = test.body.pop(src)
    test.body.insert(dst, row)
    return _save_model(rel_id, model, original)


def op_add_step(rel_id: str, test_name: str, after_index: int, keyword: str, args: list[str], comment: str = "", assign: list[str] | None = None) -> dict:
    path = _safe_path(rel_id)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    kw_rows = [i for i, n in enumerate(test.body) if isinstance(n, KeywordCall)]
    if after_index == -1:
        insert_at = kw_rows[-1] + 1 if kw_rows else len(test.body)
    else:
        if not (0 <= after_index < len(kw_rows)):
            raise ValueError("Indeks step di luar jangkauan")
        insert_at = kw_rows[after_index] + 1
    test.body.insert(insert_at, _make_row(keyword, args, comment, assign))
    return _save_model(rel_id, model, original)


def op_delete_step(rel_id: str, test_name: str, step_index: int) -> dict:
    path = _safe_path(rel_id)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    kw_rows = [i for i, n in enumerate(test.body) if isinstance(n, KeywordCall)]
    if not (0 <= step_index < len(kw_rows)):
        raise ValueError("Indeks step di luar jangkauan")
    test.body.pop(kw_rows[step_index])
    return _save_model(rel_id, model, original)


def op_update_step(rel_id: str, test_name: str, step_index: int, keyword: str, args: list[str], comment: str = "", assign: list[str] | None = None) -> dict:
    path = _safe_path(rel_id)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    kw_rows = [i for i, n in enumerate(test.body) if isinstance(n, KeywordCall)]
    if not (0 <= step_index < len(kw_rows)):
        raise ValueError("Indeks step di luar jangkauan")
    test.body[kw_rows[step_index]] = _make_row(keyword, args, comment, assign)
    return _save_model(rel_id, model, original)


def keywords_catalog(rel_id: str) -> list[dict]:
    """Katalog keyword via Libdoc untuk library yang diimpor file + BuiltIn."""
    from robot.libdoc import LibraryDocumentation

    path = _safe_path(rel_id)
    names = ["BuiltIn", "Collections", "String"]
    model = get_model(str(path))
    for section in model.sections:
        if type(section).__name__ != "SettingSection":
            continue
        for node in section.body:
            if type(node).__name__ == "LibraryImport" and node.name not in names:
                names.append(node.name)
    catalog: list[dict] = []
    for lib_name in names:
        try:
            lib = LibraryDocumentation(lib_name)
        except Exception as err:
            catalog.append({"library": lib_name, "error": str(err)[:200], "keywords": []})
            continue
        kws = []
        for kw in lib.keywords:
            kws.append({
                "name": kw.name,
                "doc": (kw.doc or "").split("\n")[0][:160],
                "args": [str(a) for a in kw.args],
            })
        catalog.append({"library": lib_name, "keywords": kws})
    return catalog


# ===========================================================================
# Tahap 1.5: kartu (items) - blok baris berpenanda `# kartu: <template>`
# ===========================================================================

def _file_hash(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_hash(rel_id: str) -> str:
    return _file_hash(_safe_path(rel_id))


def _raw_lines_of(node, file_lines: list[str]) -> list[str]:
    start = node.lineno - 1
    span = max(sum(1 for t in node.tokens if t.type == Token.EOL), 1)
    return file_lines[start : start + span]


def _card_group_terminal(template_id: str, line: str) -> bool:
    """True bila `line` adalah baris TERAKHIR blok kartu template ini.
    Tahan terhadap prefix assignment (mis. ${token}=    Login Ke API ...)."""
    cells = [c.strip() for c in re.split(r"\s{2,}", line.strip()) if c.strip()]
    if not cells:
        return False
    core = cells[1:] if (cells[0].startswith("${") and cells[0].endswith("=")) else cells
    key = core[0] if core else ""
    if template_id == "login-api":
        return key == kartu.LINE_KEYWORD["login-api"]
    if template_id == "kirim-data":
        return key == kartu.LINE_KEYWORD["kirim-data"]
    if template_id == "cek-database":
        return key == "Cek Nilai Di Database"
    if template_id == "buka-halaman":
        return key == "New Page"
    if template_id == "cek-hasil":
        return key == "Should Be Equal"
    if template_id == "keyword":
        return True
    if template_id == "api-request":
        # Blok "Kirim permintaan API" ditutup oleh baris konfigurasi `# draf:`
        # yang selalu ditulis paling akhir (agar parse-balik lossless).
        return line.strip().startswith(kartu.DRAF_PREFIX)
    return False


def _test_groups(model, test, file_lines: list[str]) -> list[dict]:
    """Kelompokkan node body test menjadi items: card / row / comment / code."""
    groups: list[dict] = []
    card: dict | None = None
    for node in test.body:
        raw = _raw_lines_of(node, file_lines)
        first = raw[0] if raw else ""
        stripped = first.strip()
        if isinstance(node, Comment) and stripped.startswith(kartu.MARKER):
            if card is not None:
                groups.append(card)
            card = {
                "kind": "card",
                "template": stripped[len(kartu.MARKER) :].strip(),
                "nodes": [node],
                "lines": [],
                "disabled": False,
            }
            continue
        if card is not None:
            if type(node).__name__ == "EmptyLine":
                # batas blok kartu: baris kosong menutup kartu
                groups.append(card)
                card = None
                continue
            card["nodes"].append(node)
            is_dis = stripped.startswith(kartu.NONAKTIF_PREFIX)
            clean = stripped[len(kartu.NONAKTIF_PREFIX) :] if is_dis else stripped
            if is_dis:
                card["disabled"] = True
            card["lines"].append(clean)
            if _card_group_terminal(card["template"], clean):
                groups.append(card)
                card = None
            continue
        if card is None:
            if type(node).__name__ in ("Documentation", "EmptyLine"):
                continue  # dokumentasi & baris kosong bukan kartu/step
            if isinstance(node, KeywordCall):
                groups.append({
                    "kind": "row",
                    "nodes": [node],
                    "lines": raw,
                    "template": None,
                    "keyword": node.keyword,
                    "args": [a.value for a in node.get_tokens(Token.ARGUMENT)],
                    "assign": [t.value[:-1] if t.value.endswith("=") else t.value for t in node.get_tokens(Token.ASSIGN)],
                    "comment": _trailing_comment(node),
                })
            elif isinstance(node, Comment):
                groups.append({"kind": "comment", "nodes": [node], "lines": raw, "template": None})
            else:
                groups.append({"kind": "code", "nodes": [node], "lines": raw, "template": None})
    if card is not None:
        groups.append(card)
    pos = 0
    for g in groups:
        pos += 1
        g["no"] = pos
    return groups


_LIBDOC_CACHE: dict = {}


def _libdoc_map(extra: list[str] | None = None) -> dict[str, dict]:
    """Peta nama-keyword(lower) -> {args, vararg, doc} dari library umum + extras (best-effort)."""
    from robot.libdoc import LibraryDocumentation

    key = tuple(extra or [])
    cached = _LIBDOC_CACHE.get(key)
    if cached is not None:
        return cached
    hasil: dict[str, dict] = {}
    sources = ["BuiltIn", "Collections", "String", "OperatingSystem", "DateTime", "Process"]
    sources += list(extra or [])
    for nama in sources:
        try:
            lib = LibraryDocumentation(nama)
        except Exception:
            continue
        for kw in lib.keywords:
            args: list[str] = []
            vararg = False
            for a in kw.args:
                kind = str(getattr(a, "kind", ""))
                nm = str(getattr(a, "name", "") or "").strip()
                if "VAR_" in kind:
                    vararg = vararg or kind == "VAR_POSITIONAL"
                    args.append("Nilai")
                else:
                    args.append(nm)
            hasil.setdefault(
                kw.name.lower(),
                {"args": args, "vararg": vararg, "doc": (kw.doc or "").split("\n")[0][:160]},
            )
    _LIBDOC_CACHE[key] = hasil
    return hasil


def _arg_names_untuk(meta: dict, n: int) -> list[str]:
    """Nama argumen sesuai Libdoc; varargs jadi 'Nilai 1..n'."""
    base = list(meta.get("args", []))
    if n <= 0:
        return []
    if meta.get("vararg") and base and base[-1] == "Nilai" and n > len(base) - 1:
        names = base[:-1] + [f"Nilai {i + 1}" for i in range(n - len(base) + 1)]
    else:
        names = base[:n]
    while len(names) < n:
        names.append(f"Argumen {len(names) + 1}")
    return names[:n]


def op_update_row(rel_id: str, test_name: str, item_index: int, keyword: str, args: list[str], comment: str = "", assign: list[str] | None = None, base_hash: str | None = None, force: bool = False) -> dict:
    """Ubah satu baris keyword (item kind 'row') pada file nyata."""
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)
    if not (0 <= item_index < len(groups)) or groups[item_index]["kind"] != "row":
        raise ValueError("Item bukan baris keyword")
    node = groups[item_index]["nodes"][0]
    idx = _node_index(test, node)
    test.body[idx] = _make_row(keyword, args, comment, assign)
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path)}


def build_items(rel_id: str, test_name: str) -> dict:
    path = _safe_path(rel_id)
    text = path.read_text(encoding="utf-8-sig")
    file_lines = text.splitlines()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    groups = _test_groups(model, test, file_lines)

    items: list[dict] = []
    var_by_pos: dict[int, str] = {}
    used: set[str] = set()

    # nama variabel hasil (urutan = posisi item)
    for g in groups:
        if g["kind"] == "card":
            produce = kartu.TEMPLATES.get(g["template"], {}).get("produce")
            if produce:
                var = produce["var"]
                n = 2
                while var in used:
                    var = f"{produce['var']}_{n}"
                    n += 1
                used.add(var)
                var_by_pos[g["no"]] = var
                g["produce_var"] = var
                g["produce_label"] = produce["label"]

    var_to_pos = {v: k for k, v in var_by_pos.items()}
    for g in groups:
        if g["kind"] == "card":
            meta = kartu.TEMPLATES.get(g["template"])
            # A1: bila ada baris `# draf: {json}`, pakai nilai draf itu.
            draf_fields = None
            for line in g["lines"]:
                d = kartu.decode_draf(line)
                if d is not None:
                    draf_fields = d
                    break
            if draf_fields is not None:
                g["fields"] = draf_fields
            elif meta and g["template"] != "keyword" and g["lines"] and not any(l.strip().startswith(kartu.BELUM) for l in g["lines"]):
                g["fields"] = kartu.parse_fields(g["template"], g["lines"], var_to_pos)
            else:
                g["fields"] = {}
            # Item 1.7: kolom khusus Environment (alamat/email) TIDAK boleh berisi
            # hasil langkah (chip) - nilai seperti itu dibuang agar kolom kosong
            # sampai pengguna memilih sendiri.
            for key in kartu.env_only_keys(g["template"]):
                val = g["fields"].get(key)
                if isinstance(val, str) and re.fullmatch(r"@chip:\d+", val.strip()):
                    g["fields"][key] = ""
            if meta:
                g["label"] = meta["label"]
                g["kategori"] = meta["kategori"]
                g["fields_meta"] = meta["fields"]
                try:
                    g["perlu_diisi"] = not kartu.is_lengkap(g["template"], g["fields"])
                except ValueError:
                    g["perlu_diisi"] = False
            g["disabled"] = bool(g.get("disabled"))

    # Perkaya baris keyword: nama argumen + doc dari Libdoc (best-effort).
    res_dir = data_root() / "resources"
    extra = [str(res_dir / n) for n in ("SecretStore.py", "api_client.py", "examples.resource", "kartu.resource") if (res_dir / n).exists()]
    libmap = _libdoc_map(extra)
    for g in groups:
        if g["kind"] == "row":
            kw = g.get("keyword") or ""
            meta = libmap.get(kw.lower(), {})
            g["arg_names"] = _arg_names_untuk(meta, len(g.get("args") or []))
            g["keyword_doc"] = meta.get("doc", "")

    return {
        "id": rel_id,
        "items": [
            {k: v for k, v in g.items() if k not in ("nodes",)}
            for g in groups
        ],
        "groups_nodes": [[tuple(g["nodes"]) ] for g in groups],
        "sha256": _file_hash(path),
    }


def _items_view(rel_id: str, test_name: str) -> tuple[object, object, list[dict], list[str], Path, str]:
    """model, test, groups, file_lines, path, sha256."""
    path = _safe_path(rel_id)
    text = path.read_text(encoding="utf-8-sig")
    file_lines = text.splitlines()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    groups = _test_groups(model, test, file_lines)
    return model, test, groups, file_lines, path, _file_hash(path)


def _ensure_imports(model, needed: list[dict], rel_id: str) -> None:
    """Tambah import Library/Resource yang belum ada di Settings (path relatif
    dihitung dari kedalaman file terhadap resources/)."""
    suite_dir = _safe_path(rel_id).parent
    root = _tests_root_for(rel_id).parent
    rel_prefix = ""
    target = suite_dir
    while target != root and root in target.parents:
        rel_prefix += "../"
        target = target.parent
    have = set()
    setting_section = None
    for section in model.sections:
        if type(section).__name__ == "SettingSection":
            setting_section = section
            for node in section.body:
                if type(node).__name__ in ("LibraryImport", "ResourceImport"):
                    have.add((type(node).__name__, node.name))
    if setting_section is None:
        raise ValueError("File tidak punya section *** Settings ***")
    for item in needed:
        kind = item["type"] + "Import"
        key = (kind, item["name"])
        if key in have:
            continue
        name = item["name"]
        if item["type"] in ("SecretStore", "kartu") or name.endswith(".py"):
            name = f"{rel_prefix}resources/{item['name']}"
        node = LibraryImport.from_params(name) if kind == "LibraryImport" else ResourceImport.from_params(name)
        insert_at = 0
        for i, existing in enumerate(setting_section.body):
            if type(existing).__name__ == "Documentation":
                insert_at = i + 1
                break
        setting_section.body.insert(insert_at, node)
        have.add(key)


def _draf_node(fields: dict):
    return Comment(
        [Token(Token.SEPARATOR, "    "), Token(Token.COMMENT, kartu.encode_draf(fields or {})), Token(Token.EOL, "\n")]
    )


def _content_node(line: str):
    """Satu baris .robot -> node KeywordCall (assign/keyword/argumen)."""
    cells = [c for c in re.split(r"\s{2,}", line.strip()) if c]
    tokens = [Token(Token.SEPARATOR, "    ")]
    if cells[0].startswith("${") and cells[0].endswith("="):
        tokens.append(Token(Token.ASSIGN, cells[0]))
        tokens.append(Token(Token.SEPARATOR, "    "))
        tokens.append(Token(Token.KEYWORD, cells[1] if len(cells) > 1 else "Log"))
        rest = cells[2:]
    else:
        tokens.append(Token(Token.KEYWORD, cells[0]))
        rest = cells[1:]
    for c in rest:
        tokens.append(Token(Token.SEPARATOR, "    "))
        tokens.append(Token(Token.ARGUMENT, c))
    tokens.append(Token(Token.EOL, "\n"))
    return KeywordCall(tokens)


def _kartu_block_nodes(template_id: str, fields: dict, varname: str | None, resolve, marker_suffix: str = "") -> list:
    """Bangun node AST untuk satu blok kartu: penanda + baris ekspansi."""
    nodes = []
    marker_text = f"{kartu.MARKER}{template_id}{marker_suffix}"
    nodes.append(Comment([Token(Token.COMMENT, marker_text), Token(Token.EOL, "\n")]))
    lines = kartu.expand(template_id, fields, varname, resolve)
    if template_id == "api-request":
        # Konfigurasi terstruktur selalu disimpan sebagai `# draf:` paling AKHIR
        # (penutup blok) agar parse-balik lossless untuk semua tab.
        for line in lines:
            if line.strip():
                nodes.append(_content_node(line))
        nodes.append(_draf_node(fields))
        return nodes
    if not lines:
        # Kartu belum lengkap: simpan draf nilai setengah jadi sebagai komentar
        # `# draf: {...}` agar tidak hilang saat autosave/muat ulang (A1).
        nodes.append(_draf_node(fields))
        return nodes
    for line in lines:
        if not line.strip():
            continue
        nodes.append(_content_node(line))
    return nodes


def _resolve_factory(var_by_pos: dict[int, str], cfg: dict[str, str]):
    def resolve(value: str) -> str:
        return kartu.resolve_value(value, var_by_pos, cfg)

    return resolve


def _var_names_for(test_name: str, rel_id: str) -> dict[int, str]:
    _, _, groups, _, _, _ = _items_view(rel_id, test_name)
    var_by_pos: dict[int, str] = {}
    used: set[str] = set()
    for g in groups:
        if g["kind"] == "card":
            produce = kartu.TEMPLATES.get(g["template"], {}).get("produce")
            if produce:
                var = produce["var"]
                n = 2
                while var in used:
                    var = f"{produce['var']}_{n}"
                    n += 1
                used.add(var)
                var_by_pos[g["no"]] = var
    return var_by_pos


def op_add_card(rel_id: str, test_name: str, after_item: int, template_id: str, fields: dict, base_hash: str | None, force: bool = False) -> dict:
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    meta = kartu.TEMPLATES.get(template_id)
    if meta is None:
        raise ValueError(f"Templat tidak dikenal: {template_id}")
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)

    var_by_pos = _var_names_for(test_name, rel_id)
    new_pos = (groups[after_item]["no"] if 0 <= after_item < len(groups) else len(groups)) + 1
    produce = meta.get("produce")
    varname = None
    if produce:
        var = produce["var"]
        n = 2
        while var in used_names(var_by_pos):
            var = f"{produce['var']}_{n}"
            n += 1
        varname = var
        var_by_pos[new_pos] = varname
    resolve = _resolve_factory(var_by_pos, {})

    # validasi butuh login untuk kirim-data
    if meta.get("butuh") == "login-api":
        has_login = any(g["kind"] == "card" and g["template"] == "login-api" for g in groups)
        if not has_login:
            raise ValueError("Kartu ini butuh kartu 'Login ke API' sebelumnya (untuk token)")

    nodes = _kartu_block_nodes(template_id, fields, varname, resolve)
    _ensure_imports(model, meta.get("imports", []), rel_id)

    if 0 <= after_item < len(groups):
        anchor = groups[after_item]["nodes"][-1]
        insert_at = _node_index(test, anchor) + 1
    else:
        insert_at = len(test.body)
    for offset, node in enumerate(nodes):
        test.body.insert(insert_at + offset, node)
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path)}


def _node_index(test, node) -> int:
    for i, n in enumerate(test.body):
        if n is node:
            return i
    raise ValueError("Node tidak ditemukan")


def used_names(var_by_pos: dict[int, str]) -> set[str]:
    return set(var_by_pos.values())


class ConflictError(Exception):
    """File berubah di luar studio (hash tidak cocok)."""

    def __init__(self, path: Path):
        super().__init__(f"File berubah di luar studio: {path.name}")
        self.code = "file_changed"


def op_update_card(rel_id: str, test_name: str, item_index: int, fields: dict, base_hash: str | None, force: bool = False) -> dict:
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)
    if not (0 <= item_index < len(groups)) or groups[item_index]["kind"] != "card":
        raise ValueError("Item bukan kartu")
    g = groups[item_index]
    template_id = g["template"]
    var_by_pos = _var_names_for(test_name, rel_id)
    varname = var_by_pos.get(g["no"])
    resolve = _resolve_factory(var_by_pos, {})
    new_nodes = _kartu_block_nodes(template_id, fields, varname, resolve)
    # ganti node blok: pertahankan penanda, ganti isi
    start_index = None
    for i, node in enumerate(test.body):
        if node is g["nodes"][0]:
            start_index = i
            break
    if start_index is None:
        raise ValueError("Blok kartu tidak ditemukan")
    old_len = len(g["nodes"])
    test.body[start_index : start_index + old_len] = new_nodes
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path)}


def op_toggle_disable_card(rel_id: str, test_name: str, item_index: int, base_hash: str | None, force: bool = False) -> dict:
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)
    if not (0 <= item_index < len(groups)):
        raise ValueError("Item tidak ditemukan")
    g = groups[item_index]
    disabled = bool(g.get("disabled"))
    start_index = None
    for i, node in enumerate(test.body):
        if node is g["nodes"][0]:
            start_index = i
            break
    if start_index is None:
        raise ValueError("Blok tidak ditemukan")
    old_len = len(g["nodes"])
    marker = g["nodes"][0]  # node penanda `# kartu:` - WAJIB dipertahankan
    if disabled:
        # aktifkan: bangun ulang node konten dari baris bersih (dengan indentasi)
        new_nodes = [marker]
        for line in g["lines"]:
            clean = line[len(kartu.NONAKTIF_PREFIX) :] if line.startswith(kartu.NONAKTIF_PREFIX) else line
            new_nodes.extend(_nodes_from_line(clean))
    else:
        # nonaktifkan: komentari tiap baris konten (indentasi + prefix nonaktif)
        new_nodes = [marker]
        for line in g["lines"]:
            new_nodes.append(
                Comment([Token(Token.SEPARATOR, "    "), Token(Token.COMMENT, f"{kartu.NONAKTIF_PREFIX}{line.strip()}"), Token(Token.EOL, "\n")])
            )
    test.body[start_index : start_index + old_len] = new_nodes
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path), "disabled": not disabled}


def _nodes_from_line(line: str) -> list:
    """Bangun node dari satu baris .robot (keyword/assign/komentar)."""
    stripped = line.strip()
    if stripped.startswith("#"):
        return [Comment([Token(Token.COMMENT, stripped), Token(Token.EOL, "\n")])]
    cells = [c for c in re.split(r"\s{2,}", stripped) if c]
    tokens = [Token(Token.SEPARATOR, "    ")]
    if cells and cells[0].startswith("${") and cells[0].endswith("="):
        tokens.append(Token(Token.ASSIGN, cells[0]))
        tokens.append(Token(Token.SEPARATOR, "    "))
        cells = cells[1:]
    if not cells:
        return [Comment([Token(Token.COMMENT, stripped), Token(Token.EOL, "\n")])]
    tokens.append(Token(Token.KEYWORD, cells[0]))
    for c in cells[1:]:
        tokens.append(Token(Token.SEPARATOR, "    "))
        tokens.append(Token(Token.ARGUMENT, c))
    tokens.append(Token(Token.EOL, "\n"))
    return [KeywordCall(tokens)]


def op_move_item(rel_id: str, test_name: str, from_item: int, to_item: int, base_hash: str | None, force: bool = False) -> dict:
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)
    if not (0 <= from_item < len(groups)) or not (0 <= to_item < len(groups)) or from_item == to_item:
        raise ValueError("Indeks item di luar jangkauan")
    nodes_from = groups[from_item]["nodes"]
    start_index = None
    for i, node in enumerate(test.body):
        if node is nodes_from[0]:
            start_index = i
            break
    if start_index is None:
        raise ValueError("Blok tidak ditemukan")
    block = test.body[start_index : start_index + len(nodes_from)]
    rest = test.body[:start_index] + test.body[start_index + len(nodes_from) :]
    # posisi sisip berdasarkan item tujuan (dihitung setelah blok dibuang)
    target_item = groups[to_item]
    anchor_node = target_item["nodes"][0]
    insert_at = 0
    for i, node in enumerate(rest):
        if node is anchor_node:
            insert_at = i
            break
    if to_item > from_item:
        insert_at += len(nodes_from)
        insert_at = min(insert_at, len(rest))
    test.body[:] = rest[:insert_at] + block + rest[insert_at:]
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path)}


def op_delete_item(rel_id: str, test_name: str, item_index: int, base_hash: str | None, force: bool = False) -> dict:
    path = _safe_path(rel_id)
    if base_hash and _file_hash(path) != base_hash:
        raise ConflictError(path)
    original = path.read_bytes()
    model = get_model(str(path))
    test = _find_test(model, test_name)
    file_lines = path.read_text(encoding="utf-8-sig").splitlines()
    groups = _test_groups(model, test, file_lines)
    if not (0 <= item_index < len(groups)):
        raise ValueError("Item tidak ditemukan")
    nodes = groups[item_index]["nodes"]
    start_index = None
    for i, node in enumerate(test.body):
        if node is nodes[0]:
            start_index = i
            break
    if start_index is None:
        raise ValueError("Blok tidak ditemukan")
    del test.body[start_index : start_index + len(nodes)]
    saved = _save_model(rel_id, model, original)
    return {**saved, "sha256": _file_hash(path)}


def _slug(name: str) -> str:
    import re as _re

    s = _re.sub(r"[^a-z0-9]+", "_", (name or "").lower()).strip("_")
    return s or "env"


def _yaml_path(project: str) -> Path:
    return data_root() / "projects" / f"{project}.yaml"


def _read_project_yaml(project: str) -> dict:
    import yaml

    p = _yaml_path(project)
    if not p.exists():
        return {}
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def _env_secret_path(project: str, env_name: str) -> Path:
    return data_root() / "env" / project / f".env.{_slug(env_name)}.local"


def _read_env_pairs(path: Path) -> dict:
    out: dict = {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out


def list_environments(project: str) -> dict:
    """Daftar environment (nilai Secret TIDAK pernah dikembalikan)."""
    cfg = _read_project_yaml(project)
    result = []
    for e in cfg.get("environments") or []:
        variables = []
        for v in e.get("variables") or []:
            typ = v.get("type", "default")
            variables.append({
                "name": v.get("name", ""),
                "value": "" if typ == "secret" else v.get("value", ""),
                "type": typ,
                "has_value": (typ == "secret"),  # ada nilainya di .env.local
            })
        result.append({
            "name": e.get("name", ""),
            "warning": bool(e.get("warning")),
            "variables": variables,
            "database": e.get("database") or {},
        })
    return {"active": cfg.get("active_environment", ""), "environments": result}


def save_environments(project: str, active: str, environments: list[dict]) -> dict:
    """Simpan environment: non-rahasia -> projects/<p>.yaml; Secret -> env/<p>/.env.<slug>.local."""
    import yaml

    cfg = _read_project_yaml(project)
    yaml_envs = []
    for e in environments:
        name = e.get("name", "")
        secret_path = _env_secret_path(project, name)
        existing = _read_env_pairs(secret_path)
        secret_values = dict(existing)
        yaml_vars = []
        for v in e.get("variables") or []:
            vname = (v.get("name") or "").strip()
            if not vname:
                continue
            typ = v.get("type", "default")
            if typ == "secret":
                val = v.get("value") or ""
                if val:
                    secret_values[vname] = val
                yaml_vars.append({"name": vname, "type": "secret"})
            else:
                yaml_vars.append({"name": vname, "value": v.get("value", ""), "type": "default"})
        # tulis file env hanya bila ada secret
        if secret_values:
            secret_path.parent.mkdir(parents=True, exist_ok=True)
            isi = [f"{k}={v}" for k, v in secret_values.items()]
            secret_path.write_text("\n".join(isi) + "\n", encoding="utf-8")
        db = e.get("database") or {}
        yaml_envs.append({
            "name": name,
            "warning": bool(e.get("warning")),
            "variables": yaml_vars,
            "database": db,
        })
    cfg["environments"] = yaml_envs
    cfg["active_environment"] = active
    _yaml_path(project).parent.mkdir(parents=True, exist_ok=True)
    _yaml_path(project).write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return list_environments(project)


def env_labels(project: str) -> dict:
    """Peta label manusia untuk variabel config (dari projects/<p>.yaml -> labels)."""
    import yaml

    p = data_root() / "projects" / f"{project}.yaml"
    if not p.exists():
        return {}
    cfg = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {str(k): str(v) for k, v in (cfg.get("labels") or {}).items()}


def env_key_names(project: str) -> list[str]:
    env_dir = data_root() / "env" / project
    names: list[str] = []
    if not env_dir.exists():
        return names
    for env_file in sorted(env_dir.glob(".env.*.local")):
        for raw in env_file.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key = line.split("=", 1)[0].strip().upper()
            if key and key not in names:
                names.append(key)
    return names


def create_file(new_id: str, template: str) -> dict:
    """Buat file .robot baru dari template: 'kosong' | 'test-api' | 'api-database'."""
    target = (tests_dir() / new_id.replace("\\", "/")).resolve()
    root = tests_dir().resolve()
    if root not in target.parents:
        raise ValueError(f"Path di luar tests/: {new_id}")
    if target.suffix != ".robot":
        raise ValueError("File harus .robot")
    if target.exists():
        raise ValueError(f"File sudah ada: {new_id}")
    # rel_prefix mengikuti konvensi yang sudah terbukti: "../" * kedalaman folder
    depth = len(target.parent.relative_to(root).parts)
    rel_prefix = "../" * depth
    cards: list[tuple[str, dict]] = []
    # F0#2: TIDAK mengisi nilai aplikasi contoh -> kartu KOSONG (placeholder + "Perlu diisi").
    if template == "test-api":
        cards = [("login-api", {})]
    elif template == "api-database":
        cards = [("login-api", {}), ("kirim-data", {}), ("cek-database", {})]
    elif template != "kosong":
        raise ValueError(f"Template tidak dikenal: {template}")

    var_by_pos: dict[int, str] = {}
    used: set[str] = set()
    resolve = _resolve_factory(var_by_pos, {})
    blocks: list[str] = []
    blocks_nodes_cache = []
    pos = 0
    for tid, fields in cards:
        pos += 1
        produce = kartu.TEMPLATES[tid].get("produce")
        varname = None
        if produce:
            var = produce["var"]
            n = 2
            while var in used:
                var = f"{produce['var']}_{n}"
                n += 1
            used.add(var)
            var_by_pos[pos] = var
            varname = var
        r = _resolve_factory(var_by_pos, {})
        lines = kartu.expand(tid, {k: r(v) for k, v in fields.items()}, varname, r)
        blocks.append(f"{kartu.MARKER}{tid}")
        if lines:
            blocks.extend(lines)
        else:
            blocks.append(kartu.encode_draf(fields))

    settings_imports = []
    needed: list[dict] = []
    parts = new_id.replace("\\", "/").split("/")
    project = parts[0] if len(parts) > 1 else "examples"
    # Loader env WAJIB: file hasil builder memakai ${EXAMPLES_...} dari .env.local.
    needed.append({"type": "Variables", "name": f"{rel_prefix}env/loader.py    {project}    staging"})
    if template in ("test-api", "api-database"):
        needed += [
            {"type": "Library", "name": f"{rel_prefix}resources/SecretStore.py"},
            {"type": "Resource", "name": f"{rel_prefix}resources/kartu.resource"},
            {"type": "Library", "name": "DatabaseLibrary"},
        ]
    else:
        needed += [
            {"type": "Library", "name": f"{rel_prefix}resources/SecretStore.py"},
            {"type": "Resource", "name": f"{rel_prefix}resources/kartu.resource"},
        ]
    for item in needed:
        kind = {"Library": "Library   ", "Resource": "Resource  ", "Variables": "Variables "}[item["type"]]
        settings_imports.append(f"{kind}    {item['name']}")

    lines = ["*** Settings ***", "Documentation    Dibuat dengan OneFlow Studio."]
    lines.extend(settings_imports)
    lines.append("")
    lines.append("*** Test Cases ***")
    lines.append("Test Baru")
    lines.append("    [Documentation]    Kerangka awal - lengkapi kartu di builder.")
    if blocks:
        lines.append("")
        # WAJIB indentasi 4 spasi: tanpa ini baris kartu dedent jadi "test" baru.
        lines.extend(("    " + b) if b.strip() else b for b in blocks)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"id": new_id, "created": True, "sha256": _file_hash(target)}


# ===========================================================================
# Tahap A5: Project & Test explorer
# ===========================================================================

def _studio_path() -> Path:
    return data_root() / "projects" / "_studio.json"


def read_studio() -> dict:
    p = _studio_path()
    base = {"active": "", "external": {}, "last_test": {}}
    if not p.exists():
        return base
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return base
    for k, v in base.items():
        data.setdefault(k, v)
    return data


def write_studio(cfg: dict) -> None:
    p = _studio_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def list_project_names() -> list:
    names = []
    proj_dir = data_root() / "projects"
    if proj_dir.exists():
        for f in sorted(proj_dir.glob("*.yaml")):
            if not f.name.startswith("_"):
                names.append(f.stem)
    for k in sorted((read_studio().get("external") or {}).keys()):
        if k not in names:
            names.append(k)
    return names


def project_root(project: str) -> Path:
    ext = (read_studio().get("external") or {}).get(project)
    return Path(ext).resolve() if ext else data_root()


def project_tests_root(project: str) -> Path:
    return (project_root(project) / "tests").resolve()


def _proj_guard(rel: str, project: str) -> Path:
    rel = (rel or "").replace("\\", "/").strip("/")
    root = project_tests_root(project)
    target = (root / rel).resolve()
    if root not in target.parents and target != root:
        raise ValueError("Path di luar folder project")
    if not rel.startswith(project + "/"):
        raise ValueError("Path harus di dalam folder project")
    return target


def projects_info() -> dict:
    st = read_studio()
    external = st.get("external") or {}
    projects = []
    for name in list_project_names():
        troot = project_tests_root(name)
        pdir = troot / name
        count = sum(1 for _ in pdir.rglob("*.robot")) if pdir.exists() else 0
        projects.append({
            "name": name,
            "external": name in external,
            "root": str(project_root(name)),
            "tests_root": str(troot),
            "suite_count": count,
        })
    active = st.get("active") or ""
    names_all = [p["name"] for p in projects]
    if active not in names_all:
        active = names_all[0] if names_all else ""
    return {"active": active, "projects": projects, "last_test": st.get("last_test") or {}}


def set_active_project(name: str) -> dict:
    st = read_studio()
    if name and name not in list_project_names():
        raise ValueError(f"Project tidak dikenal: {name}")
    st["active"] = name
    write_studio(st)
    return projects_info()


def open_project_folder(name: str, root: str) -> dict:
    rp = Path(root).resolve()
    if not rp.exists() or not rp.is_dir():
        raise ValueError(f"Folder tidak ditemukan: {root}")
    st = read_studio()
    st.setdefault("external", {})[name] = str(rp)
    if not st.get("active"):
        st["active"] = name
    write_studio(st)
    return projects_info()


def set_last_test(project: str, test_id: str, test: str) -> None:
    st = read_studio()
    if not project:
        return
    st.setdefault("last_test", {})[project] = {"id": test_id, "test": test}
    write_studio(st)


def _suite_node(path: Path, tests_root: Path) -> dict:
    rel = path.relative_to(tests_root).as_posix()
    tests = []
    try:
        model = get_model(str(path))
        for section in model.sections:
            if type(section).__name__ != "TestCaseSection":
                continue
            for n in section.body:
                if type(n).__name__ != "TestCase":
                    continue
                tags = []
                for ch in n.body:
                    if type(ch).__name__ == "Tags":
                        tags = [t.value for t in ch.get_tokens(Token.ARGUMENT)]
                tests.append({"name": n.name, "tags": tags})
    except Exception:
        pass
    return {"kind": "suite", "name": path.name, "path": rel, "tests": tests}


def _walk_tree(folder: Path, tests_root: Path) -> list:
    nodes = []
    for p in sorted(folder.iterdir(), key=lambda x: (x.is_file(), x.name.lower())):
        if p.is_dir():
            if p.name == "__pycache__":
                continue
            nodes.append({"kind": "folder", "name": p.name, "path": p.relative_to(tests_root).as_posix(), "children": _walk_tree(p, tests_root)})
        elif p.suffix == ".robot" and p.name != "__init__.robot":
            nodes.append(_suite_node(p, tests_root))
    return nodes


def build_tree(project: str) -> dict:
    troot = project_tests_root(project)
    pdir = troot / project
    nodes = _walk_tree(pdir, troot) if pdir.exists() else []
    root_files = []
    if troot.exists():
        root_files = [_suite_node(p, troot) for p in sorted(troot.glob("*.robot")) if p.name != "__init__.robot" and not p.name.startswith("_")]
    return {
        "project": project,
        "external": project in (read_studio().get("external") or {}),
        "root": str(project_root(project)),
        "nodes": nodes,
        "root_files": root_files,
    }


def _write_like(path: Path, text: str) -> None:
    orig = path.read_bytes()
    eol = b"\r\n" if b"\r\n" in orig else b"\n"
    data = text.replace("\r\n", "\n").replace("\n", eol.decode()).encode("utf-8")
    if orig.startswith(BOM):
        data = BOM + data
    path.write_bytes(data)


def _fix_import_prefixes(path: Path, tests_root: Path) -> None:
    depth = len(path.parent.relative_to(tests_root).parts)
    prefix = "../" * depth
    text = path.read_text(encoding="utf-8-sig")
    new = re.sub(r"(?:\.\./)*(?=resources/)", prefix, text)
    new = re.sub(r"(?:\.\./)*(?=env/loader\.py)", prefix, new)
    if new != text:
        _write_like(path, new)


def _test_span_lines(text_lines: list, model, test) -> tuple:
    start = test.lineno - 1
    end = len(text_lines)
    section = getattr(test, "parent", None)
    if section is not None and test in section.body:
        idx = section.body.index(test)
        if idx + 1 < len(section.body):
            end = getattr(section.body[idx + 1], "lineno", end) - 1
        else:
            for i, sec in enumerate(model.sections):
                if sec is section and i + 1 < len(model.sections):
                    end = model.sections[i + 1].lineno - 1
                    break
    return start, end


def explorer_op(project: str, op: str, rel: str = "", **kw) -> dict:
    troot = project_tests_root(project)
    if op == "mkdir":
        target = _proj_guard(rel, project)
        target.mkdir(parents=True, exist_ok=True)
        return {"ok": True, "path": target.relative_to(troot).as_posix()}
    if op == "create_suite":
        base = rel if rel.endswith(".robot") else rel + ".robot"
        target = _proj_guard(base, project)
        if target.exists():
            raise ValueError(f"File sudah ada: {target.name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        depth = len(target.parent.relative_to(troot).parts)
        prefix = "../" * depth
        content = (
            "*** Settings ***\n"
            "Documentation    Dibuat dengan OneFlow Studio.\n"
            f"Resource    {prefix}resources/kartu.resource\n\n"
            "*** Test Cases ***\n"
            f"{kw.get('test_name') or 'Test Baru'}\n"
            "    [Documentation]    Kerangka awal - lengkapi kartu di builder.\n"
        )
        target.write_text(content, encoding="utf-8")
        return {"ok": True, "path": target.relative_to(troot).as_posix()}
    if op == "rename":
        target = _proj_guard(rel, project)
        new_name = (kw.get("new_name") or "").strip()
        if not new_name:
            raise ValueError("Nama baru kosong")
        new_target = target.parent / new_name
        if new_target.exists():
            raise ValueError(f"Sudah ada: {new_name}")
        target.rename(new_target)
        if new_target.is_dir():
            for f in new_target.rglob("*.robot"):
                _fix_import_prefixes(f, troot)
        elif new_target.suffix == ".robot":
            _fix_import_prefixes(new_target, troot)
        return {"ok": True, "path": new_target.relative_to(troot).as_posix()}
    if op == "duplicate":
        target = _proj_guard(rel, project)
        stem, suf = (target.stem, target.suffix) if target.is_file() else (target.name, "")
        n = 1
        while True:
            new_name = f"{stem} copy{suf}" if n == 1 else f"{stem} copy {n}{suf}"
            cand = target.parent / new_name
            if not cand.exists():
                break
            n += 1
        if target.is_dir():
            shutil.copytree(target, cand)
            for f in cand.rglob("*.robot"):
                _fix_import_prefixes(f, troot)
        else:
            shutil.copy2(target, cand)
        return {"ok": True, "path": cand.relative_to(troot).as_posix()}
    if op == "delete":
        target = _proj_guard(rel, project)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return {"ok": True}
    if op == "move":
        target = _proj_guard(rel, project)
        dest = _proj_guard((kw.get("dest") or project) + "/" + target.name, project).parent
        dest.mkdir(parents=True, exist_ok=True)
        new_target = dest / target.name
        if new_target.exists():
            raise ValueError(f"Sudah ada di tujuan: {target.name}")
        shutil.move(str(target), str(new_target))
        if new_target.is_dir():
            for f in new_target.rglob("*.robot"):
                _fix_import_prefixes(f, troot)
        elif new_target.suffix == ".robot":
            _fix_import_prefixes(new_target, troot)
        return {"ok": True, "path": new_target.relative_to(troot).as_posix()}
    if op == "tc_add":
        target = _proj_guard(rel, project)
        name = kw.get("test_name") or "Test Baru"
        text = target.read_text(encoding="utf-8-sig")
        if "*** Test Cases ***" not in text:
            text = text.rstrip() + "\n\n*** Test Cases ***\n"
        text = text.rstrip() + f"\n\n{name}\n    [Documentation]    Kerangka awal - lengkapi kartu di builder.\n"
        _write_like(target, text)
        return {"ok": True}
    if op == "tc_rename":
        target = _proj_guard(rel, project)
        orig = target.read_bytes()
        model = get_model(str(target))
        test = _find_test(model, kw.get("test") or "")
        name = (kw.get("new_name") or "").strip()
        if not name:
            raise ValueError("Nama test baru kosong")
        test.header.tokens[0].value = name
        _save_model(rel, model, orig)
        return {"ok": True}
    if op == "tc_delete":
        target = _proj_guard(rel, project)
        orig = target.read_bytes()
        model = get_model(str(target))
        test = _find_test(model, kw.get("test") or "")
        for section in model.sections:
            if type(section).__name__ == "TestCaseSection" and test in section.body:
                section.body.remove(test)
                break
        _save_model(rel, model, orig)
        return {"ok": True}
    if op == "tc_duplicate":
        target = _proj_guard(rel, project)
        text_lines = target.read_text(encoding="utf-8-sig").splitlines()
        model = get_model(str(target))
        test = _find_test(model, kw.get("test") or "")
        start, end = _test_span_lines(text_lines, model, test)
        name = (kw.get("new_name") or (test.name + " copy")).strip()
        block = list(text_lines[start:end])
        while block and not block[-1].strip():
            block.pop()
        if block:
            block[0] = name
        new_lines = text_lines[:end] + [""] + block + text_lines[end:]
        _write_like(target, "\n".join(new_lines) + "\n")
        return {"ok": True}
    raise ValueError(f"Operasi explorer tidak dikenal: {op}")
