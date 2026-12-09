import type { KartuItem } from "../kartu";
import { tampilNilai, type LabelMap } from "../labels";

export function humanisasi(keyword: string): string {
  if (!keyword) return "(baris)";
  let s = keyword.replace(/_/g, " ").trim();
  s = s
    .replace(/\bApi\b/g, "API")
    .replace(/\bDb\b/g, "DB")
    .replace(/\bUrl\b/g, "URL")
    .replace(/\bId\b/g, "ID")
    .replace(/\bHttp\b/g, "HTTP");
  return s;
}

function keluarga(keyword: string): string {
  const k = (keyword || "").toLowerCase();
  if (/(login|token|post|put|patch|delete|request|http|kirim data)/.test(k)) return "API";
  if (/(database|query|cek nilai|connect|sql)/.test(k)) return "Database";
  if (/(browser|page|new browser|get text|click|fill)/.test(k)) return "Web";
  if (/(should|length|catenate|set variable|create dictionary|log|get length)/.test(k)) return "Umum";
  return "Lanjutan";
}

export function labelKartu(it: KartuItem): string {
  if (it.kind === "row") {
    if (it.keyword && it.keyword.trim()) return humanisasi(it.keyword);
    const line = (it.lines?.[0] ?? "").trim();
    return line || "(baris)";
  }
  return it.label ?? it.template ?? "(kartu)";
}

export function kategoriKartu(it: KartuItem): string {
  if (it.kind === "row") return keluarga(it.keyword ?? "");
  return it.kategori ?? "";
}

export function perluDiisi(it: KartuItem): boolean {
  if (it.kind === "card") return it.perlu_diisi === true;
  return false;
}

function Chip({ teks }: { teks: string }) {
  return (
    <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[12px] font-medium text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
      {teks}
    </span>
  );
}

/** Ringkasan kartu (sans-serif, chip berlabel manusia - F0#1). */
function Ringkasan({ item, labels, items }: { item: KartuItem; labels: LabelMap; items: KartuItem[] }) {
  const V = (v: string) => {
    const { teks, chip } = tampilNilai(v ?? "", labels, items);
    return chip ? <Chip teks={teks} /> : <span>{teks}</span>;
  };

  if (item.kind === "row") {
    const args = item.args ?? [];
    const names = item.arg_names ?? [];
    if (args.length === 0) return <span>tanpa argumen</span>;
    return (
      <span className="space-x-2">
        {args.map((a, i) => (
          <span key={i}>
            <span className="text-slate-400 dark:text-[#6b7280]">{i < names.length && names[i] ? names[i] : `arg${i + 1}`}:</span> {V(a)}
          </span>
        ))}
      </span>
    );
  }

  const f = item.fields ?? {};
  switch (item.template) {
    case "login-api":
      return <span>Masuk sebagai {V(f.email ?? "")}</span>;
    case "kirim-data": {
      const m =
        f.method === "POST"
          ? "Buat (POST)"
          : f.method === "PATCH"
            ? "Ubah (PATCH)"
            : f.method === "DELETE"
              ? "Hapus (DELETE)"
              : "Jenis kirim belum dipilih";
      return (
        <span>
          {m} ke {V(f.endpoint ?? "")}
        </span>
      );
    }
    case "cek-database":
      return (
        <span>
          Baca kolom {V(f.kolom ?? "")} dari tabel {V(f.tabel ?? "")}
        </span>
      );
    case "buka-halaman": {
      const b = (f.base ?? "").trim();
      const p = (f.path ?? "").trim();
      if (!b && !p) return <span className="text-slate-400 dark:text-[#6b7280]">Halaman belum diisi.</span>;
      return (
        <span>
          Buka {b ? V(f.base) : <span className="text-slate-400 dark:text-[#6b7280]">(alamat belum dipilih)</span>}
          {p ? V(f.path) : ""}
        </span>
      );
    }
    case "cek-hasil": {
      const a = (f.nilai_a ?? "").trim();
      const b = (f.nilai_b ?? "").trim();
      if (!a && !b) return <span className="text-slate-400 dark:text-[#6b7280]">Cek hasil belum diisi.</span>;
      return (
        <span>
          Harus sama: {a ? V(f.nilai_a) : <span className="text-slate-400 dark:text-[#6b7280]">(belum diisi)</span>} dengan{" "}
          {b ? V(f.nilai_b) : <span className="text-slate-400 dark:text-[#6b7280]">(belum diisi)</span>}
        </span>
      );
    }
    case "keyword": {
      const kw = (f.keyword ?? "").trim();
      if (!kw) return <span className="text-slate-400 dark:text-[#6b7280]">Keyword belum diisi.</span>;
      const args = (f.args_csv ?? "").trim();
      const assign = (f.assign ?? "").trim();
      return (
        <span>
          Panggil <span className="font-medium">{kw}</span>
          {args ? ` (${args})` : ""}
          {assign ? ` → ${assign}` : ""}
        </span>
      );
    }
    case "api-request": {
      let c: Record<string, unknown> = {};
      try {
        c = JSON.parse((f.cfg ?? "") || "{}") as Record<string, unknown>;
      } catch {
        c = {};
      }
      const clean = (s: string) =>
        s
          .replace(/@cfg:([A-Za-z0-9_]+)/g, "{{$1}}")
          .replace(/@chip:(\d+)/g, (_m, n: string) => `{{${items.find((x) => x.no === Number(n))?.produce_var ?? "langkah_" + n}}}`);
      const m = String(c.method ?? "?").toUpperCase();
      const url = clean(String(c.url ?? "") + String(c.path ?? ""));
      return (
        <span>
          {m} {url ? <span className="font-mono text-[12px]">{url}</span> : <span className="text-slate-400 dark:text-[#6b7280]">(URL belum diisi)</span>}
        </span>
      );
    }
    default:
      return null;
  }
}

