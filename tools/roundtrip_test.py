"""Uji round-trip robot.api.parsing OneFlow QA (risiko b - tahap 0 & 0.5).

Cakupan terhadap semua .robot di tests/ dan tools/fixtures/:
  1. LOSSLESS  : buka -> simpan (dengan pemelihara EOL) = byte identik.
  2. IDEMPOTEN : simpan dua kali = byte identik.
  3. EDIT AMAN : ubah 1 nilai token + sisip 1 komentar -> baris lama utuh.
  4. TAMBAH    : tambah 1 step di test pertama -> semua baris lama utuh.
  5. HAPUS     : hapus 1 step -> baris lain utuh, jumlah step berkurang.
  6. PINDAH    : tukar urutan 2 step bersebelahan -> baris sama, urutan berubah.

EOL: robot.api ModelWriter menulis LF; layer simpan OneFlow
(save_preserving_eol) menulis ulang dengan gaya EOL file asli (CRLF tetap
CRLF). Itulah yang diuji di sini.

Jalankan:
    python tools/roundtrip_test.py
Exit code 0 = semua lulus.
"""
from pathlib import Path
import sys
import tempfile

from robot.api import get_model
from robot.api.parsing import Comment, KeywordCall, Token

ROOT = Path(__file__).resolve().parents[1]
failures: list[str] = []


def collect_robot_files() -> list[Path]:
    files = sorted((ROOT / "tests").rglob("*.robot")) + sorted((ROOT / "tools" / "fixtures").rglob("*.robot"))
    return files


def detect_eol(data: bytes) -> bytes:
    return b"\r\n" if b"\r\n" in data else b"\n"


def save_preserving_eol(model, destination: Path, original: bytes) -> None:
    """Simpan model lalu tulis ulang meniru EOL + BOM file asli.

    Terverifikasi: robot ModelWriter di Windows menulis CRLF dan menghilangkan
    BOM (text-mode). Layer simpan OneFlow mengembalikan keduanya.
    """
    tmp = destination.with_suffix(".tmp")
    model.save(str(tmp))
    data = tmp.read_bytes().replace(b"\r\n", b"\n")
    eol = detect_eol(original)
    data = data.replace(b"\n", eol)
    if original.startswith(b"\xef\xbb\xbf") and not data.startswith(b"\xef\xbb\xbf"):
        data = b"\xef\xbb\xbf" + data
    elif not original.startswith(b"\xef\xbb\xbf") and data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    destination.write_bytes(data)
    tmp.unlink(missing_ok=True)


def with_saved_copy(path: Path, model) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="roundtrip-"))
    out = tmp / path.name
    save_preserving_eol(model, out, path.read_bytes())
    return out


def check_lossless(path: Path) -> None:
    original = path.read_bytes()
    model = get_model(str(path))
    out = with_saved_copy(path, model)
    result = out.read_bytes()
    if result == original:
        print(f"  [LOSSLESS OK] {path.name} (byte identik: EOL + BOM asli)")
    else:
        failures.append(f"{path.name}: round-trip TIDAK identik")
        print(f"  [LOSSLESS GAGAL] {path.name}")


def check_idempotent(path: Path) -> None:
    first = with_saved_copy(path, get_model(str(path)))
    second = with_saved_copy(first, get_model(str(first)))
    if first.read_bytes() == second.read_bytes():
        print(f"  [IDEMPOTEN OK] {path.name}")
    else:
        failures.append(f"{path.name}: simpan kedua tidak stabil")
        print(f"  [IDEMPOTEN GAGAL] {path.name}")


def iter_statements(node):
    yield node
    for child in getattr(node, "body", []) or []:
        yield from iter_statements(child)


def first_test(model):
    for section in model.sections:
        for statement in iter_statements(section):
            if type(statement).__name__ == "TestCase":
                return statement
    return None


def step_names(test) -> list[str]:
    names = []
    for row in test.body:
        if isinstance(row, KeywordCall):
            names.append(row.keyword)
    return names


def check_edit_preserves(path: Path) -> None:
    model = get_model(str(path))
    edited = False
    appended = False
    NEW_VALUE = "EDITED_BY_ONEFLOW"
    for section in model.sections:
        for statement in iter_statements(section):
            if not edited:
                for token in getattr(statement, "tokens", []):
                    if (
                        token.type == Token.ARGUMENT
                        and token.value
                        and not token.value.startswith(("$", "%", "@", "&"))
                        and token.value != NEW_VALUE
                    ):
                        token.value = NEW_VALUE
                        edited = True
                        break
            if not appended and type(statement).__name__ == "TestCase":
                statement.body.append(
                    Comment([Token(Token.COMMENT, "# OneFlow round-trip edit"), Token(Token.EOL, "\n")])
                )
                appended = True
            if edited and appended:
                break
        if edited and appended:
            break
    if not (edited and appended):
        failures.append(f"{path.name}: target edit tidak ditemukan")
        print(f"  [EDIT GAGAL - target tidak ketemu] {path.name}")
        return
    out = with_saved_copy(path, model)
    new_lines = out.read_text(encoding="utf-8-sig").splitlines()
    old_lines = path.read_text(encoding="utf-8-sig").splitlines()
    subs = ins = 0
    i = j = 0
    while i < len(old_lines) and j < len(new_lines):
        if old_lines[i] == new_lines[j]:
            i += 1
            j += 1
            continue
        if new_lines[j].strip().startswith("# OneFlow round-trip edit"):
            ins += 1
            j += 1
            continue
        subs += 1
        i += 1
        j += 1
    if i < len(old_lines):
        subs += len(old_lines) - i
    if j < len(new_lines):
        ins += len(new_lines) - j
    if substitutions_or_insertions_too_many(subs, ins):
        failures.append(f"{path.name}: perubahan berlebihan (subs={subs}, ins={ins})")
        print(f"  [EDIT GAGAL] {path.name} (subs={subs}, ins={ins})")
        return
    if not any(NEW_VALUE in line for line in new_lines):
        failures.append(f"{path.name}: perubahan nilai tidak tersimpan")
        print(f"  [EDIT GAGAL - nilai tidak berubah] {path.name}")
        return
    print(f"  [EDIT AMAN OK] {path.name}")


