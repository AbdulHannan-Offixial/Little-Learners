import { useMemo, useState } from "react";
import { BackgroundLayer } from "../components/BackgroundLayer";
import { BlockView } from "../components/Blocks";
import { SettingsPanel } from "../components/SettingsPanel";
import { BLOCKS_V2 } from "../components/blocks/registry";
import type { Block } from "../types";
import { GALLERY } from "./fixtures";

const EXISTING = new Set([
  "story",
  "explainer",
  "counting",
  "quiz",
  "numberline",
  "flashcard",
  "diagram",
  "match",
]);

type Width = 360 | 768 | "full";

export default function Gallery() {
  const [id, setId] = useState(GALLERY[0]?.id ?? "");
  const [width, setWidth] = useState<Width>(360);
  const [remount, setRemount] = useState(0);
  const [lastDone, setLastDone] = useState<boolean | undefined | "none">("none");

  const fixture = GALLERY.find((g) => g.id === id) ?? GALLERY[0];
  const groups = useMemo(() => {
    const map = new Map<string, typeof GALLERY>();
    for (const g of GALLERY) {
      const list = map.get(g.type) ?? [];
      list.push(g);
      map.set(g.type, list);
    }
    return [...map.entries()];
  }, []);

  const maxWidth = width === "full" ? undefined : width;
  const V2 = fixture ? BLOCKS_V2[fixture.type] : undefined;
  const onDoneLine = (ok?: boolean) => setLastDone(ok);

  return (
    <div className="gallery">
      <BackgroundLayer />
      <div className="gallery-settings">
        <SettingsPanel />
      </div>
      <aside className="gallery-side">
        <h1 className="gallery-title">Block gallery (dev)</h1>
        <p className="gallery-note">Draft v2 fixtures. Open with ?gallery in DEV only.</p>
        {groups.map(([type, items]) => (
          <div key={type} className="gallery-group">
            <h2>{type}</h2>
            {items.map((g) => (
              <button
                key={g.id}
                type="button"
                className={"gallery-item" + (g.id === fixture?.id ? " on" : "")}
                onClick={() => { setId(g.id); setLastDone("none"); setRemount((n) => n + 1); }}
              >
                {g.label}
              </button>
            ))}
          </div>
        ))}
      </aside>

      <main className="gallery-main">
        <div className="gallery-toolbar">
          <span>Width:</span>
          {([360, 768, "full"] as const).map((w) => (
            <button key={String(w)} type="button" className={"gallery-chip" + (width === w ? " on" : "")} onClick={() => setWidth(w)}>
              {w === "full" ? "Full" : String(w)}
            </button>
          ))}
          <button type="button" className="gallery-chip" onClick={() => { setRemount((n) => n + 1); setLastDone("none"); }}>
            Reset
          </button>
        </div>

        <p className="gallery-ondone">
          onDone received: {lastDone === "none" ? "none" : String(lastDone)}
        </p>

        {fixture && (
          <div className="gallery-stage" style={{ maxWidth: maxWidth ? `${maxWidth}px` : "100%" }}>
            {EXISTING.has(fixture.type) ? (
              // Cast: BlockV2 fixtures for built types are a structural superset of Block;
              // BlockView only understands the v1 Block union today.
              <BlockView
                key={remount}
                block={fixture.block as unknown as Block}
                onDone={onDoneLine}
              />
            ) : V2 ? (
              <V2 key={remount} block={fixture.block} onDone={onDoneLine} />
            ) : (
              <div key={remount} className="card gallery-placeholder">
                <h2>Not built yet: {fixture.type}</h2>
                <pre className="gallery-json">{JSON.stringify(fixture.block, null, 2)}</pre>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
