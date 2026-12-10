"use client";

import { useEffect, useRef } from "react";
import "ol/ol.css";
import Map from "ol/Map";
import View from "ol/View";
import TileLayer from "ol/layer/Tile";
import Zoomify from "ol/source/Zoomify";
import Projection from "ol/proj/Projection";
import type { Extent } from "ol/extent";
import type { Run } from "@/lib/runs";

type Props = { run: Run; base: string };

// Zoomify のタイルを、画像のピクセルを単位とする座標で表示する。
// 日時を切り替えたときは、表示している位置と拡大率をそのまま保つ。
export default function PanoramaViewer({ run, base }: Props) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<Map | null>(null);
  const shown = useRef<{ w: number; h: number } | null>(null);

  useEffect(() => {
    if (!el.current) return;
    map.current = new Map({ target: el.current, controls: [] });
    return () => {
      map.current?.setTarget(undefined);
      map.current = null;
    };
  }, []);

  useEffect(() => {
    const m = map.current;
    if (!m) return;
    // Zoomify の座標は左上が (0, 0)、下に向かって y が負になる
    const extent: Extent = [0, -run.height_px, run.width_px, 0];
    const projection = new Projection({ code: "pano-pixel", units: "pixels", extent });
    const source = new Zoomify({
      url: `${base}/${run.tile_prefix}/{TileGroup}/{z}-{x}-{y}.avif`,
      size: [run.width_px, run.height_px],
      projection,
      crossOrigin: "anonymous",
    });
    const grid = source.getTileGrid()!;

    const prev = m.getView();
    const sameSize = shown.current?.w === run.width_px && shown.current?.h === run.height_px;
    const view = new View({
      projection,
      resolutions: grid.getResolutions(),
      extent,
      constrainOnlyCenter: true,
      showFullExtent: true,
    });
    m.setLayers([new TileLayer({ source })]);
    m.setView(view);
    if (sameSize && prev.getCenter()) {
      view.setCenter(prev.getCenter());
      view.setResolution(prev.getResolution());
    } else {
      m.updateSize(); // 最初の表示では地図の大きさがまだ決まっていないことがある
      view.fit(extent);
    }
    shown.current = { w: run.width_px, h: run.height_px };
  }, [run, base]);

  return <div ref={el} className="viewer" />;
}
