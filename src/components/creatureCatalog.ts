export type CreatureId = "komodo" | "black_mamba" | "mantis_shrimp";

export const creatureCatalog: Record<CreatureId, { name: string; file: string; scale: number; height: number }> = {
  komodo: { name: "Komodo Dragon", file: "komodo_dragon_animated.glb", scale: 8.6, height: 0.85 },
  black_mamba: { name: "Black Mamba", file: "black_mamba_animated.glb", scale: 8.8, height: 0.35 },
  mantis_shrimp: { name: "Mantis Shrimp", file: "mantis_shrimp_animated.glb", scale: 5.3, height: 0.65 },
};

export function creatureUrl(id: CreatureId): string {
  return `creatures/${id}/${creatureCatalog[id].file}`;
}
