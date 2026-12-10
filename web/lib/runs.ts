// 一覧ファイル runs.json の 1 件 (scripts/publish.py が書く)
export type Run = {
  id: string;
  taken_at: string; // ISO 8601
  width_px: number;
  height_px: number;
  levels: number;
  tile_prefix: string; // SITE からの相対パス。Zoomify タイルの置き場所
  preview: string;
};

export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "/site").replace(/\/$/, "");

export async function fetchRuns(base: string = SITE_URL): Promise<Run[]> {
  const res = await fetch(`${base}/runs.json`, { cache: "no-store" });
  if (!res.ok) throw new Error(`runs.json を読めません (${res.status})`);
  const runs = (await res.json()) as Run[];
  return [...runs].sort((a, b) => a.taken_at.localeCompare(b.taken_at));
}
