import type { KartuTemplate } from "../kartu";

export default function PaletteAntara({
  templates,
  onPilih,
  onTutup,
}: {
  templates: Record<string, KartuTemplate>;
  onPilih: (template: string) => void;
  onTutup: () => void;
}) {
  const kategori = ["API", "Database", "Web", "Pemeriksaan", "Lanjutan"];
  return (
    <div className="my-2 rounded-xl border border-blue-200 bg-blue-50/60 p-3 dark:border-blue-500/30 dark:bg-blue-500/5">
      <div className="mb-2 text-[11px] uppercase tracking-wide text-slate-400 dark:text-[#6b7280]">
        Tambah langkah
      </div>
      <div className="flex flex-wrap gap-2">
        {kategori.map((k) =>
          Object.entries(templates)
            .filter(([, t]) => t.kategori === k)
            .map(([id, t]) => (
              <button
                key={id}
                onClick={() => onPilih(id)}
                className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-left text-[12.5px] hover:border-blue-500 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da] dark:hover:border-blue-500"
              >
                <div className="font-medium text-slate-800 dark:text-[#e6e9ef]">{t.label}</div>
                <div className="text-[11px] text-slate-400 dark:text-[#6b7280]">{k}</div>
              </button>
            )),
        )}
      </div>
      <button className="mt-2 text-[12px] text-slate-400 hover:text-slate-600 dark:text-[#6b7280]" onClick={onTutup}>
        batal
      </button>
    </div>
  );
}
