import ProjectTree from "./ProjectTree";
import type { TreeData } from "../kartu";

export default function StartScreen({
  project,
  lastTest,
  tree,
  onPilih,
  onOpen,
  onRefresh,
}: {
  project: string;
  lastTest?: { id: string; test: string };
  tree: TreeData | null;
  onPilih: (template: "test-api" | "api-database" | "kosong") => void;
  onOpen: (id: string, test?: string) => void;
  onRefresh: () => void;
}) {
  const templates = [
    { id: "test-api" as const, judul: "Test API", isi: "Login, kirim data, cek hasil." },
    { id: "api-database" as const, judul: "API + Database", isi: "Buat data lewat API, pastikan tersimpan." },
    { id: "kosong" as const, judul: "Mulai kosong", isi: "Susun sendiri dari awal." },
  ];
  return (
    <div className="mx-auto max-w-5xl px-8 pt-10 pb-16">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-[#e6e9ef]">Project: {project || "(belum ada)"}</h1>
        {lastTest && (
          <button
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[12.5px] text-slate-600 hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"
            onClick={() => onOpen(lastTest.id, lastTest.test)}
            title="Buka test terakhir"
            aria-label="Lanjutkan test terakhir"
          >
            Lanjutkan: <span className="font-semibold">{lastTest.test}</span>{" "}
            <span className="font-mono text-[11px] text-slate-400">{lastTest.id}</span>
          </button>
        )}
      </div>
      <p className="mt-3 text-[15px] text-slate-500 dark:text-[#9aa3b2]">
        Pilih contoh, lalu ganti isinya dengan data aplikasimu. Test disusun dari atas ke bawah.
      </p>
      <div className="mt-6 grid grid-cols-3 gap-4">
        {templates.map((t) => (
          <button
            key={t.id}
            onClick={() => onPilih(t.id)}
            className="rounded-xl border border-slate-200 bg-white p-5 text-left shadow-sm transition-shadow hover:shadow-md dark:border-[#2a2f3a] dark:bg-[#171a21]"
          >
            <div className="text-[15px] font-semibold text-slate-900 dark:text-[#e6e9ef]">{t.judul}</div>
            <div className="mt-1 text-[13px] text-slate-500 dark:text-[#9aa3b2]">{t.isi}</div>
          </button>
        ))}
      </div>

      <div className="mt-8">
        <h2 className="text-[13px] font-semibold uppercase tracking-wide text-slate-400 dark:text-[#6b7280]">Test explorer</h2>
        <div className="mt-2">
          {tree ? <ProjectTree tree={tree} onOpen={onOpen} onRefresh={onRefresh} /> : <p className="text-[13px] text-slate-400">Memuat…</p>}
        </div>
      </div>
    </div>
  );
}
