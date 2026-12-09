import type { KartuItem, TemplateField } from "../kartu";
import { labelKartu } from "./KartuCard";
import { tampilNilai, type LabelMap } from "../labels";
import ApiRequestPanel from "./ApiRequestPanel";

export interface Chip {
  nilai: string;
  tampil: string;
  jenis: "step" | "env";
}

/** Variabel Environment yang boleh dipakai di langkah tes. */
export interface EnvVar {
  name: string;
  type: "default" | "secret";
}

/** `${hasil}` / `@{hasil}` -> `hasil` (tampilan "Simpan ke variabel" tanpa ${ }). */
const lepasVar = (a: string) => a.replace(/^[@$]\{(.*)\}$/, "$1");
const bungkusVar = (v: string) => (/^[@$]\{/.test(v) ? v : `\${${v}}`);

/** Hasil langkah sebelumnya (bukan rahasia). */
function chipLangkah(items: KartuItem[], posSaya: number): Chip[] {
  const chips: Chip[] = [];
  for (const it of items) {
    if (it.kind === "card" && it.produce_label && (it.no ?? 0) < posSaya) {
      chips.push({ nilai: `@chip:${it.no}`, tampil: `${it.produce_label} (langkah ${it.no})`, jenis: "step" });
    }
  }
  return chips;
}

/**
 * Daftar "Sisipkan variable" untuk kolom biasa (URL, Path, Params, Body, SQL,
 * Locator, Assert): hasil langkah + variable Environment NON-secret.
 * Variable berjenis Secret TIDAK pernah muncul di sini (item 1.7 #2).
 * Kolom bertanda sumber "env" (mis. Alamat dasar) hanya menawarkan variable
 * Environment agar tidak terisi hasil langkah.
 */
export function chipsTersedia(items: KartuItem[], posSaya: number, envVars: EnvVar[], envOnly = false): Chip[] {
  const chips: Chip[] = [];
  if (!envOnly) chips.push(...chipLangkah(items, posSaya));
  for (const v of envVars) {
    if (v.type === "secret") continue;
    chips.push({ nilai: `@cfg:${v.name}`, tampil: v.name, jenis: "env" });
  }
  return chips;
}

/** Variabel untuk kolom password/token: hanya variable Environment bertipe Secret. */
export function chipsSecret(envVars: EnvVar[]): Chip[] {
  return envVars
    .filter((v) => v.type === "secret")
    .map((v) => ({ nilai: `@cfg:${v.name}`, tampil: v.name, jenis: "env" as const }));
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
  envVars,
  kwArgs,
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
  envVars: EnvVar[];
  kwArgs: Record<string, string[]>;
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
              value={(item.assign ?? []).map(lepasVar).join(" ")}
              onChange={(e) => onChange({ ...item, assign: e.target.value.split(/\s+/).filter(Boolean).map(bungkusVar) })}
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
    const chip = tampilNilai(value, labels, items).chip ? tampilNilai(value, labels, items).teks : null;
    if (m.type === "secret-env") {
      // Kolom password/token: HANYA variable Environment bertipe Secret.
      const opsi = chipsSecret(envVars);
      const opsiNama = opsi.map((o) => o.tampil);
      const nilaiTampil = value.startsWith("@cfg:") ? value.slice(5) : value;
      const sudahAda = !nilaiTampil || opsiNama.includes(nilaiTampil);
      return (
        <div key={m.key} className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">{m.label}</span>
          <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 font-mono text-[13px] tracking-widest text-slate-500 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#9aa3b2]">••••••</div>
          <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">{m.keterangan}</p>
          <select
            className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[12px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
            value={nilaiTampil}
            onChange={(e) => setField(m.key, e.target.value ? `@cfg:${e.target.value}` : "")}
          >
            <option value="">- pilih variable Secret dari Environment -</option>
            {opsi.map((o) => (
              <option key={o.nilai} value={o.tampil}>
                {o.tampil}
              </option>
            ))}
            {!sudahAda && <option value={nilaiTampil}>{nilaiTampil}</option>}
          </select>
          {opsi.length === 0 && (
            <p className="text-[12px] text-amber-600 dark:text-amber-300">Belum ada variable Secret. Tambahkan di layar Environment.</p>
          )}
        </div>
      );
    }
    if (m.type === "chips") {
      // Kolom biasa (URL/Path/Params/Body/SQL/Locator/Assert): hasil langkah +
      // variable Environment NON-secret. Sumber "env" = variable Environment saja.
      const chips = chipsTersedia(items, nomor, envVars, m.sumber === "env");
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

  if (item.template === "keyword") {
    const f = item.fields ?? {};
    const setF = (k: string, v: string) => onChange({ ...item, fields: { ...f, [k]: v } });
    const kw = (f.keyword ?? "").trim();
    const names = kwArgs[kw.toLowerCase()] ?? [];
    const argsArr = (f.args_csv ?? "").split(",").map((s) => s.trim());
    const setArg = (i: number, v: string) => {
      const next = [...argsArr];
      next[i] = v;
      setF("args_csv", next.map((x) => x ?? "").join(", "));
    };
    return (
      <div className="space-y-4 p-4">
        <Judul>Langkah {nomor}: Keyword bebas (lanjutan)</Judul>
        <label className="block space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Nama keyword</span>
          <input
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
            value={f.keyword ?? ""}
            onChange={(e) => setF("keyword", e.target.value)}
          />
        </label>
        <div className="space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Argumen</span>
          {names.length === 0 ? (
            <>
              <input
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-[12.5px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                placeholder="halo, dunia"
                value={f.args_csv ?? ""}
                onChange={(e) => setF("args_csv", e.target.value)}
              />
              <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Nama argumen belum dikenali dari Libdoc — pisahkan dengan koma.</p>
            </>
          ) : (
            names.map((n, i) => (
              <label key={i} className="block space-y-0.5">
                <span className="text-[11px] text-slate-400 dark:text-[#6b7280]">{n}</span>
                <input
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-1.5 font-mono text-[12.5px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                  value={argsArr[i] ?? ""}
                  onChange={(e) => setArg(i, e.target.value)}
                />
              </label>
            ))
          )}
        </div>
        <label className="block space-y-1">
          <span className="text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Simpan ke variabel</span>
          <input
            className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
            placeholder="hasil"
            value={lepasVar(f.assign ?? "")}
            onChange={(e) => setF("assign", e.target.value.trim() ? bungkusVar(e.target.value.trim()) : "")}
          />
        </label>
        {aksi}
        {item.disabled && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Kartu ini dilewati (nonaktif).</p>}
      </div>
    );
  }

  if (item.template === "api-request") {
    return (
      <div>
        <ApiRequestPanel item={item} items={items} envVars={envVars} onChange={onChange} />
        <div className="space-y-4 px-4 pb-4">
          {aksi}
          {item.disabled && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Kartu ini dilewati (nonaktif).</p>}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4 p-4">
      <Judul>Langkah {nomor}: {labelKartu(item)}</Judul>
      {(item.fields_meta ?? []).map(renderField)}
      {aksi}
      {item.disabled && <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Kartu ini dilewati (nonaktif).</p>}
    </div>
  );
}
