export type CreatureId = "komodo" | "black_mamba" | "mantis_shrimp";

export const creatureCatalog: Record<CreatureId, { name: string; file: string; height: number }> = {
  komodo: { name: "Komodo Dragon", file: "komodo_dragon_animated.glb", height: 0.85 },
  black_mamba: { name: "Black Mamba", file: "black_mamba_animated.glb", height: 0.35 },
  mantis_shrimp: { name: "Mantis Shrimp", file: "mantis_shrimp_animated.glb", height: 0.65 },
};

export function creatureUrl(id: CreatureId): string {
  return `creatures/${id}/${creatureCatalog[id].file}`;
}
