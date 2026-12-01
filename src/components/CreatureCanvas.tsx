import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { creatureCatalog, creatureUrl, type CreatureId } from "./creatureCatalog";

export const KOMODO_GLB_URL = creatureUrl("komodo");

interface Props {
  creature: CreatureId;
  tint: string;
  autoRotate: boolean;
}

export default function CreatureCanvas({ creature, tint, autoRotate }: Props) {
  const hostRef = useRef<HTMLDivElement>(null);
  const modelRef = useRef<THREE.Group | null>(null);
  const mixerRef = useRef<THREE.AnimationMixer | null>(null);
  const clipsRef = useRef<THREE.AnimationClip[]>([]);
  const controlsRef = useRef<OrbitControls | null>(null);
  const [clips, setClips] = useState<string[]>([]);
  const [clipName, setClipName] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#aeb6b4");
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 100);
    camera.position.set(creature === "mantis_shrimp" ? -3.7 : -5.5, creature === "mantis_shrimp" ? 2.7 : 2.7, creature === "mantis_shrimp" ? -5.5 : -7.5);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.shadowMap.enabled = true;
    host.appendChild(renderer.domElement);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.target.set(0, creatureCatalog[creature].height, 0);
    controls.minDistance = 3;
    controls.maxDistance = 16;
    controlsRef.current = controls;

    scene.add(new THREE.HemisphereLight(0xffffff, 0x465052, 2.2));
    const key = new THREE.DirectionalLight(0xffedce, 3.2);
    key.position.set(-3, 7, -4);
    key.castShadow = true;
    key.shadow.mapSize.set(1024, 1024);
    scene.add(key);
    const rim = new THREE.DirectionalLight(0xb7d4ff, 1.6);
    rim.position.set(4, 4, 4);
    scene.add(rim);
    const ground = new THREE.Mesh(
      new THREE.CircleGeometry(8, 64),
      new THREE.MeshStandardMaterial({ color: 0x77827d, roughness: 1 }),
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.03;
    ground.receiveShadow = true;
    scene.add(ground);

    let disposed = false;
    new GLTFLoader().load(
      creatureUrl(creature),
      (gltf) => {
        if (disposed) return;
        const model = gltf.scene;
        model.traverse((item) => {
          if (item instanceof THREE.Mesh) item.castShadow = true;
        });
        scene.add(model);
        modelRef.current = model;
        clipsRef.current = gltf.animations;
        setClips(gltf.animations.map((clip) => clip.name));
        const mixer = new THREE.AnimationMixer(model);
        mixerRef.current = mixer;
        const idle = gltf.animations[0];
        if (idle) mixer.clipAction(idle).play();
        setClipName(idle?.name ?? "");
      },
      undefined,
      (reason) => setError(`Could not load ${creatureCatalog[creature].name} GLB: ${String(reason)}`),
    );

    const resize = () => {
      const width = host.clientWidth;
      const height = host.clientHeight;
      if (width === 0 || height === 0) return;
      renderer.setSize(width, height);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
    };
    const observer = new ResizeObserver(resize);
    observer.observe(host);
    resize();
    const clock = new THREE.Clock();
    let frame = 0;
    const animate = () => {
      frame = requestAnimationFrame(animate);
      mixerRef.current?.update(clock.getDelta());
      controls.update();
      renderer.render(scene, camera);
    };
    animate();
    return () => {
      disposed = true;
      cancelAnimationFrame(frame);
      observer.disconnect();
      controls.dispose();
      mixerRef.current?.stopAllAction();
      mixerRef.current = null;
      modelRef.current = null;
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [creature]);

  useEffect(() => {
    if (controlsRef.current) controlsRef.current.autoRotate = autoRotate;
  }, [autoRotate]);

  useEffect(() => {
    if (creature !== "komodo") return;
    modelRef.current?.traverse((item) => {
      if (!(item instanceof THREE.Mesh)) return;
      const materials = Array.isArray(item.material) ? item.material : [item.material];
      materials.forEach((mat) => {
        if (mat instanceof THREE.MeshStandardMaterial && mat.name === "Olive charcoal keratin scales") {
          mat.color.set(tint);
        }
      });
    });
  }, [creature, tint, clips]);

  const play = (name: string) => {
    const mixer = mixerRef.current;
    const clip = clipsRef.current.find((candidate) => candidate.name === name);
    if (!mixer || !clip) return;
    mixer.stopAllAction();
    mixer.clipAction(clip).reset().play();
    setClipName(name);
  };

  return (
    <div className="relative">
      <div ref={hostRef} className="h-[460px] w-full" aria-label={`Animated ${creatureCatalog[creature].name} 3D viewport`} />
      {error && <p role="alert" className="absolute left-3 top-3 bg-red-100 p-2 text-xs">{error}</p>}
      <div className="absolute bottom-3 left-3 flex gap-1 bg-white/85 p-2" aria-label="Creature animations">
        {clips.map((name) => (
          <button key={name} type="button" onClick={() => play(name)}
            className={`border px-2 py-1 text-[10px] font-bold ${name === clipName ? "bg-[#141414] text-white" : "bg-white text-[#141414]"}`}>
            {name.replace(/^(Komodo|Mamba|Mantis_Shrimp)_/, "").replaceAll("_", " ")}
          </button>
        ))}
      </div>
    </div>
  );
}
