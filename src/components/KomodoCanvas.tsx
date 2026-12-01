import CreatureCanvas from "./CreatureCanvas";

export { KOMODO_GLB_URL } from "./CreatureCanvas";

export default function KomodoCanvas(props: { tint: string; autoRotate: boolean }) {
  return <CreatureCanvas creature="komodo" {...props} />;
}
