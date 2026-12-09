import { useState } from "react";
import { api, type EnvData, type EnvItem } from "../kartu";

const DB_TYPES = ["sqlite", "postgresql", "mysql", "sqlserver"];
const DB_LABEL: Record<string, string> = {
  sqlite: "SQLite",
  postgresql: "PostgreSQL",
  mysql: "MySQL",
  sqlserver: "SQL Server",
};

export default function EnvironmentScreen({
  project,
  data,
  onSaved,
}: {
  project: string;
  data: EnvData;
  onSaved: (d: EnvData) => void;
}) {
  const [envs, setEnvs] = useState<EnvItem[]>(data.environments);
  const [sel, setSel] = useState(() => {
    const i = data.environments.findIndex((e) => e.name === data.active);
    return i >= 0 ? i : 0;
  });
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const cur = envs[sel];
  // "Dipilih = aktif": environment yang sedang dibuka adalah yang aktif dipakai run.
  const aktif = cur?.name ?? "";

  const ubah = (patch: Partial<EnvItem>) => setEnvs((prev) => prev.map((e, i) => (i === sel ? { ...e, ...patch } : e)));
  const setVar = (vi: number, patch: Partial<{ name: string; value: string; type: "default" | "secret" }>) =>
    ubah({ variables: cur.variables.map((v, i) => (i === vi ? { ...v, ...patch } : v)) });
  const setDb = (patch: Partial<EnvItem["database"]>) => ubah({ database: { ...cur.database, ...patch } });

  const simpan = async () => {
    try {
      const d = await api.saveEnvironments(project, aktif, envs);
      setStatus("Environment tersimpan");
      setError("");
      onSaved(d);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const secretNames = cur ? cur.variables.filter((v) => v.type === "secret" && v.name).map((v) => v.name) : [];
  const isSqlite = (cur?.database.type ?? "") === "sqlite";

  return (
    <div className="mx-auto max-w-5xl px-6 pt-6 pb-16">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-[#e6e9ef]">Environment</h1>
        <div className="flex items-center gap-3">
          {status && <span className="text-[12px] text-emerald-600 dark:text-emerald-300">{status}</span>}
          {error && <span className="text-[12px] text-red-500">{error}</span>}
          <button className="rounded-lg bg-blue-600 px-3.5 py-1.5 text-[13px] font-medium text-white hover:bg-blue-700" onClick={() => void simpan()}>
            Save
          </button>
        </div>
      </div>
      <p className="mt-2 text-[13px] text-slate-500 dark:text-[#9aa3b2]">
        Satu environment = satu target tes (Dev, UAT, dan seterusnya). Environment yang <b>dipilih</b> di bawah adalah yang
        <b> aktif</b> dipakai saat tes jalan. Langkah tes memakai nama variabelnya, bukan nilainya.
      </p>

      <div className="mt-4 flex flex-wrap gap-2">
        {envs.map((e, i) => (
          <button
            key={i}
            onClick={() => setSel(i)}
            title="Klik untuk memilih dan menjadikan environment aktif"
            className={`rounded-full border px-3.5 py-1.5 text-[13px] ${i === sel ? "border-blue-600 bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300" : "border-slate-200 bg-white text-slate-600 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"}`}
          >
            {i === sel ? "● " : "○ "}
            {e.name || "(tanpa nama)"}
            {e.warning ? " · hati-hati" : ""}
            {i === sel ? " · aktif" : ""}
          </button>
        ))}
        <button
          className="rounded-full border border-dashed border-slate-300 px-3.5 py-1.5 text-[13px] text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]"
          onClick={() => {
            const nm = window.prompt("Nama environment baru:", "Staging");
            if (!nm) return;
            setEnvs((p) => [...p, { name: nm, warning: nm.toLowerCase().includes("uat") || nm.toLowerCase().includes("stag"), variables: [], database: {} }]);
            setSel(envs.length);
          }}
        >
          + New Environment
        </button>
      </div>

      {cur && (
        <div className="mt-6 space-y-6">
          <section className="space-y-2">
            <label className="block text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Environment name</label>
            <input
              className="w-full max-w-md rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
              value={cur.name}
              onChange={(e) => ubah({ name: e.target.value })}
            />
            <div className="pt-1 text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Tag</div>
            <div className="flex gap-2">
              <button
                className={`rounded-full border px-3 py-1.5 text-[12.5px] ${!cur.warning ? "border-blue-600 bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300" : "border-slate-200 bg-white dark:border-[#2a2f3a] dark:bg-[#171a21]"}`}
                onClick={() => ubah({ warning: false })}
              >
                {!cur.warning ? "✓ " : ""}Default
              </button>
              <button
                className={`rounded-full border px-3 py-1.5 text-[12.5px] ${cur.warning ? "border-amber-500 bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300" : "border-slate-200 bg-white dark:border-[#2a2f3a] dark:bg-[#171a21]"}`}
                onClick={() => ubah({ warning: true })}
              >
                {cur.warning ? "✓ " : ""}UAT / staging (hati-hati)
              </button>
            </div>
            <p className="text-[12px] text-slate-400 dark:text-[#6b7280]">Environment bertanda hati-hati meminta konfirmasi sebelum tes jalan.</p>
          </section>

          <section>
            <h2 className="text-[15px] font-semibold text-slate-900 dark:text-[#e6e9ef]">Variable</h2>
            <div data-testid="var-head" className="mt-1 grid grid-cols-[1fr_1fr_140px_40px] gap-2 text-[11px] uppercase tracking-wide text-slate-400">
              <span>Name</span>
              <span>Value</span>
              <span>Type</span>
              <span />
            </div>
            {cur.variables.map((v, vi) => (
              <div key={vi} className="mt-1 grid grid-cols-[1fr_1fr_140px_40px] items-center gap-2">
                <input
                  className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                  value={v.name}
                  placeholder="nama_variabel"
                  onChange={(e) => setVar(vi, { name: e.target.value })}
                />
                {v.type === "secret" ? (
                  <input
                    className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 font-mono tracking-widest text-slate-500 dark:border-[#2a2f3a] dark:bg-[#0f1115]"
                    type="password"
                    placeholder="nilai disimpan di .env.local"
                    value={v.value ?? ""}
                    onChange={(e) => setVar(vi, { value: e.target.value })}
                  />
                ) : (
                  <input
                    className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                    value={v.value ?? ""}
                    onChange={(e) => setVar(vi, { value: e.target.value })}
                  />
                )}
                <select
                  className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-[12.5px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
                  value={v.type}
                  onChange={(e) => setVar(vi, { type: e.target.value as "default" | "secret" })}
                >
                  <option value="default">Default</option>
                  <option value="secret">Secret</option>
                </select>
                <button className="text-slate-400 hover:text-red-500" onClick={() => ubah({ variables: cur.variables.filter((_, i) => i !== vi) })}>×</button>
              </div>
            ))}
            <button
              className="mt-2 rounded-lg border border-dashed border-slate-300 px-3 py-1.5 text-[12.5px] text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]"
              onClick={() => ubah({ variables: [...cur.variables, { name: "", value: "", type: "default" }] })}
            >
              + Add variable
            </button>
            <p className="mt-2 text-[12px] text-slate-400 dark:text-[#6b7280]">
              Variable berjenis Secret disimpan di komputermu (file .env.local), tampil sebagai titik, dan tidak masuk file tes, log, atau laporan.
              Secret hanya bisa dipasang di kolom password/token, bukan di URL, Path, Params, Body, SQL, Locator, atau Assert.
            </p>
          </section>

          <section>
            <h2 className="text-[15px] font-semibold text-slate-900 dark:text-[#e6e9ef]">Database connection</h2>
            <label className="mt-2 block text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Connection name</label>
            <input
              className="w-full max-w-md rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
              value={cur.database.name ?? ""}
              onChange={(e) => setDb({ name: e.target.value })}
            />
            <div className="mt-2 text-[13px] font-medium text-slate-700 dark:text-[#c9d0da]">Database type</div>
            <div className="mt-1 flex flex-wrap gap-2">
              {DB_TYPES.map((d) => (
                <button
                  key={d}
                  className={`rounded-full border px-3 py-1.5 text-[12.5px] ${cur.database.type === d ? "border-blue-600 bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300" : "border-slate-200 bg-white dark:border-[#2a2f3a] dark:bg-[#171a21]"}`}
                  onClick={() => setDb(d === "sqlite" ? { type: d, host: "", port: "", user: "", password_secret: "" } : { type: d })}
                >
                  {cur.database.type === d ? "✓ " : ""}
                  {DB_LABEL[d]}
                </button>
              ))}
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2">
              <label className="block col-span-2 sm:col-span-1">
                <span className="text-[12px] text-slate-500 dark:text-[#9aa3b2]">{isSqlite ? "File database" : "Database name"}</span>
                <input
                  className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                  placeholder={isSqlite ? "examples/appdata/demo.db" : "nama_database"}
                  value={cur.database.database ?? ""}
                  onChange={(e) => setDb({ database: e.target.value })}
                />
              </label>
              {!isSqlite && (
                <>
                  <label className="block">
                    <span className="text-[12px] text-slate-500 dark:text-[#9aa3b2]">Host</span>
                    <input
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                      value={cur.database.host ?? ""}
                      onChange={(e) => setDb({ host: e.target.value })}
                    />
                  </label>
                  <label className="block">
                    <span className="text-[12px] text-slate-500 dark:text-[#9aa3b2]">Port</span>
                    <input
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                      value={cur.database.port ?? ""}
                      onChange={(e) => setDb({ port: e.target.value })}
                    />
                  </label>
                  <label className="block">
                    <span className="text-[12px] text-slate-500 dark:text-[#9aa3b2]">User</span>
                    <input
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
                      value={cur.database.user ?? ""}
                      onChange={(e) => setDb({ user: e.target.value })}
                    />
                  </label>
                  <label className="block">
                    <span className="text-[12px] text-slate-500 dark:text-[#9aa3b2]">Password (dari Secret)</span>
                    <select
                      className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
                      value={cur.database.password_secret ?? ""}
                      onChange={(e) => setDb({ password_secret: e.target.value })}
                    >
                      <option value="">- pilih variable Secret -</option>
                      {secretNames.map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  </label>
                </>
              )}
            </div>
            {isSqlite && (
              <p className="mt-1 text-[12px] text-slate-400 dark:text-[#6b7280]">SQLite memakai satu file lokal — tidak perlu Host, Port, User, atau Password.</p>
            )}
          </section>

          <section>
            <h2 className="text-[15px] font-semibold text-slate-900 dark:text-[#e6e9ef]">Runtime variables</h2>
            <p className="mt-1 text-[13px] text-slate-400 dark:text-[#6b7280]">
              Belum ada. Nilai dari response, database, atau halaman muncul di sini saat tes jalan dan dibuang setelah selesai.
            </p>
          </section>
        </div>
      )}
    </div>
  );
}
