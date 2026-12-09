import type { KartuItem, TemplateField } from "../kartu";
import { labelKartu } from "./KartuCard";
import { labelVariabel, tampilNilai, type LabelMap } from "../labels";

export interface Chip {
  nilai: string;
  tampil: string;
}

export function chipTampil(nilai: string, items: KartuItem[], labels: LabelMap = {}): string | null {
  const t = tampilNilai(nilai, labels, items);
  return t.chip ? t.teks : null;
}

export function chipsTersedia(items: KartuItem[], posSaya: number, cfgVars: string[], labels: LabelMap = {}): Chip[] {
  const chips: Chip[] = [];
  for (const it of items) {
    if (it.kind === "card" && it.produce_label && (it.no ?? 0) < posSaya) {
      chips.push({ nilai: `@chip:${it.no}`, tampil: `${it.produce_label} (langkah ${it.no})` });
    }
  }
  for (const key of cfgVars) {
    chips.push({ nilai: `@cfg:${key}`, tampil: labelVariabel(key, labels) });
  }
  return chips;
}

function Judul({ children }: { children: React.ReactNode }) {
  return (
    <h3 className="sticky top-0 z-10 -mx-4 -mt-4 mb-3 border-b border-slate-200 bg-white px-4 py-3 text-[15px] font-semibold text-slate-900 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]">
      {children}
    </h3>
  );
}

