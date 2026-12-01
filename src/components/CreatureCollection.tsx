import { useState } from "react";
import CreatureCanvas from "./CreatureCanvas";
import { creatureCatalog, creatureUrl, type CreatureId } from "./creatureCatalog";
import { exportKomodoWithTint } from "../utils/komodoExport";

const ids: CreatureId[] = ["komodo", "black_mamba", "mantis_shrimp"];

export default function CreatureCollection() {
  const [active, setActive] = useState<CreatureId>("komodo");
  const [tint, setTint] = useState("#ffffff");
  const [autoRotate, setAutoRotate] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const download = async () => {
    setBusy(true);
    setError("");
    try {
      let blob: Blob;
      if (active === "komodo" && tint !== "#ffffff") {
        blob = await exportKomodoWithTint(tint);
      } else {
        const response = await fetch(creatureUrl(active));
        if (!response.ok) throw new Error(`Asset request failed (${response.status})`);
        blob = await response.blob();
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = creatureCatalog[active].file;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#e8e7e2] px-4 py-8 text-[#141414] sm:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="flex flex-wrap items-end justify-between gap-4 border-b-4 border-[#141414] pb-5">
          <div>
            <a href="?" className="font-mono text-xs font-bold underline">← GLB Factory</a>
            <h1 className="mt-3 text-4xl font-black uppercase tracking-tight sm:text-6xl">Creature Collection</h1>
            <p className="mt-2 max-w-2xl text-sm">Original Blender models with embedded animation clips. These are WIP assets under visual refinement.</p>
          </div>
          <span className="border-2 border-[#141414] bg-[#d6dfd0] px-3 py-2 font-mono text-xs font-bold">3 RIGGED GLBS</span>
        </header>

        <div className="mt-6 grid gap-6 lg:grid-cols-[290px_minmax(0,1fr)]">
          <nav aria-label="Choose creature" className="space-y-3">
            {ids.map((id) => (
              <button key={id} type="button" onClick={() => setActive(id)}
                aria-pressed={active === id}
                className={`w-full overflow-hidden border-2 border-[#141414] text-left shadow-[3px_3px_0_#141414] ${active === id ? "bg-[#d6dfd0]" : "bg-white"}`}>
                <img src={`creatures/${id}/${id === "komodo" ? "komodo_dragon" : id}_render.png`}
                  alt={`${creatureCatalog[id].name} rendered in Blender`} className="h-32 w-full object-cover" />
                <span className="block px-3 py-2 font-mono text-sm font-bold uppercase">{creatureCatalog[id].name}</span>
              </button>
            ))}
          </nav>

          <section className="min-w-0 border-2 border-[#141414] bg-white p-3 shadow-[5px_5px_0_#141414] sm:p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3">
              <div>
                <span className="font-mono text-[10px] font-bold uppercase tracking-widest text-[#56614f]">Animated model preview</span>
                <h2 className="text-2xl font-black uppercase">{creatureCatalog[active].name}</h2>
              </div>
              <label className="flex items-center gap-2 font-mono text-xs font-bold">
                <input type="checkbox" checked={autoRotate} onChange={e => setAutoRotate(e.target.checked)} /> Auto rotate
              </label>
            </div>
            <CreatureCanvas key={active} creature={active} tint={tint} autoRotate={autoRotate} />
            <div className="mt-4 flex flex-wrap items-center gap-3">
              {active === "komodo" && (
                <label className="font-mono text-xs font-bold">Skin tint {" "}
                  <select aria-label="Komodo skin tint" value={tint} onChange={e => setTint(e.target.value)} className="border-2 border-[#141414] bg-white p-2">
                    <option value="#ffffff">Natural charcoal</option>
                    <option value="#b8ae89">Warm olive</option>
                    <option value="#8b9a83">Cool slate</option>
                    <option value="#a98b79">Earth brown</option>
                  </select>
                </label>
              )}
              <button type="button" disabled={busy} onClick={download}
                className="border-2 border-[#141414] bg-[#141414] px-5 py-2 font-mono text-xs font-bold uppercase text-white disabled:opacity-50">
                {busy ? "Preparing…" : "Download animated GLB"}
              </button>
              <span className="font-mono text-[11px] text-[#56614f]">Three clips · source Blender file included in repository</span>
            </div>
            {error && <p role="alert" className="mt-3 border border-red-800 bg-red-50 p-2 text-sm text-red-800">{error}</p>}
          </section>
        </div>
      </div>
    </main>
  );
}