def substitutions_or_insertions_too_many(subs: int, ins: int) -> bool:
    return subs > 1 or ins > 1


def check_add_step(path: Path) -> None:
    original_lines = path.read_text(encoding="utf-8-sig").splitlines()
    original_steps = step_names(first_test(get_model(str(path))))
    model = get_model(str(path))
    test = first_test(model)
    row = KeywordCall(
        [
            Token(Token.SEPARATOR, "    "),
            Token(Token.KEYWORD, "Log"),
            Token(Token.SEPARATOR, "    "),
            Token(Token.ARGUMENT, "step-tambahan-ONEFLOW"),
            Token(Token.EOL, "\n"),
        ]
    )
    test.body.append(row)
    eol = detect_eol(path.read_bytes())
    out = with_saved_copy(path, model)
    new_text = out.read_text(encoding="utf-8")
    new_lines = new_text.splitlines()
    ok_marker = any("step-tambahan-ONEFLOW" in line for line in new_lines)
    ok_old = all(line in set(new_lines) for line in original_lines if line.strip())
    new_model = get_model(str(out))
    new_steps = step_names(first_test(new_model))
    ok_count = len(new_steps) == len(original_steps) + 1 and new_steps[:-1] == original_steps
    if ok_marker and ok_old and ok_count:
        print(f"  [TAMBAH OK] {path.name}")
    else:
        failures.append(f"{path.name}: tambah step merusak isi")
        print(f"  [TAMBAH GAGAL] {path.name} (marker={ok_marker}, old={ok_old}, count={ok_count})")


def check_delete_step(path: Path) -> None:
    original_lines = path.read_text(encoding="utf-8-sig").splitlines()
    original_steps = step_names(first_test(get_model(str(path))))
    if len(original_steps) < 2:
        print(f"  [HAPUS DILEWATI] {path.name} (step < 2)")
        return
    model = get_model(str(path))
    test = first_test(model)
    target = None
    for row in reversed(test.body):
        if isinstance(row, KeywordCall) and row.keyword == original_steps[-1]:
            target = row
            break
    removed_name = target.keyword
    span = sum(1 for t in target.tokens if t.type == Token.EOL)
    start = target.lineno - 1  # 0-based
    expected_lines = original_lines[:start] + original_lines[start + span :]
    test.body = [row for row in test.body if row is not target]
    out = with_saved_copy(path, model)
    new_lines = out.read_text(encoding="utf-8-sig").splitlines()
    new_steps = step_names(first_test(get_model(str(out))))
    ok_count = new_steps == original_steps[:-1]
    ok_lines = new_lines == expected_lines
    if ok_count and ok_lines:
        print(f"  [HAPUS OK] {path.name}")
    else:
        import difflib

        diff = list(difflib.unified_diff(expected_lines, new_lines, lineterm=""))[:10]
        failures.append(f"{path.name}: hapus step merusak isi")
        print(f"  [HAPUS GAGAL] {path.name} (count={ok_count}, lines={ok_lines})")
        for line in diff:
            print(f"      {line[:130]}")


def check_move_step(path: Path) -> None:
    original_steps = step_names(first_test(get_model(str(path))))
    if len(original_steps) < 2:
        print(f"  [PINDAH DILEWATI] {path.name} (step < 2)")
        return
    model = get_model(str(path))
    test = first_test(model)
    rows = [i for i, row in enumerate(test.body) if isinstance(row, KeywordCall)]
    if len(rows) < 2:
        print(f"  [PINDAH DILEWATI] {path.name} (baris keyword < 2)")
        return
    a, b = rows[-2], rows[-1]
    test.body[a], test.body[b] = test.body[b], test.body[a]
    out = with_saved_copy(path, model)
    new_lines = out.read_text(encoding="utf-8-sig").splitlines()
    new_steps = step_names(first_test(get_model(str(out))))
    expected = original_steps[:-2] + [original_steps[-1], original_steps[-2]]
    ok_order = new_steps == expected
    ok_multiset = sorted(new_steps) == sorted(original_steps)
    ok_eol = (b"\r\n" in out.read_bytes()) == (b"\r\n" in path.read_bytes())
    if ok_order and ok_multiset and ok_eol:
        print(f"  [PINDAH OK] {path.name}")
    else:
        failures.append(f"{path.name}: pindah step merusak isi")
        print(f"  [PINDAH GAGAL] {path.name} (order={ok_order}, multiset={ok_multiset}, eol={ok_eol})")


def main() -> int:
    files = collect_robot_files()
    if not files:
        print("Tidak ada file .robot untuk diuji.")
        return 2
    print(f"Menguji round-trip untuk {len(files)} file .robot:\n")
    for path in files:
        print(f"- {path.relative_to(ROOT)}")
        check_lossless(path)
        check_idempotent(path)
        model = get_model(str(path))
        if first_test(model) is None:
            print("  [LEWATI edit/tambah/hapus/pindah - file tanpa test case]")
            print()
            continue
        check_edit_preserves(path)
        check_add_step(path)
        check_delete_step(path)
        check_move_step(path)
        print()
    if failures:
        print("GAGAL:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("SEMUA ROUND-TRIP LULUS (lossless+EOL, idempoten, edit, tambah, hapus, pindah).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