export default function KartuPanel({
  item,
  items,
  cfgVars,
  envKeys,
  labels,
  onChange,
  onNaikkan,
  onTurunkan,
  onDuplikat,
  onNonaktifkan,
  onHapus,
}: {
  item: KartuItem | null;
  items: KartuItem[];
  cfgVars: string[];
  envKeys: string[];
  labels: LabelMap;
  onChange: (next: KartuItem) => void;
  onNaikkan: () => void;
  onTurunkan: () => void;
  onDuplikat: () => void;
  onNonaktifkan: () => void;
  onHapus: () => void;
}) {

  if (!item) {
    return <div className="p-4 text-[13px] text-slate-500 dark:text-[#9aa3b2]">Klik satu langkah untuk mengisi detailnya.</div>;
  }

  const aksi = (
    <div className="flex flex-wrap gap-2 border-t border-slate-200 pt-3 dark:border-[#2a2f3a]">
      <button className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[12.5px] hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]" onClick={onNaikkan}>Naikkan</button>
      <button className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[12.5px] hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]" onClick={onTurunkan}>Turunkan</button>
      {item.kind === "card" && (
        <button className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[12.5px] hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]" onClick={onDuplikat}>Duplikat</button>
      )}
      <button className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[12.5px] hover:border-amber-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]" onClick={onNonaktifkan}>
        {item.disabled ? "Aktifkan" : "Nonaktifkan"}
      </button>
      <button className="rounded-lg border border-red-200 bg-white px-3 py-1.5 text-[12.5px] text-red-600 hover:border-red-400 dark:border-red-500/30 dark:bg-[#171a21] dark:text-red-300" onClick={onHapus}>Hapus langkah</button>
    </div>
  );

  // Baris keyword tak dikenal: dapat diedit, argumen berlabel.
  if (item.kind === "row") {
    const args = item.args ?? [];
    const names = item.arg_names ?? [];
    return (
      <div className="space-y-3 p-4">
        <Judul>Langkah {item.no} · Langkah lanjutan</Judul>
        {item.keyword_doc && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{item.keyword_doc}</p>}
        <label className="block space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Keyword</span>
          <input
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
            value={item.keyword ?? ""}
            onChange={(e) => onChange({ ...item, keyword: e.target.value })}
          />
        </label>
        <div className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Argumen</span>
          {args.length === 0 && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Tidak ada argumen.</p>}
          {args.map((a, i) => (
            <label key={i} className="block space-y-0.5">
              <span className="text-[11px] text-slate-400 dark:text-[#6b7280]">{i < names.length && names[i] ? names[i] : `Argumen ${i + 1}`}</span>
              <input
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-mono text-[12.5px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                value={a}
                onChange={(e) => {
                  const rows = [...args];
                  rows[i] = e.target.value;
                  onChange({ ...item, args: rows });
                }}
              />
            </label>
          ))}
        </div>
        {(item.assign ?? []).length > 0 && (
          <label className="block space-y-1">
            <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Simpan ke variabel</span>
            <input
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
              value={(item.assign ?? []).join(" ")}
              onChange={(e) => onChange({ ...item, assign: e.target.value.split(/\s+/).filter(Boolean) })}
            />
          </label>
        )}
        <label className="block space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Komentar</span>
          <input
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
            value={item.comment ?? ""}
            onChange={(e) => onChange({ ...item, comment: e.target.value })}
          />
        </label>
        {aksi}
      </div>
    );
  }

  if (item.kind !== "card") {
    return (
      <div className="space-y-3 p-4">
        <Judul>Langkah {item.no}</Judul>
        <p className="font-mono text-[12.5px] text-slate-500 dark:text-[#9aa3b2]">{(item.lines ?? []).join("\n")}</p>
        <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">
          {item.kind === "comment" ? "Komentar (dipertahankan apa adanya)." : "Blok kode/struktur kendali — sunting lewat tab Code."}
        </p>
        {aksi}
      </div>
    );
  }

  const nomor = item.no ?? 0;
  const setField = (key: string, value: string) => onChange({ ...item, fields: { ...item.fields, [key]: value } });

  const renderField = (m: TemplateField) => {
    const value = item.fields?.[m.key] ?? "";
    const chip = chipTampil(value, items, labels);
    if (m.type === "secret-env") {
      return (
        <div key={m.key} className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">{m.label}</span>
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-[13px] tracking-widest text-slate-500 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#9aa3b2]">••••••</div>
          <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{m.keterangan}</p>
          <select
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[12px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
            value={value}
            onChange={(e) => setField(m.key, e.target.value)}
          >
            <option value="">- pilih dari pengaturan project -</option>
            {envKeys.map((k) => (
              <option key={k} value={k}>
                {labelVariabel(k, labels)}
              </option>
            ))}
          </select>
        </div>
      );
    }
    if (m.type === "chips") {
      const chips = chipsTersedia(items, nomor, cfgVars.length ? cfgVars : envKeys, labels);
      return (
        <div key={m.key} className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">{m.label}</span>
          {chip ? (
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-blue-50 px-3 py-1 text-[12.5px] font-medium text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">{chip}</span>
              <button className="text-[12px] text-slate-400 hover:text-slate-600 dark:text-[#6b7280]" onClick={() => setField(m.key, "")}>ganti</button>
            </div>
          ) : (
            <input
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] outline-none focus:border-blue-600 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
              placeholder={m.contoh}
              value={value}
              onChange={(e) => setField(m.key, e.target.value)}
            />
          )}
          <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{m.keterangan}</p>
          <div className="flex flex-wrap items-center gap-1.5 pt-0.5 text-[12px] text-slate-400 dark:text-[#6b7280]">
            <span>Sisipkan variable:</span>
            {chips.length === 0 && <span className="italic">belum ada variable</span>}
            {chips.map((c) => (
              <button
                key={c.nilai}
                className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-[12px] text-slate-600 hover:border-blue-400 hover:text-blue-600 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"
                onClick={() => setField(m.key, c.nilai)}
              >
                {c.tampil}
              </button>
            ))}
          </div>
        </div>
      );
    }
    if (m.type === "pilihan") {
      const pilihan = m.pilihan ?? [];
      return (
        <div key={m.key} className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">{m.label}</span>
          <div className="flex flex-wrap gap-2">
            {pilihan.map((p) => (
              <button
                key={p}
                onClick={() => setField(m.key, p)}
                className={`rounded-full border px-3 py-1.5 text-[12.5px] ${
                  value === p
                    ? "border-blue-600 bg-blue-600 text-white dark:border-blue-500 dark:bg-blue-500/20 dark:text-blue-200"
                    : "border-slate-200 bg-white text-slate-700 hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
                }`}
              >
                {p === "POST" ? "Buat (POST)" : p === "PATCH" ? "Ubah (PATCH)" : p === "DELETE" ? "Hapus (DELETE)" : p}
              </button>
            ))}
          </div>
          <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{m.keterangan}</p>
        </div>
      );
    }
    const t = tampilNilai(value, labels, items);
    return (
      <label key={m.key} className="block space-y-1">
        <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">{m.label}</span>
        {t.chip ? (
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-blue-50 px-3 py-1 text-[12.5px] font-medium text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">{t.teks}</span>
            <button className="text-[12px] text-slate-400 hover:text-slate-600 dark:text-[#6b7280]" onClick={() => setField(m.key, "")}>
              ganti
            </button>
          </div>
        ) : (
          <input
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] outline-none focus:border-blue-600 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
            placeholder={m.contoh}
            value={value}
            onChange={(e) => setField(m.key, e.target.value)}
          />
        )}
        <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{m.keterangan}</p>
      </label>
    );
  };

  return (
    <div className="space-y-4 p-4">
      <Judul>Langkah {nomor}: {labelKartu(item)}</Judul>
      {(item.fields_meta ?? []).map(renderField)}
      {aksi}
      {item.disabled && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Kartu ini dilewati (nonaktif).</p>}
    </div>
  );
}
