"use client";

import type { Run } from "@/lib/runs";

type Props = { runs: Run[]; index: number; onChange: (index: number) => void };

const fmt = new Intl.DateTimeFormat("ja-JP", { dateStyle: "medium", timeStyle: "short" });

// 撮影日時の切り替え (古い順に並ぶ)
export default function RunPicker({ runs, index, onChange }: Props) {
  return (
    <div className="picker">
      <button onClick={() => onChange(index - 1)} disabled={index <= 0} aria-label="前の日時">
        ◀
      </button>
      <select value={index} onChange={(e) => onChange(Number(e.target.value))}>
        {runs.map((r, i) => (
          <option key={r.id} value={i}>
            {fmt.format(new Date(r.taken_at))}
          </option>
        ))}
      </select>
      <button onClick={() => onChange(index + 1)} disabled={index >= runs.length - 1} aria-label="次の日時">
        ▶
      </button>
    </div>
  );
}
