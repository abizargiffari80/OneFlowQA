import { useCallback, useEffect, useRef, useState } from "react";
import {
  DndContext,
  PointerSensor,
  closestCenter,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import { restrictToVerticalAxis } from "@dnd-kit/modifiers";
import { SortableContext, useSortable, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";

import type { KartuItem, KartuTemplate } from "./kartu";
import { ApiError, api } from "./kartu";
import type { LabelMap } from "./labels";
import type { EnvData, ProjectsInfo, TreeData } from "./kartu";
import EnvironmentScreen from "./components/EnvironmentScreen";
import StartScreen from "./components/StartScreen";
import KartuCard from "./components/KartuCard";
import KartuPanel from "./components/KartuPanel";
import PaletteAntara from "./components/PaletteAntara";
import CodeTab from "./components/CodeTab";

function SortableKartu({
  item,
  items,
  labels,
  index,
  selected,
  onSelect,
}: {
  item: KartuItem;
  items: KartuItem[];
  labels: LabelMap;
  index: number;
  selected: boolean;
  onSelect: () => void;
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: index,
    disabled: item.kind === "code",
  });
  const draggable = item.kind !== "code";
  return (
    <div ref={setNodeRef} style={{ transform: CSS.Transform.toString(transform), transition }}>
      <KartuCard
        item={item}
        items={items}
        labels={labels}
        selected={selected}
        draggable={draggable}
        onClick={onSelect}
        dragHandleProps={draggable ? { ...attributes, ...listeners } : undefined}
        isDragging={isDragging}
      />
    </div>
  );
}

function TombolTambah({ onClick, big = false }: { onClick: () => void; big?: boolean }) {
  if (big) {
    return (
      <button
        onClick={onClick}
        className="w-full rounded-xl border-2 border-dashed border-slate-300 px-4 py-6 text-[14px] font-medium text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2] dark:hover:border-blue-500 dark:hover:text-blue-300"
      >
        + Tambah langkah pertama
      </button>
    );
  }
  return (
    <div className="flex justify-center py-1">
      <button
        onClick={onClick}
        aria-label="Tambah langkah di sini"
        className="h-8 w-8 rounded-full border border-dashed border-slate-300 bg-white text-slate-400 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:bg-[#171a21] dark:text-[#6b7280] dark:hover:border-blue-500 dark:hover:text-blue-300"
      >
        +
      </button>
    </div>
  );
}

export default function App() {
  const [tema, setTema] = useState<"terang" | "gelap">("terang");
  const [layar, setLayar] = useState<"awal" | "builder" | "env">("awal");
  const [envData, setEnvData] = useState<EnvData | null>(null);
  const [siap, setSiap] = useState(false);
  const [templates, setTemplates] = useState<Record<string, KartuTemplate>>({});
  const [kwArgs, setKwArgs] = useState<Record<string, string[]>>({});
  const [projectsInfo, setProjectsInfo] = useState<ProjectsInfo | null>(null);
  const [activeProject, setActiveProject] = useState("");
  const [tree, setTree] = useState<TreeData | null>(null);
  const [labels, setLabels] = useState<LabelMap>({});

  const [fileId, setFileId] = useState<string | null>(null);
  const [tests, setTests] = useState<string[]>([]);
  const [testName, setTestName] = useState<string>("");
  const [items, setItems] = useState<KartuItem[]>([]);
  const [text, setText] = useState<string>("");
  const [sha, setSha] = useState<string>("");
  const [selected, setSelected] = useState<number | null>(null);
  const [paletteAt, setPaletteAt] = useState<number | null>(null);
  const [tab, setTab] = useState<"visual" | "code">("visual");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [konflik, setKonflik] = useState<null | (() => void)>(null);
  const [kodeVersi, setKodeVersi] = useState(0);
  const [panelBuka, setPanelBuka] = useState(false); // drawer < lg

  const undoStack = useRef<string[]>([]);
  const redoStack = useRef<string[]>([]);
  const [, setRiwayatVersi] = useState(0);
  const drafts = useRef<Record<string, string>>({});
  const debounceRef = useRef<number | null>(null);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));
  const adaDraft = fileId ? drafts.current[fileId] !== undefined : false;

  useEffect(() => {
    document.documentElement.classList.toggle("dark", tema === "gelap");
  }, [tema]);

  const muatProject = useCallback(async (proj: string) => {
    const [t, lb, envs, tr] = await Promise.all([api.templates(), api.labels(proj), api.environments(proj), api.tree(proj)]);
    setTemplates(t.templates);
    setLabels(lb);
    setEnvData(envs);
    setTree(tr);
  }, []);

  const refreshTree = useCallback(async () => {
    if (!activeProject) return;
    try {
      setTree(await api.tree(activeProject));
    } catch {
      /* biarkan */
    }
  }, [activeProject]);

  useEffect(() => {
    api
      .ambilSesi()
      .then(() => api.projects())
      .then(async (pi) => {
        setProjectsInfo(pi);
        const proj = pi.active || pi.projects[0]?.name || "examples";
        setActiveProject(proj);
        await muatProject(proj);
        setSiap(true);
      })
      .catch((e: Error) => setError(`Gagal memuat studio: ${e.message}`));
  }, [muatProject]);

  const terapkan = useCallback(
    (data: Awaited<ReturnType<typeof api.muat>>, id: string, test: string, resetSelection: boolean) => {
      setFileId(id);
      setTests(data.tests);
      setTestName(test);
      setItems(data.items);
      setText(data.text);
      setSha(data.sha256);
      setKonflik(null);
      setError("");
      setSelected((s) => (resetSelection ? null : s !== null && s < data.items.length ? s : null));
    },
    [],
  );

  const muatKatalog = useCallback(async (id: string) => {
    try {
      const cat = await api.keywords(id);
      const map: Record<string, string[]> = {};
      for (const lib of cat) for (const kw of lib.keywords ?? []) map[kw.name.toLowerCase()] = kw.args;
      setKwArgs(map);
    } catch {
      setKwArgs({});
    }
  }, []);

  const muat = useCallback(
    async (id: string, test: string) => {
      const data = await api.muat(id, test);
      terapkan(data, id, test, true);
      void muatKatalog(id);
      undoStack.current = [];
      redoStack.current = [];
      setRiwayatVersi((v) => v + 1);
    },
    [terapkan, muatKatalog],
  );

  const muatUlang = useCallback(async () => {
    if (fileId && testName) {
      const data = await api.muat(fileId, testName);
      terapkan(data, fileId, testName, false);
      setRiwayatVersi((v) => v + 1);
    }
  }, [fileId, testName, terapkan]);

  const buatDanBuka = useCallback(
    async (template: "test-api" | "api-database" | "kosong") => {
      const nama = window.prompt("Nama test (tanpa folder, akhiri .robot):", "test_saya.robot");
      if (!nama) return;
      const bersih = nama.trim().replace(/[^A-Za-z0-9_.-]/g, "_").replace(/^_+/, "");
      if (!bersih) return;
      const dasar = bersih.endsWith(".robot") ? bersih : `${bersih}.robot`;
      const id = activeProject ? `${activeProject}/${dasar}` : dasar;
      try {
        await api.buatFile(id, template);
        await refreshTree();
        const data = await api.muat(id, "Test Baru");
        setLayar("builder");
        setTab("visual");
        terapkan(data, id, data.tests[0] ?? "Test Baru", true);
        undoStack.current = [];
        redoStack.current = [];
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [terapkan, activeProject, refreshTree],
  );

  const bukaFile = useCallback(
    async (id: string, test?: string) => {
      try {
        const data = await api.muat(id, "");
        const t = test ?? data.tests[0] ?? "";
        setLayar("builder");
        setTab("visual");
        setStatus("");
        if (t) await muat(id, t);
        else terapkan(data, id, "", true);
        void api.setLastTest(activeProject, id, t);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [muat, terapkan, activeProject],
  );

  const kembali = () => {
    if (adaDraft && !window.confirm("Ada perubahan di tab Code yang belum disimpan. Tetap kembali?")) return;
    void refreshTree();
    setLayar("awal");
    setStatus("");
    setError("");
  };

  const gantiProject = useCallback(
    async (name: string) => {
      setActiveProject(name);
      setLayar("awal");
      try {
        const pi = await api.setActiveProject(name);
        setProjectsInfo(pi);
        await muatProject(name);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      }
    },
    [muatProject],
  );

  const bukaFolderProject = useCallback(async () => {
    const name = window.prompt("Nama project:", "project_baru");
    if (!name) return;
    const root = window.prompt("Path folder project (di luar repo):", "C:\\path\\ke\\project");
    if (!root) return;
    try {
      const pi = await api.openProject(name, root);
      setProjectsInfo(pi);
      setActiveProject(name);
      setLayar("awal");
      await muatProject(name);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }, [muatProject]);

  const jalankan = useCallback(
    async (op: (force: boolean) => Promise<unknown>, deskripsi: string) => {
      if (!fileId || !testName) return;
      const sebelum = items;
      try {
        const cur = await api.muat(fileId, testName);
        undoStack.current.push(cur.text);
        redoStack.current = [];
        await op(false);
        await muatUlang();
        setStatus(`${deskripsi} — tersimpan`);
      } catch (e) {
        if (e instanceof ApiError && e.status === 409) {
          setKonflik(() => () => {
            void (async () => {
              try {
                await op(true);
                await muatUlang();
                setStatus(`${deskripsi} — ditimpa`);
                setKonflik(null);
              } catch (e2) {
                setError(e2 instanceof Error ? e2.message : String(e2));
              }
            })();
          });
          setError("File berubah di luar studio. Pilih muat ulang atau timpa.");
        } else {
          setItems(sebelum);
          setError(e instanceof Error ? e.message : String(e));
        }
      }
    },
    [fileId, testName, items, muatUlang],
  );

  /** Simpan suntingan field tanpa memuat ulang model (A1: jangan clobber saat mengetik). */
  const simpanDiam = (op: () => Promise<{ sha256: string }>, deskripsi: string) => {
    if (debounceRef.current) window.clearTimeout(debounceRef.current);
    debounceRef.current = window.setTimeout(() => {
      op()
        .then((r) => {
          setSha(r.sha256);
          setStatus(`${deskripsi} \u2014 tersimpan`);
          setError("");
        })
        .catch((e) => setError(e instanceof Error ? e.message : String(e)));
    }, 500);
  };

  /** Perubahan dari panel: kartu (fields) atau baris (keyword/args). */
  const ubahItem = (index: number, next: KartuItem) => {
    setItems((prev) => prev.map((it, i) => (i === index ? next : it)));
    if (!fileId) return;
    const id = fileId;
    const t = testName;
    if (next.kind === "card") {
      const fields = next.fields ?? {};
      simpanDiam(() => api.ubahKartu(id, t, index, fields, null), "Ubah kartu");
    } else if (next.kind === "row") {
      simpanDiam(
        () => api.updateRow(id, t, index, next.keyword ?? "", next.args ?? [], next.comment ?? "", next.assign ?? [], null),
        "Ubah baris",
      );
    }
  };

  const onDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id || !fileId) return;
    const from = Number(active.id);
    const to = Number(over.id);
    void jalankan((force) => api.pindahItem(fileId, testName, from, to, sha, force), "Pindah langkah");
    setSelected(to);
  };

  const undo = () => {
    const prev = undoStack.current.pop();
    if (prev === undefined || !fileId) return;
    void (async () => {
      redoStack.current.push(text);
      await api.simpanTeks(fileId, prev, sha, true);
      await muatUlang();
      setStatus("Undo");
      setRiwayatVersi((v) => v + 1);
    })();
  };
  const redo = () => {
    const next = redoStack.current.pop();
    if (next === undefined || !fileId) return;
    void (async () => {
      undoStack.current.push(text);
      await api.simpanTeks(fileId, next, sha, true);
      await muatUlang();
      setStatus("Redo");
      setRiwayatVersi((v) => v + 1);
    })();
  };

  const simpanKode = useCallback(async () => {
    if (!fileId) return;
    const draft = drafts.current[fileId];
    if (draft === undefined) return;
    try {
      undoStack.current.push(text);
      await api.simpanTeks(fileId, draft, sha, false);
      await muatUlang();
      delete drafts.current[fileId];
      setKodeVersi((v) => v + 1);
      setStatus("Kode tersimpan");
      setError("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setError("File berubah di luar studio. Klik 'Muat ulang'.");
      else setError(e instanceof Error ? e.message : String(e));
    }
  }, [fileId, text, sha, muatUlang]);

  const selectedItem = selected !== null ? items[selected] ?? null : null;
  const kodeTeks = fileId ? drafts.current[fileId] ?? text : text;

  // Variable Environment aktif (dipakai panel "Sisipkan variable").
  const activeEnv = envData?.environments.find((e) => e.name === envData.active) ?? envData?.environments[0];
  const envVars = (activeEnv?.variables ?? [])
    .filter((v) => v.name)
    .map((v) => ({ name: v.name, type: v.type }));

  const tombolHeader =
    "rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-[12.5px] whitespace-nowrap hover:border-slate-400 disabled:opacity-40 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]";

  return (
    <div className="min-h-screen overflow-x-hidden">
      <header className="sticky top-0 z-30 flex flex-wrap items-center gap-2 border-b border-slate-200 bg-white/95 px-3 py-2 backdrop-blur lg:px-5 dark:border-[#2a2f3a] dark:bg-[#0f1115]/95">
        {layar === "builder" && (
          <button className={tombolHeader} onClick={kembali} title="Kembali ke layar awal">
            ← Semua test
          </button>
        )}
        <span className="shrink-0 text-[15px] font-bold tracking-tight text-slate-900 dark:text-[#e6e9ef]">
          OneFlow <span className="text-slate-400 dark:text-[#6b7280]">Studio</span>
        </span>
        {layar === "env" && (
          <button className={tombolHeader} onClick={() => setLayar(fileId ? "builder" : "awal")} title="Kembali">
            {fileId ? "← Back to test" : "← Home"}
          </button>
        )}
        {layar === "builder" && (
          <span className="min-w-0 flex-1 truncate text-[12px] text-slate-400 dark:text-[#6b7280]">
            {testName} · <span className="font-mono">{fileId}</span>
          </span>
        )}
        <div className="ml-auto flex flex-wrap items-center justify-end gap-2">
          {status && <span className="text-[12px] text-emerald-600 dark:text-emerald-300">{status}</span>}
          {error && (
            <span className="max-w-[240px] truncate text-[12px] text-red-500 dark:text-red-300" title={error}>
              {error}
            </span>
          )}
          {siap && projectsInfo && (
            <>
              <select
                className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[12.5px] dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"
                value={activeProject}
                onChange={(e) => void gantiProject(e.target.value)}
                title="Project aktif"
              >
                {projectsInfo.projects.map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name}{p.external ? " (eksternal)" : ""}
                  </option>
                ))}
              </select>
              <button className={tombolHeader} onClick={() => void bukaFolderProject()} title="Buka project dari folder di luar repo">
                Open project folder
              </button>
            </>
          )}
          {siap && (
            <button className={tombolHeader} onClick={() => setLayar("env")} title="Pengaturan environment">
              Environment: <span className="font-semibold">{envData?.active || "(belum diatur)"}</span>
            </button>
          )}
          {tab === "visual" && layar === "builder" && (
            <button className={`${tombolHeader} lg:hidden`} onClick={() => setPanelBuka(true)}>
              Properti
            </button>
          )}
          {layar === "builder" && (
            <>
              <button className={tombolHeader} onClick={undo} disabled={undoStack.current.length === 0}>
                Undo
              </button>
              <button className={tombolHeader} onClick={redo} disabled={redoStack.current.length === 0}>
                Redo
              </button>
              <button
                className="whitespace-nowrap rounded-lg bg-blue-600 px-3 py-1.5 text-[12.5px] font-medium text-white hover:bg-blue-700 disabled:opacity-40 dark:bg-blue-500/80"
                onClick={() => void simpanKode()}
                disabled={tab !== "code" || !adaDraft}
              >
                Simpan
              </button>
            </>
          )}
          <button className={tombolHeader} onClick={() => setTema(tema === "terang" ? "gelap" : "terang")}>
            {tema === "terang" ? "Tema gelap" : "Tema terang"}
          </button>
        </div>
      </header>

      {!siap ? (
        <div className="flex h-[60vh] items-center justify-center text-sm text-slate-400">{error || "Menyiapkan studio…"}</div>
      ) : layar === "env" && envData ? (
        <EnvironmentScreen
          project={activeProject}
          data={envData}
          onSaved={(d) => setEnvData(d)}
        />
      ) : layar === "awal" ? (
        <StartScreen
          project={activeProject}
          lastTest={projectsInfo?.last_test?.[activeProject]}
          tree={tree}
          onPilih={buatDanBuka}
          onOpen={bukaFile}
          onRefresh={() => void refreshTree()}
        />
      ) : (
        <div className="mx-auto grid w-full max-w-6xl gap-6 px-3 pt-4 lg:grid-cols-[minmax(0,1fr)_360px] lg:px-6">
          {/* Kanvas */}
          <div className="min-w-0" data-testid="kanvas">
            <div className="flex items-center gap-1 border-b border-slate-200 pb-2 dark:border-[#2a2f3a]">
              {(["visual", "code"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`rounded-lg px-3 py-1.5 text-[13px] ${tab === t ? "bg-white font-medium text-slate-900 shadow-sm dark:bg-[#171a21] dark:text-[#e6e9ef]" : "text-slate-500 hover:text-slate-700 dark:text-[#9aa3b2]"}`}
                >
                  {t === "visual" ? "Visual" : "Code"}
                </button>
              ))}
              {tests.length > 1 && (
                <select
                  className="ml-auto rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[12px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#c9d0da]"
                  value={testName}
                  onChange={(e) => void muat(fileId!, e.target.value)}
                >
                  {tests.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              )}
            </div>

            {konflik && (
              <div className="mt-3 flex flex-wrap items-center gap-2 rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-[13px] dark:border-amber-500/40 dark:bg-amber-500/10">
                <span className="text-amber-800 dark:text-amber-200">File berubah di luar studio.</span>
                <button className={tombolHeader} onClick={() => { setKonflik(null); setError(""); void muatUlang(); }}>Muat ulang</button>
                <button className="rounded-lg bg-amber-600 px-2.5 py-1 text-white" onClick={() => konflik()}>Timpa</button>
              </div>
            )}

            {tab === "code" ? (
              <div className="mt-4 h-[70vh] overflow-hidden rounded-xl border border-slate-200 dark:border-[#2a2f3a]">
                <CodeTab
                  key={`${fileId}-${kodeVersi}`}
                  text={kodeTeks}
                  editable
                  onChange={(v) => {
                    if (fileId) {
                      drafts.current[fileId] = v;
                      setKodeVersi((n) => n + 1);
                    }
                  }}
                />
              </div>
            ) : (
              <div className="mt-4">
                <DndContext sensors={sensors} collisionDetection={closestCenter} modifiers={[restrictToVerticalAxis]} onDragEnd={onDragEnd}>
                  <SortableContext items={items.map((_, i) => i)} strategy={verticalListSortingStrategy}>
                    <div>
                      {items.length > 0 && (
                        <>
                          <TombolTambah onClick={() => setPaletteAt(paletteAt === 0 ? null : 0)} />
                          {paletteAt === 0 && (
                            <PaletteAntara
                              templates={templates}
                              onTutup={() => setPaletteAt(null)}
                              onPilih={(tid) => {
                                setPaletteAt(null);
                                if (!fileId) return;
                                const meta = templates[tid];
                                const empty: Record<string, string> = {};
                                for (const f of meta?.fields ?? []) empty[f.key] = "";
                                void jalankan((force) => api.tambahKartu(fileId, testName, -1, tid, empty, sha, force), `Tambah ${meta?.label ?? tid}`);
                              }}
                            />
                          )}
                        </>
                      )}
                      {items.map((it, i) => (
                        <div key={i}>
                          <SortableKartu item={it} items={items} labels={labels} index={i} selected={selected === i} onSelect={() => setSelected(i)} />
                          <TombolTambah onClick={() => setPaletteAt(paletteAt === i + 1 ? null : i + 1)} />
                          {paletteAt === i + 1 && (
                            <PaletteAntara
                              templates={templates}
                              onTutup={() => setPaletteAt(null)}
                              onPilih={(tid) => {
                                setPaletteAt(null);
                                if (!fileId) return;
                                const meta = templates[tid];
                                const empty: Record<string, string> = {};
                                for (const f of meta?.fields ?? []) empty[f.key] = "";
                                void jalankan((force) => api.tambahKartu(fileId, testName, i, tid, empty, sha, force), `Tambah ${meta?.label ?? tid}`);
                              }}
                            />
                          )}
                        </div>
                      ))}
                    </div>
                  </SortableContext>
                </DndContext>
                {items.length === 0 && (
                  <>
                    <TombolTambah big={true} onClick={() => setPaletteAt(0)} />
                    {paletteAt === 0 && (
                      <PaletteAntara
                        templates={templates}
                        onTutup={() => setPaletteAt(null)}
                        onPilih={(tid) => {
                          setPaletteAt(null);
                          if (!fileId) return;
                          const meta = templates[tid];
                          const empty: Record<string, string> = {};
                          for (const f of meta?.fields ?? []) empty[f.key] = "";
                          void jalankan((force) => api.tambahKartu(fileId, testName, -1, tid, empty, sha, force), `Tambah ${meta?.label ?? tid}`);
                        }}
                      />
                    )}
                  </>
                )}
              </div>
            )}
          </div>

          {/* Panel properti: kolom di lg, drawer di bawah lg */}
          <aside className="hidden lg:block">
            <div className="sticky top-[64px] max-h-[calc(100vh-80px)] overflow-y-auto rounded-xl border border-slate-200 bg-white dark:border-[#2a2f3a] dark:bg-[#0f1115]">
              <KartuPanel
                item={selectedItem}
                items={items}
                envVars={envVars}
                kwArgs={kwArgs}
              labels={labels}
                onChange={(next) => selected !== null && ubahItem(selected, next)}
                onNaikkan={() => selected !== null && fileId && selected > 0 && void jalankan((force) => api.pindahItem(fileId, testName, selected, selected - 1, sha, force), "Naikkan")}
                onTurunkan={() => selected !== null && fileId && selected < items.length - 1 && void jalankan((force) => api.pindahItem(fileId, testName, selected, selected + 1, sha, force), "Turunkan")}
                onDuplikat={() => {
                  if (selected === null || !fileId) return;
                  const it = items[selected];
                  if (it.kind !== "card") return;
                  void jalankan((force) => api.tambahKartu(fileId, testName, selected, it.template ?? "keyword", it.fields ?? {}, sha, force), "Duplikat");
                }}
                onNonaktifkan={() => selected !== null && fileId && void jalankan((force) => api.alihkanNonaktif(fileId, testName, selected, sha, force), "Nonaktifkan")}
                onHapus={() => selected !== null && fileId && void jalankan((force) => api.hapusItem(fileId, testName, selected, sha, force), "Hapus")}
              />
            </div>
          </aside>
        </div>
      )}

      {/* Drawer panel (< lg) */}
      {layar === "builder" && tab === "visual" && panelBuka && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-black/40" onClick={() => setPanelBuka(false)} />
          <div className="absolute right-0 top-0 h-full w-[min(92vw,360px)] overflow-y-auto border-l border-slate-200 bg-white dark:border-[#2a2f3a] dark:bg-[#0f1115]">
            <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2 dark:border-[#2a2f3a]">
              <span className="text-[13px] font-semibold text-slate-700 dark:text-[#e6e9ef]">Properti langkah</span>
              <button className={tombolHeader} onClick={() => setPanelBuka(false)}>Tutup</button>
            </div>
            <KartuPanel
              item={selectedItem}
              items={items}
              envVars={envVars}
              kwArgs={kwArgs}
              labels={labels}
              onChange={(next) => selected !== null && ubahItem(selected, next)}
              onNaikkan={() => selected !== null && fileId && selected > 0 && void jalankan((force) => api.pindahItem(fileId, testName, selected, selected - 1, sha, force), "Naikkan")}
              onTurunkan={() => selected !== null && fileId && selected < items.length - 1 && void jalankan((force) => api.pindahItem(fileId, testName, selected, selected + 1, sha, force), "Turunkan")}
              onDuplikat={() => {
                if (selected === null || !fileId) return;
                const it = items[selected];
                if (it.kind !== "card") return;
                void jalankan((force) => api.tambahKartu(fileId, testName, selected, it.template ?? "keyword", it.fields ?? {}, sha, force), "Duplikat");
              }}
              onNonaktifkan={() => selected !== null && fileId && void jalankan((force) => api.alihkanNonaktif(fileId, testName, selected, sha, force), "Nonaktifkan")}
              onHapus={() => selected !== null && fileId && void jalankan((force) => api.hapusItem(fileId, testName, selected, sha, force), "Hapus")}
            />
          </div>
        </div>
      )}
    </div>
  );
}
