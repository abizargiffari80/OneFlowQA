import { useState } from "react";
import type { KartuItem } from "../kartu";
import { chipsSecret, chipsTersedia, type EnvVar } from "./KartuPanel";

type Row = { k: string; v: string };
interface ApiCfg {
  method: string;
  url: string;
  path: string;
  timeout: string;
  params: Row[];
  headers: Row[];
  auth: { type: string; token?: string; user?: string; password?: string; key_name?: string; key_value?: string };
  body: { type: string; text?: string };
  extract: { from: string; var: string }[];
  assert: { status?: string; contains?: string };
}

const EMPTY: ApiCfg = {
  method: "GET",
  url: "",
  path: "",
  timeout: "10s",
  params: [],
  headers: [],
  auth: { type: "none" },
  body: { type: "none", text: "" },
  extract: [],
  assert: {},
};

const TABS = ["Permintaan", "Params", "Header", "Auth", "Body", "Extract", "Assert Response"] as const;
type Tab = (typeof TABS)[number];

const METHOD = ["GET", "POST", "PUT", "PATCH", "DELETE"];
const AUTH_LABEL: Record<string, string> = {
  none: "Tanpa",
  token: "Token dari login",
  basic: "Basic",
  apikey: "API key",
};
const BODY_LABEL: Record<string, string> = { none: "Tanpa", json: "JSON", form: "Form", text: "Teks" };

function ChipRow({ chips, onPick }: { chips: { nilai: string; tampil: string }[]; onPick: (v: string) => void }) {
  return (
    <div className="flex flex-wrap items-center gap-1.5 pt-1 text-[12px] text-slate-400 dark:text-[#6b7280]">
      <span>Sisipkan variable:</span>
      {chips.length === 0 && <span className="italic">belum ada variable</span>}
      {chips.map((c) => (
        <button
          key={c.nilai}
          className="rounded-full border border-slate-200 bg-white px-2.5 py-0.5 text-[12px] text-slate-600 hover:border-blue-400 hover:text-blue-600 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"
          onClick={() => onPick(c.nilai)}
        >
          {c.tampil}
        </button>
      ))}
    </div>
  );
}

const inputCls =
  "w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]";
const labelCls = "text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]";
const pitCls = (on: boolean) =>
  `rounded-full border px-3 py-1.5 text-[12.5px] ${
    on
      ? "border-blue-600 bg-blue-600 text-white dark:border-blue-500 dark:bg-blue-500/20 dark:text-blue-200"
      : "border-slate-200 bg-white text-slate-700 hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
  }`;

