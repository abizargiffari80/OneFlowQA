import { useMemo, useState } from "react";
import { api, type TreeData, type TreeNode } from "../kartu";

function semuaTag(tree: TreeData): string[] {
  const set = new Set<string>();
  const walk = (nodes: TreeNode[]) => {
    for (const n of nodes) {
      if (n.kind === "suite") for (const t of n.tests ?? []) for (const tag of t.tags) set.add(tag);
      else walk(n.children ?? []);
    }
  };
  walk(tree.nodes);
  walk(tree.root_files ?? []);
  return [...set].sort();
}

export default function ProjectTree({
  tree,
  onOpen,
  onRefresh,
}: {
  tree: TreeData;
  onOpen: (id: string, test?: string) => void;
  onRefresh: () => void;
}) {
  const project = tree.project;
  const [q, setQ] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [error, setError] = useState("");
  const tagAll = useMemo(() => semuaTag(tree), [tree]);

  const cocokTag = (t: string[]) => tags.length === 0 || t.some((x) => tags.includes(x));
  const ql = q.trim().toLowerCase();

  async function run(payload: Record<string, string>) {
    setError("");
    try {
      await api.explorerOp(payload);
      onRefresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  const ask = (pesan: string, awal = "") => window.prompt(pesan, awal);

  function suiteNode(n: TreeNode) {
    const tests = (n.tests ?? []).filter((t) => (!ql || t.name.toLowerCase().includes(ql)) && cocokTag(t.tags));
    const shown = !ql && tags.length === 0 ? (n.tests ?? []) : tests;
    if ((ql || tags.length) && shown.length === 0) return null;
    const isOpen = open[n.path] ?? true;
    return (
      <div key={n.path} className="ml-3">
        <div className="group flex items-center gap-1 rounded px-1 py-0.5 hover:bg-slate-100 dark:hover:bg-[#1b1f28]">
          <button className="text-slate-400" onClick={() => setOpen((o) => ({ ...o, [n.path]: !isOpen }))} title="Buka/tutup">
            {isOpen ? "▾" : "▸"}
          </button>
          <button className="truncate text-left font-mono text-[12.5px] text-slate-700 hover:text-blue-600 dark:text-[#c9d0da]" title={n.path} aria-label={n.path} onClick={() => onOpen(n.path)}>
            📄 {n.name}
          </button>
          <span className="ml-auto flex shrink-0 gap-1 text-[11px] text-slate-400 opacity-0 group-hover:opacity-100">
            <button title="Test case baru" onClick={() => { const v = ask("Nama test case baru:", "Test Baru"); if (v) void run({ project, op: "tc_add", rel: n.path, test_name: v }); }}>+test</button>
            <button title="Ganti nama" onClick={() => { const v = ask("Nama file baru:", n.name); if (v) void run({ project, op: "rename", rel: n.path, new_name: v }); }}>nama</button>
            <button title="Duplikat" onClick={() => void run({ project, op: "duplicate", rel: n.path })}>dup</button>
            <button title="Pindah" onClick={() => { const v = ask("Folder tujuan (relatif tests/, mis. examples):", project); if (v) void run({ project, op: "move", rel: n.path, dest: v }); }}>pindah</button>
            <button title="Hapus" className="text-red-500" onClick={() => { if (window.confirm(`Hapus ${n.name}?`)) void run({ project, op: "delete", rel: n.path }); }}>hapus</button>
          </span>
        </div>
        {isOpen &&
          shown.map((t) => (
            <div key={n.path + t.name} className="group ml-6 flex items-center gap-1 rounded px-1 py-0.5 hover:bg-slate-100 dark:hover:bg-[#1b1f28]">
              <button className="truncate text-left text-[12.5px] text-slate-600 hover:text-blue-600 dark:text-[#9aa3b2]" aria-label={t.name} onClick={() => onOpen(n.path, t.name)}>
                ▸ {t.name}
              </button>
              {t.tags.length > 0 && <span className="shrink-0 text-[11px] text-slate-400">[{t.tags.join(", ")}]</span>}
              <span className="ml-auto flex shrink-0 gap-1 text-[11px] text-slate-400 opacity-0 group-hover:opacity-100">
                <button title="Ganti nama test" onClick={() => { const v = ask("Nama test baru:", t.name); if (v) void run({ project, op: "tc_rename", rel: n.path, test: t.name, new_name: v }); }}>nama</button>
                <button title="Duplikat test" onClick={() => void run({ project, op: "tc_duplicate", rel: n.path, test: t.name })}>dup</button>
                <button title="Hapus test" className="text-red-500" onClick={() => { if (window.confirm(`Hapus test "${t.name}"?`)) void run({ project, op: "tc_delete", rel: n.path, test: t.name }); }}>hapus</button>
              </span>
            </div>
          ))}
      </div>
    );
  }

  function folderNode(n: TreeNode): React.ReactNode {
    const kids = (n.children ?? []).map((c) => (c.kind === "folder" ? folderNode(c) : suiteNode(c))).filter(Boolean);
    if ((ql || tags.length) && kids.length === 0) return null;
    const isOpen = open[n.path] ?? true;
    return (
      <div key={n.path} className="ml-1">
        <div className="group flex items-center gap-1 rounded px-1 py-0.5 hover:bg-slate-100 dark:hover:bg-[#1b1f28]">
          <button className="text-slate-400" onClick={() => setOpen((o) => ({ ...o, [n.path]: !isOpen }))}>
            {isOpen ? "▾" : "▸"}
          </button>
          <span className="truncate font-medium text-[12.5px] text-slate-700 dark:text-[#c9d0da]">📁 {n.name}</span>
          <span className="ml-auto flex shrink-0 gap-1 text-[11px] text-slate-400 opacity-0 group-hover:opacity-100">
            <button title="Folder baru" onClick={() => { const v = ask("Nama folder baru:"); if (v) void run({ project, op: "mkdir", rel: `${n.path}/${v}` }); }}>+folder</button>
            <button title="File (suite) baru" onClick={() => { const v = ask("Nama file .robot baru:", "fitur"); if (v) void run({ project, op: "create_suite", rel: `${n.path}/${v}`, test_name: v }); }}>+file</button>
            <button title="Ganti nama" onClick={() => { const v = ask("Nama folder baru:", n.name); if (v) void run({ project, op: "rename", rel: n.path, new_name: v }); }}>nama</button>
            <button title="Hapus" className="text-red-500" onClick={() => { if (window.confirm(`Hapus folder ${n.name} beserta isinya?`)) void run({ project, op: "delete", rel: n.path }); }}>hapus</button>
          </span>
        </div>
        {isOpen && kids}
      </div>
    );
  }

  const topNodes = tree.nodes.map((n) => (n.kind === "folder" ? folderNode(n) : suiteNode(n))).filter(Boolean);

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <input
          className="w-full max-w-xs rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[13px] dark:border-[#2a2f3a] dark:bg-[#0f1115] dark:text-[#e6e9ef]"
          placeholder="Cari suite atau test…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <div className="flex flex-wrap gap-1">
          {tagAll.map((t) => (
            <button
              key={t}
              className={`rounded-full border px-2.5 py-0.5 text-[11.5px] ${tags.includes(t) ? "border-blue-600 bg-blue-50 text-blue-700 dark:bg-blue-500/10 dark:text-blue-300" : "border-slate-200 bg-white text-slate-600 dark:border-[#2a2f3a] dark:bg-[#171a21] dark:text-[#c9d0da]"}`}
              onClick={() => setTags((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]))}
            >
              {t}
            </button>
          ))}
          {tagAll.length === 0 && <span className="text-[12px] text-slate-400">belum ada tag</span>}
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 text-[12px]">
        <button className="rounded-lg border border-dashed border-slate-300 px-2.5 py-1 text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]" onClick={() => { const v = ask("Nama folder baru:"); if (v) void run({ project, op: "mkdir", rel: `${project}/${v}` }); }}>
          + Folder
        </button>
        <button className="rounded-lg border border-dashed border-slate-300 px-2.5 py-1 text-slate-500 hover:border-blue-500 hover:text-blue-600 dark:border-[#3a4150] dark:text-[#9aa3b2]" onClick={() => { const v = ask("Nama file .robot baru:", "fitur"); if (v) void run({ project, op: "create_suite", rel: `${project}/${v}`, test_name: v }); }}>
          + Suite (file)
        </button>
      </div>

      {error && <p className="text-[12px] text-red-500">{error}</p>}

      <div className="rounded-lg border border-slate-200 bg-white p-2 dark:border-[#2a2f3a] dark:bg-[#0f1115]">
        <div className="px-1 py-0.5 text-[11px] uppercase tracking-wide text-slate-400">📦 {project}{tree.external ? " (eksternal)" : ""}</div>
        {topNodes.length === 0 && <p className="px-1 py-2 text-[12.5px] text-slate-400">Belum ada suite. Klik “+ Suite (file)”.</p>}
        {topNodes}
        {(tree.root_files?.length ?? 0) > 0 && (
          <div className="mt-1 border-t border-slate-100 pt-1 dark:border-[#22262f]">
            <div className="px-1 text-[11px] uppercase tracking-wide text-slate-400">(root tests/)</div>
            {tree.root_files!.map((n) => suiteNode(n))}
          </div>
        )}
      </div>
    </div>
  );
}
