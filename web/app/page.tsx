"use client";

import { useEffect, useState } from "react";
import PanoramaViewer from "@/components/PanoramaViewer";
import RunPicker from "@/components/RunPicker";
import { fetchRuns, SITE_URL, type Run } from "@/lib/runs";

export default function Home() {
  const [runs, setRuns] = useState<Run[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    fetchRuns()
      .then((r) => {
        setRuns(r);
        setIndex(Math.max(r.length - 1, 0)); // いちばん新しい日時から表示
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="message">{error}</p>;
  if (!runs) return <p className="message">読み込み中…</p>;
  if (runs.length === 0) return <p className="message">パノラマがありません</p>;

  return (
    <main>
      <PanoramaViewer run={runs[index]} base={SITE_URL} />
      <RunPicker runs={runs} index={index} onChange={setIndex} />
    </main>
  );
}