export default function ApiRequestPanel({
  item,
  items,
  envVars,
  onChange,
}: {
  item: KartuItem;
  items: KartuItem[];
  envVars: EnvVar[];
  onChange: (next: KartuItem) => void;
}) {
  const nomor = item.no ?? 0;
  const [tab, setTab] = useState<Tab>("Permintaan");

  const cfg: ApiCfg = (() => {
    try {
      const o = JSON.parse(item.fields?.cfg || "{}");
      return {
        ...EMPTY,
        ...o,
        auth: { ...EMPTY.auth, ...(o.auth || {}) },
        body: { ...EMPTY.body, ...(o.body || {}) },
        assert: { ...(o.assert || {}) },
        params: o.params || [],
        headers: o.headers || [],
        extract: o.extract || [],
      };
    } catch {
      return { ...EMPTY };
    }
  })();
  const save = (patch: Partial<ApiCfg>) =>
    onChange({ ...item, fields: { ...item.fields, cfg: JSON.stringify({ ...cfg, ...patch }) } });

  const chipsBiasa = chipsTersedia(items, nomor, envVars, false);
  const chipsStep = chipsTersedia(items, nomor, [], false);
  const chipsRahasia = chipsSecret(envVars);

  const rowEditor = (
    rows: Row[],
    setRows: (r: Row[]) => void,
    kLabel: string,
    vLabel: string,
    chipForValue?: { nilai: string; tampil: string }[],
  ) => (
    <div className="space-y-1">
      <div className="grid grid-cols-[1fr_1fr_32px] gap-2 text-[11px] uppercase tracking-wide text-slate-400">
        <span>{kLabel}</span>
        <span>{vLabel}</span>
        <span />
      </div>
      {rows.map((r, i) => (
        <div key={i} className="grid grid-cols-[1fr_1fr_32px] items-center gap-2">
          <input className={inputCls} value={r.k} placeholder="nama" onChange={(e) => setRows(rows.map((x, j) => (i === j ? { ...x, k: e.target.value } : x)))} />
          <input className={inputCls} value={r.v} placeholder="nilai" onChange={(e) => setRows(rows.map((x, j) => (i === j ? { ...x, v: e.target.value } : x)))} />
          <button className="text-slate-400 hover:text-red-500" onClick={() => setRows(rows.filter((_, j) => j !== i))}>
            ×
          </button>
        </div>
      ))}
      <button className="rounded-lg border border-dashed border-slate-300 px-3 py-1 text-[12px] text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]" onClick={() => setRows([...rows, { k: "", v: "" }])}>
        + Tambah baris
      </button>
      {chipForValue && <ChipRow chips={chipForValue} onPick={(v) => setRows([...rows, { k: "", v }])} />}
    </div>
  );

  return (
    <div className="space-y-3 p-4">
      <h3 className="sticky top-0 z-10 -mx-4 -mt-4 mb-3 border-b border-slate-200 bg-white px-4 py-3 text-[15px] font-semibold text-slate-900 dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]">
        Langkah {nomor}: Kirim permintaan API
      </h3>

      <div className="flex flex-wrap gap-1.5">
        {TABS.map((t) => (
          <button key={t} className={pitCls(tab === t)} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>

      {tab === "Permintaan" && (
        <div className="space-y-3">
          <div className="space-y-1">
            <span className={labelCls}>Method</span>
            <div className="flex flex-wrap gap-2">
              {METHOD.map((m) => (
                <button key={m} className={pitCls(cfg.method === m)} onClick={() => save({ method: m })}>
                  {m}
                </button>
              ))}
            </div>
          </div>
          <label className="block space-y-1">
            <span className={labelCls}>URL (dari Environment atau tulis langsung)</span>
            <input className={inputCls} value={cfg.url} placeholder="alamat_server" onChange={(e) => save({ url: e.target.value })} />
            <ChipRow chips={chipsBiasa} onPick={(v) => save({ url: cfg.url + v })} />
          </label>
          <label className="block space-y-1">
            <span className={labelCls}>Path</span>
            <input className={inputCls} value={cfg.path} placeholder="/orders/{{order_id}}" onChange={(e) => save({ path: e.target.value })} />
            <ChipRow chips={chipsBiasa} onPick={(v) => save({ path: cfg.path + v })} />
          </label>
          <label className="block space-y-1">
            <span className={labelCls}>Timeout</span>
            <input className={inputCls} value={cfg.timeout} placeholder="10s" onChange={(e) => save({ timeout: e.target.value })} />
          </label>
        </div>
      )}

      {tab === "Params" && rowEditor(cfg.params, (r) => save({ params: r }), "Nama", "Nilai", chipsBiasa)}
      {tab === "Header" && rowEditor(cfg.headers, (r) => save({ headers: r }), "Nama", "Nilai", chipsBiasa)}

      {tab === "Auth" && (
        <div className="space-y-3">
          <div className="space-y-1">
            <span className={labelCls}>Jenis auth</span>
            <div className="flex flex-wrap gap-2">
              {Object.entries(AUTH_LABEL).map(([k, v]) => (
                <button key={k} className={pitCls(cfg.auth.type === k)} onClick={() => save({ auth: { ...cfg.auth, type: k } })}>
                  {v}
                </button>
              ))}
            </div>
          </div>
          {cfg.auth.type === "token" && (
            <label className="block space-y-1">
              <span className={labelCls}>Token (hasil langkah login)</span>
              <input className={inputCls} value={cfg.auth.token ?? ""} placeholder="{{Token login}}" onChange={(e) => save({ auth: { ...cfg.auth, token: e.target.value } })} />
              <ChipRow chips={chipsStep} onPick={(v) => save({ auth: { ...cfg.auth, token: v } })} />
            </label>
          )}
          {cfg.auth.type === "basic" && (
            <>
              <label className="block space-y-1">
                <span className={labelCls}>User</span>
                <input className={inputCls} value={cfg.auth.user ?? ""} onChange={(e) => save({ auth: { ...cfg.auth, user: e.target.value } })} />
                <ChipRow chips={chipsBiasa} onPick={(v) => save({ auth: { ...cfg.auth, user: (cfg.auth.user ?? "") + v } })} />
              </label>
              <label className="block space-y-1">
                <span className={labelCls}>Password (dari Secret)</span>
                <input className={inputCls} value={cfg.auth.password ?? ""} type="password" onChange={(e) => save({ auth: { ...cfg.auth, password: e.target.value } })} />
                <ChipRow chips={chipsRahasia} onPick={(v) => save({ auth: { ...cfg.auth, password: v } })} />
              </label>
            </>
          )}
          {cfg.auth.type === "apikey" && (
            <>
              <label className="block space-y-1">
                <span className={labelCls}>Nama header kunci</span>
                <input className={inputCls} value={cfg.auth.key_name ?? ""} placeholder="X-Api-Key" onChange={(e) => save({ auth: { ...cfg.auth, key_name: e.target.value } })} />
              </label>
              <label className="block space-y-1">
                <span className={labelCls}>Nilai kunci (dari Secret)</span>
                <input className={inputCls} value={cfg.auth.key_value ?? ""} type="password" onChange={(e) => save({ auth: { ...cfg.auth, key_value: e.target.value } })} />
                <ChipRow chips={chipsRahasia} onPick={(v) => save({ auth: { ...cfg.auth, key_value: v } })} />
              </label>
            </>
          )}
        </div>
      )}

      {tab === "Body" && (
        <div className="space-y-3">
          <div className="space-y-1">
            <span className={labelCls}>Jenis body</span>
            <div className="flex flex-wrap gap-2">
              {Object.entries(BODY_LABEL).map(([k, v]) => (
                <button key={k} className={pitCls(cfg.body.type === k)} onClick={() => save({ body: { ...cfg.body, type: k } })}>
                  {v}
                </button>
              ))}
            </div>
          </div>
          {cfg.body.type !== "none" && (
            <label className="block space-y-1">
              <span className={labelCls}>{cfg.body.type === "form" ? "Isi (nama=nilai&…)" : cfg.body.type === "json" ? "Isi JSON" : "Isi teks"}</span>
              <textarea
                className={`${inputCls} min-h-[120px] font-mono`}
                value={cfg.body.text ?? ""}
                placeholder={cfg.body.type === "json" ? '{"product": "Buku"}' : cfg.body.type === "form" ? "nama=Buku&jumlah=1" : "teks bebas"}
                onChange={(e) => save({ body: { ...cfg.body, text: e.target.value } })}
              />
              <ChipRow chips={chipsBiasa} onPick={(v) => save({ body: { ...cfg.body, text: (cfg.body.text ?? "") + v } })} />
            </label>
          )}
        </div>
      )}

      {tab === "Extract" && (
        <div className="space-y-1">
          <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Ambil nilai dari respons ke variabel. Contoh: body.data.id, header.Location, status.</p>
          {cfg.extract.map((e, i) => (
            <div key={i} className="grid grid-cols-[1fr_1fr_32px] items-center gap-2">
              <input className={inputCls} value={e.from} placeholder="json.data.id" onChange={(ev) => save({ extract: cfg.extract.map((x, j) => (i === j ? { ...x, from: ev.target.value } : x)) })} />
              <input className={inputCls} value={e.var} placeholder="order_id" onChange={(ev) => save({ extract: cfg.extract.map((x, j) => (i === j ? { ...x, var: ev.target.value } : x)) })} />
              <button className="text-slate-400 hover:text-red-500" onClick={() => save({ extract: cfg.extract.filter((_, j) => j !== i) })}>
                ×
              </button>
            </div>
          ))}
          <button className="rounded-lg border border-dashed border-slate-300 px-3 py-1 text-[12px] text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]" onClick={() => save({ extract: [...cfg.extract, { from: "", var: "" }] })}>
            + Tambah extract
          </button>
        </div>
      )}

      {tab === "Assert Response" && (
        <div className="space-y-3">
          <label className="block space-y-1">
            <span className={labelCls}>Status code yang diharapkan</span>
            <input className={inputCls} value={cfg.assert.status ?? ""} placeholder="200" onChange={(e) => save({ assert: { ...cfg.assert, status: e.target.value } })} />
          </label>
          <label className="block space-y-1">
            <span className={labelCls}>Body harus memuat teks</span>
            <input className={inputCls} value={cfg.assert.contains ?? ""} placeholder="CREATED" onChange={(e) => save({ assert: { ...cfg.assert, contains: e.target.value } })} />
            <ChipRow chips={chipsBiasa} onPick={(v) => save({ assert: { ...cfg.assert, contains: (cfg.assert.contains ?? "") + v } })} />
          </label>
        </div>
      )}
    </div>
  );
}
