export default function StartScreen({
  files,
  onPilih,
  onBuka,
}: {
  files: { id: string; name: string }[];
  onPilih: (template: "test-api" | "api-database" | "kosong") => void;
  onBuka: (id: string) => void;
}) {
  const templates = [
    { id: "test-api" as const, judul: "Test API", isi: "Login, kirim data, cek hasil." },
    { id: "api-database" as const, judul: "API + Database", isi: "Buat data lewat API, pastikan tersimpan." },
    { id: "kosong" as const, judul: "Mulai kosong", isi: "Susun sendiri dari awal." },
  ];
  return (
    <div className="mx-auto max-w-4xl px-8 pt-16">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-[#e6e9ef]">Mau mengetes apa?</h1>
      <p className="mt-3 text-[15px] text-slate-500 dark:text-[#9aa3b2]">
        Pilih contoh, lalu ganti isinya dengan data aplikasimu. Test disusun dari atas ke bawah.
      </p>
      <div className="mt-8 grid grid-cols-3 gap-4">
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

      <div className="mt-10">
        <h2 className="text-[13px] font-semibold uppercase tracking-wide text-slate-400 dark:text-[#6b7280]">
          Buka file yang sudah ada
        </h2>
        {files.length === 0 ? (
          <p className="mt-2 text-[13px] text-slate-400 dark:text-[#6b7280]">Belum ada file di tests/.</p>
        ) : (
          <div className="mt-2 grid grid-cols-2 gap-2">
            {files.map((f) => (
              <button
                key={f.id}
                onClick={() => onBuka(f.id)}
                className="truncate rounded-lg border border-slate-200 bg-white px-3 py-2 text-left font-mono text-[12.5px] text-slate-700 hover:border-blue-400 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"
                title={f.id}
              >
                {f.id}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
