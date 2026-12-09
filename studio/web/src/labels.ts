import type { KartuItem } from "./kartu";

export type LabelMap = Record<string, string>;

const VAR_RE = /^\$\{([A-Za-z0-9_]+)\}$/;
const CHIP_RE = /^@chip:(\d+)$/;

/** Nama manusia untuk kunci env bila config tak memberi label. */
export function humanisasiKunci(key: string): string {
  const bersih = key.replace(/^[A-Z]+_/, "");
  return bersih
    .split("_")
    .map((w) => w.charAt(0) + w.slice(1).toLowerCase())
    .join(" ");
}

/** Label untuk nilai variabel config. */
export function labelVariabel(key: string, labels: LabelMap): string {
  return labels[key] || humanisasiKunci(key);
}

/** Label untuk hasil langkah (chip). */
export function labelChip(no: number, items: KartuItem[]): string {
  const src = items.find((it) => it.no === no);
  return src?.produce_label ? `${src.produce_label} (langkah ${no})` : `Hasil langkah ${no}`;
}

/** Nilai -> tampilan. chip=true berarti nilai adalah referensi (variabel/hasil langkah). */
export function tampilNilai(
  value: string,
  labels: LabelMap,
  items: KartuItem[],
): { teks: string; chip: boolean } {
  const v = (value ?? "").trim();
  const mv = v.match(VAR_RE);
  if (mv) return { teks: labelVariabel(mv[1], labels), chip: true };
  const mc = v.match(CHIP_RE);
  if (mc) return { teks: labelChip(Number(mc[1]), items), chip: true };
  return { teks: value, chip: false };
}
