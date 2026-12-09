export interface TemplateField {
  key: string;
  label: string;
  contoh: string;
  keterangan: string;
  wajib: boolean;
  type: "text" | "secret-env" | "chips" | "pilihan";
  pilihan?: string[];
  sumber?: "env" | "semua";
}

export interface KartuTemplate {
  label: string;
  kategori: string;
  fields: TemplateField[];
  produce: { var: string; label: string } | null;
  butuh?: string;
}

export interface KartuItem {
  kind: "card" | "row" | "comment" | "code";
  template?: string;
  no?: number;
  label?: string;
  kategori?: string;
  fields?: Record<string, string>;
  fields_meta?: TemplateField[];
  produce_var?: string;
  produce_label?: string;
  disabled?: boolean;
  perlu_diisi?: boolean;
  lines?: string[];
  text?: string;
  // item legacy (baris keyword tak dikenal)
  keyword?: string;
  args?: string[];
  assign?: string[];
  comment?: string;
  arg_names?: string[];
  keyword_doc?: string;
}

const NO_STORE: RequestInit = { cache: "no-store" };

export class ApiError extends Error {
  status: number;
  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
  }
}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `${res.status}`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = String(body.detail);
    } catch {
      /* biarkan default */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

const sesi = () => ({ "X-OneFlow-Session": window.__oneflowSession ?? "" });

const get = (url: string) => fetch(url, { ...NO_STORE, headers: sesi() });
const send = (url: string, method: string, body: unknown) =>
  fetch(url, { ...NO_STORE, method, headers: { "Content-Type": "application/json", ...sesi() }, body: JSON.stringify(body) });

declare global {
  interface Window {
    __oneflowSession?: string;
    __envKeys?: string[];
  }
}

export const api = {
  ambilSesi: async () => {
    const r = await get("/api/session");
    const j = (await r.json()) as { token: string };
    window.__oneflowSession = j.token;
    return j;
  },
  kesehatan: () => get("/api/health").then((r) => json<{ status: string }>(r)),
  daftarFile: () => get("/api/tests").then((r) => json<{ id: string; name: string; size: number }[]>(r)),
  templates: () =>
    get("/api/templates").then((r) =>
      json<{ templates: Record<string, KartuTemplate>; kategori_urut: string[] }>(r),
    ),
  buatFile: (id: string, template: string) =>
    send("/api/tests/create", "POST", { id, template }).then((r) => json<{ id: string; created: boolean }>(r)),
  muat: (id: string, test: string) =>
    get(`/api/tests/${id}?test=${encodeURIComponent(test)}`).then((r) =>
      json<{ id: string; text: string; sha256: string; tests: string[]; items: KartuItem[] }>(r),
    ),
  simpanTeks: (id: string, text: string, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/text`, "PUT", { text, base_hash, force }).then((r) => json<{ id: string; saved: boolean }>(r)),
  tambahKartu: (id: string, test: string, after_item: number, template: string, fields: Record<string, string>, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/kartu`, "POST", { test, after_item, template, fields, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; sha256: string }>(r),
    ),
  ubahKartu: (id: string, test: string, item: number, fields: Record<string, string>, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/kartu/fields`, "POST", { test, item, fields, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; sha256: string }>(r),
    ),
  alihkanNonaktif: (id: string, test: string, item: number, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/kartu/toggle`, "POST", { test, item, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; disabled: boolean; sha256: string }>(r),
    ),
  pindahItem: (id: string, test: string, from_item: number, to_item: number, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/items/move`, "POST", { test, from_item, to_item, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; sha256: string }>(r),
    ),
  updateRow: (
    id: string,
    test: string,
    item: number,
    keyword: string,
    args: string[],
    comment: string,
    assign: string[],
    base_hash: string | null,
    force = false,
  ) =>
    send(`/api/tests/${id}/row/update`, "POST", { test, item, keyword, args, comment, assign, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; sha256: string }>(r),
    ),
  hapusItem: (id: string, test: string, item: number, base_hash: string | null, force = false) =>
    send(`/api/tests/${id}/items/delete`, "POST", { test, item, base_hash, force }).then((r) =>
      json<{ id: string; saved: boolean; sha256: string }>(r),
    ),
  kunciEnv: (project: string) => get(`/api/env-keys/${project}`).then((r) => json<string[]>(r)),
  keywords: (id: string) =>
    get(`/api/keywords/${id}`).then((r) =>
      json<{ library: string; error?: string; keywords: { name: string; doc: string; args: string[] }[] }[]>(r),
    ),
  labels: (project: string) => get(`/api/labels/${project}`).then((r) => json<Record<string, string>>(r)),
  environments: (project: string) => get(`/api/environments/${project}`).then((r) => json<EnvData>(r)),
  saveEnvironments: (project: string, active: string, environments: EnvItem[]) =>
    send(`/api/environments/${project}`, "PUT", { active, environments }).then((r) => json<EnvData>(r)),
  projects: () => get("/api/projects").then((r) => json<ProjectsInfo>(r)),
  setActiveProject: (project: string) => send("/api/projects/active", "POST", { project }).then((r) => json<ProjectsInfo>(r)),
  openProject: (name: string, root: string) => send("/api/projects/open", "POST", { name, root }).then((r) => json<ProjectsInfo>(r)),
  setLastTest: (project: string, id: string, test: string) =>
    send("/api/projects/last-test", "POST", { project, id, test }).then((r) => json<{ ok: boolean }>(r)),
  tree: (project: string) => get(`/api/tree/${project}`).then((r) => json<TreeData>(r)),
  explorerOp: (payload: Record<string, string>) =>
    send("/api/explorer/op", "POST", payload).then((r) => json<{ ok: boolean; path?: string }>(r)),
};

export interface ProjectItem {
  name: string;
  external: boolean;
  root: string;
  tests_root: string;
  suite_count: number;
}
export interface ProjectsInfo {
  active: string;
  projects: ProjectItem[];
  last_test: Record<string, { id: string; test: string }>;
}
export interface TestCaseInfo {
  name: string;
  tags: string[];
}
export interface TreeNode {
  kind: "folder" | "suite";
  name: string;
  path: string;
  children?: TreeNode[];
  tests?: TestCaseInfo[];
}
export interface TreeData {
  project: string;
  external: boolean;
  root: string;
  nodes: TreeNode[];
  root_files: TreeNode[];
}

export interface EnvVar {
  name: string;
  value?: string;
  type: "default" | "secret";
  has_value?: boolean;
}
export interface EnvDatabase {
  name?: string;
  type?: string;
  database?: string;
  host?: string;
  port?: string;
  user?: string;
  password_secret?: string;
}
export interface EnvItem {
  name: string;
  warning: boolean;
  variables: EnvVar[];
  database: EnvDatabase;
}
export interface EnvData {
  active: string;
  environments: EnvItem[];
}