export default function KartuCard({
  item,
  labels,
  items,
  selected,
  draggable,
  onClick,
  dragHandleProps,
  isDragging,
}: {
  item: KartuItem;
  labels: LabelMap;
  items: KartuItem[];
  selected: boolean;
  draggable: boolean;
  onClick: () => void;
  dragHandleProps?: Record<string, unknown>;
  isDragging?: boolean;
}) {
  const nomor = item.no ?? 0;
  const base =
    "rounded-xl border px-4 py-3.5 transition-colors cursor-pointer " +
    (selected
      ? "border-blue-600 ring-1 ring-blue-600 bg-white dark:bg-[#171a21] dark:border-blue-500 dark:ring-blue-500"
      : "border-slate-200 bg-white hover:border-slate-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:hover:border-[#4a5261]") +
    (isDragging ? " opacity-60" : "") +
    (item.disabled ? " opacity-70" : "");

  if (item.kind === "code") {
    return (
      <div className={base} onClick={onClick} data-testid="kartu">
        <div className="flex items-center gap-2 text-[11px] uppercase tracking-wide text-slate-400 dark:text-[#6b7280]">
          <span aria-hidden>🔒</span> Kode (read-only) · {item.lines?.length ?? 0} baris
        </div>
        <pre className="mt-1 overflow-x-auto font-mono text-[12px] leading-relaxed text-slate-500 dark:text-[#9aa3b2]">
          {(item.lines ?? []).join("\n")}
        </pre>
      </div>
    );
  }

  const perlu = perluDiisi(item);
  return (
    <div className={base} onClick={onClick} data-testid="kartu">
      <div className="flex items-start gap-3">
        {draggable && (
          <span
            {...dragHandleProps}
            className="mt-1.5 cursor-grab select-none text-slate-300 hover:text-slate-500 dark:text-[#4a5261] dark:hover:text-[#9aa3b2]"
            aria-label="geser"
            title="Tarik untuk memindah"
          >
            ⠿
          </span>
        )}
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-100 text-[12px] font-semibold text-blue-700 dark:bg-blue-500/15 dark:text-blue-300">
          {nomor}
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-baseline justify-between gap-2">
            <span className="min-w-0 truncate text-[14.5px] font-semibold text-slate-900 dark:text-[#e6e9ef]">
              {labelKartu(item)}
            </span>
            <span className="shrink-0 text-[12px] text-slate-400 dark:text-[#6b7280]">
              {item.disabled ? "– Dilewati" : perlu ? "! Perlu diisi" : item.kind === "row" ? "Langkah lanjutan" : kategoriKartu(item)}
            </span>
          </div>
          <div className="mt-0.5 text-[13px] text-slate-600 dark:text-[#9aa3b2]">
            <Ringkasan item={item} labels={labels} items={items} />
          </div>
          {item.produce_label && !item.disabled && (
            <div className="mt-1 text-[12px] text-slate-500 dark:text-[#9aa3b2]">
              Menghasilkan: <Chip teks={item.produce_label} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
