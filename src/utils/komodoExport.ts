import { KOMODO_GLB_URL } from "../components/CreatureCanvas";

const JSON_CHUNK = 0x4e4f534a;

/** Repack the authored animated GLB with a new skin tint; leave its rig and clips intact. */
export async function exportKomodoWithTint(tint: string): Promise<Blob> {
  const response = await fetch(KOMODO_GLB_URL);
  if (!response.ok) throw new Error(`Komodo asset request failed (${response.status})`);
  const source = await response.arrayBuffer();
  const view = new DataView(source);
  if (view.getUint32(0, true) !== 0x46546c67 || view.getUint32(4, true) !== 2) {
    throw new Error("Komodo asset is not a GLB 2.0 file");
  }
  const hex = tint.replace("#", "");
  if (!/^[0-9a-fA-F]{6}$/.test(hex)) throw new Error("Invalid Komodo skin tint");
  const rgb = [0, 2, 4].map((offset) => parseInt(hex.slice(offset, offset + 2), 16) / 255);
  const chunks: Array<{ type: number; data: Uint8Array }> = [];
  let offset = 12;
  while (offset < source.byteLength) {
    const length = view.getUint32(offset, true);
    const type = view.getUint32(offset + 4, true);
    const data = new Uint8Array(source.slice(offset + 8, offset + 8 + length));
    chunks.push({ type, data });
    offset += 8 + length;
  }
  const jsonChunk = chunks.find((chunk) => chunk.type === JSON_CHUNK);
  if (!jsonChunk) throw new Error("Komodo GLB has no JSON chunk");
  const document = JSON.parse(new TextDecoder().decode(jsonChunk.data));
  const skin = document.materials?.find((mat: { name?: string }) =>
    mat.name === "Olive charcoal keratin scales",
  );
  if (!skin) throw new Error("Komodo skin material is missing");
  skin.pbrMetallicRoughness ??= {};
  skin.pbrMetallicRoughness.baseColorFactor = [...rgb, 1];
  const encoded = new TextEncoder().encode(JSON.stringify(document));
  const padded = new Uint8Array(Math.ceil(encoded.length / 4) * 4);
  padded.fill(0x20);
  padded.set(encoded);
  jsonChunk.data = padded;
  const size = 12 + chunks.reduce((sum, chunk) => sum + 8 + chunk.data.length, 0);
  const output = new Uint8Array(size);
  const result = new DataView(output.buffer);
  result.setUint32(0, 0x46546c67, true);
  result.setUint32(4, 2, true);
  result.setUint32(8, size, true);
  offset = 12;
  for (const chunk of chunks) {
    result.setUint32(offset, chunk.data.length, true);
    result.setUint32(offset + 4, chunk.type, true);
    output.set(chunk.data, offset + 8);
    offset += 8 + chunk.data.length;
  }
  return new Blob([output], { type: "model/gltf-binary" });
}
