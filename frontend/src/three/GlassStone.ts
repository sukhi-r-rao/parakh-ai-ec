import * as THREE from "three";

/**
 * The hero: a glass loupe drifting over a voice note, in front of the headline itself.
 * The headline is drawn into a texture behind the lens, so the glass really bends the words.
 * Everything is made in code. No downloaded models, images or environment maps.
 */

export interface GlassOptions {
  container: HTMLElement;
  tier: "a" | "b";
  /** Night theme. Light (bone) otherwise. */
  dark: boolean;
  /** 0 at the top of the page, 1 when the hero has scrolled away. Written by the scroll engine. */
  progress: { current: number; hidden: boolean };
  onReady: () => void;
  onFail: () => void;
}

interface Palette {
  bg: string;
  ink: string;
  flare: string;
  bar: THREE.Color;
  hot: THREE.Color;
  rim: number;
  studio: number;
  tint: number;
}
const palette = (dark: boolean): Palette =>
  dark
    ? {
        bg: "#08090d",
        ink: "#f3efe7",
        flare: "#ff5a2c",
        bar: new THREE.Color("#f3efe7").multiplyScalar(0.55),
        hot: new THREE.Color("#ff5a2c").multiplyScalar(2),
        rim: 0xd9d3c6,
        studio: 0x07080c,
        tint: 0xffd2bd,
      }
    : {
        bg: "#f1ece2",
        ink: "#0b0b0e",
        flare: "#c2310d",
        bar: new THREE.Color("#0b0b0e").lerp(new THREE.Color("#f1ece2"), 0.3),
        hot: new THREE.Color("#c2310d"),
        rim: 0x16161b,
        studio: 0xe9e3d6,
        tint: 0xfff0e4,
      };

const smooth = (t: number) => t * t * (3 - 2 * t);

/** Draws the headline into a canvas that matches the screen's shape. */
function drawHeadline(canvas: HTMLCanvasElement, aspect: number, p: Palette, dark: boolean) {
  const W = 2560;
  const H = Math.round(W / aspect);
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = p.bg;
  ctx.fillRect(0, 0, W, H);
  const portrait = aspect < 0.9;
  const size = portrait ? Math.min(W * 0.2, H * 0.1) : Math.min(W * 0.1, H * 0.19);
  const left = portrait ? W * 0.07 : W * 0.065;
  ctx.textBaseline = "alphabetic";
  const lines: [string, string, string?][] = portrait
    ? [
        ["Know", p.ink],
        ["before", p.ink],
        ["you", p.ink, "trust."],
      ]
    : [
        ["Know before", p.ink],
        ["you", p.ink, "trust."],
      ];
  const top = portrait ? H * 0.13 : H * 0.12;
  const lead = size * 0.98;
  lines.forEach(([text, colour, accent], i) => {
    const y = top + lead * (i + 1);
    ctx.font = `400 ${size}px "Instrument Serif", serif`;
    ctx.fillStyle = colour;
    ctx.fillText(text, left, y);
    if (accent) {
      const x = left + ctx.measureText(text + " ").width;
      ctx.font = `italic 400 ${size}px "Instrument Serif", serif`;
      ctx.fillStyle = p.flare;
      ctx.fillText(accent, x, y);
    }
  });
  // Fine rule lines and tick marks, like a measuring plate behind the words.
  ctx.strokeStyle = dark ? "rgba(243,239,231,0.06)" : "rgba(11,11,14,0.06)";
  ctx.lineWidth = 2;
  for (let x = 0; x <= W; x += W / 24) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
    ctx.stroke();
  }
}

export function createGlassStone(options: GlassOptions): () => void {
  const { container, tier, progress, dark } = options;
  const pal = palette(dark);
  let disposed = false;
  let renderer: THREE.WebGLRenderer;
  try {
    renderer = new THREE.WebGLRenderer({
      antialias: tier === "a",
      powerPreference: "high-performance",
    });
  } catch {
    options.onFail();
    return () => {};
  }
  const maxRatio = tier === "a" ? 1.75 : 1.25;
  let ratio = Math.min(window.devicePixelRatio || 1, maxRatio);
  renderer.setPixelRatio(ratio);
  renderer.setClearColor(pal.bg, 1);
  renderer.toneMapping = dark ? THREE.ACESFilmicToneMapping : THREE.NoToneMapping;
  renderer.toneMappingExposure = 1.05;
  if (tier === "b")
    (renderer as unknown as { transmissionResolutionScale: number }).transmissionResolutionScale =
      0.5;
  container.appendChild(renderer.domElement);
  Object.assign(renderer.domElement.style, {
    position: "absolute",
    inset: "0",
    width: "100%",
    height: "100%",
  });

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);
  camera.position.set(0, 0, 10);

  // A small studio of light panels. Gives the glass something to reflect.
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = new THREE.Scene();
  studio.add(
    new THREE.Mesh(
      new THREE.SphereGeometry(30, 16, 16),
      new THREE.MeshBasicMaterial({ color: pal.studio, side: THREE.BackSide }),
    ),
  );
  const panel = (
    w: number,
    h: number,
    hex: number,
    gain: number,
    pos: [number, number, number],
  ) => {
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(hex).multiplyScalar(gain),
        side: THREE.DoubleSide,
      }),
    );
    m.position.set(...pos);
    m.lookAt(0, 0, 0);
    studio.add(m);
  };
  if (dark) {
    panel(14, 6, 0xff7a3d, 6, [-12, 5, 8]);
    panel(6, 14, 0x7ea0ff, 4, [14, 0, 4]);
    panel(18, 4, 0xffffff, 10, [0, 14, -4]);
  } else {
    panel(16, 6, 0xffffff, 3, [-12, 6, 8]);
    panel(6, 14, 0xffffff, 2, [14, 0, 4]);
    panel(18, 4, 0xffffff, 4, [0, 14, -4]);
    panel(10, 4, 0x0b0b0e, 1, [0, -12, 6]);
  }
  scene.environment = pmrem.fromScene(studio, 0.03).texture;

  // The lens: a smooth, thick, two-sided curve in a dark ring, like a loupe.
  const geometry = new THREE.SphereGeometry(1.55, tier === "a" ? 128 : 64, tier === "a" ? 96 : 48);
  geometry.scale(1, 1, 0.42);
  const material = new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    roughness: 0.02,
    metalness: 0,
    transmission: 1,
    thickness: 0.9,
    ior: 1.45,
    iridescence: dark ? 0.35 : 0.25,
    attenuationColor: new THREE.Color(dark ? pal.tint : 0xffffff),
    attenuationDistance: 20,
    clearcoat: 1,
    clearcoatRoughness: 0.02,
    envMapIntensity: dark ? 1.4 : 0.7,
  });
  (material as unknown as { dispersion: number }).dispersion = tier === "a" ? 0.5 : 0.2;
  const lens = new THREE.Mesh(geometry, material);
  const rimGeometry = new THREE.TorusGeometry(1.57, 0.06, 32, tier === "a" ? 160 : 80);
  const rimMaterial = new THREE.MeshStandardMaterial({
    color: pal.rim,
    roughness: 0.32,
    metalness: 0.7,
    envMapIntensity: 1.2,
  });
  const rim = new THREE.Mesh(rimGeometry, rimMaterial);
  const tilt = new THREE.Group();
  tilt.add(lens, rim);
  const group = new THREE.Group();
  group.add(tilt);
  scene.add(group);

  // The headline, as a texture on a plane far behind the lens.
  const textCanvas = document.createElement("canvas");
  const textTexture = new THREE.CanvasTexture(textCanvas);
  textTexture.colorSpace = THREE.SRGBColorSpace;
  textTexture.anisotropy = 8;
  const backdrop = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshBasicMaterial({ map: textTexture, toneMapped: false }),
  );
  backdrop.position.z = -3;
  scene.add(backdrop);

  // A voice note across the page. One stretch of it is flagged in the accent colour.
  const WAVE = 150;
  const wave = new THREE.InstancedMesh(
    new THREE.BoxGeometry(0.03, 1, 0.03),
    new THREE.MeshBasicMaterial({ toneMapped: false }),
    WAVE,
  );
  const tint = new THREE.Color();
  for (let i = 0; i < WAVE; i++) {
    const t = i / WAVE;
    const flagged = (t > 0.58 && t < 0.72) || (t > 0.2 && t < 0.27);
    wave.setColorAt(i, tint.copy(flagged ? pal.hot : pal.bar));
  }
  wave.position.z = -2.1;
  scene.add(wave);

  let aspect = 1;
  let portrait = false;
  let span = 9.6;
  let baseX = 0;
  let baseY = 0;
  const layout = () => {
    const w = container.clientWidth || 1;
    const h = container.clientHeight || 1;
    aspect = w / h;
    portrait = aspect < 0.9;
    renderer.setSize(w, h, false);
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
    const visH = 2 * Math.tan((camera.fov * Math.PI) / 360) * (camera.position.z + 3);
    backdrop.scale.set(visH * aspect, visH, 1);
    const atZero = 2 * Math.tan((camera.fov * Math.PI) / 360) * camera.position.z;
    span = portrait ? 4.6 : 10;
    if (portrait) {
      baseX = 0;
      baseY = -atZero * 0.2;
      group.scale.setScalar(0.5);
    } else {
      baseX = atZero * aspect * 0.02;
      baseY = atZero * 0.0;
      group.scale.setScalar(0.85);
    }
    wave.position.set(0, baseY, -2.1);
    drawHeadline(textCanvas, aspect, pal, dark);
    textTexture.needsUpdate = true;
  };

  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const onMove = (e: PointerEvent) => {
    const r = container.getBoundingClientRect();
    pointer.tx = ((e.clientX - r.left) / r.width - 0.5) * 2;
    pointer.ty = ((e.clientY - r.top) / r.height - 0.5) * 2;
  };
  window.addEventListener("pointermove", onMove, { passive: true });

  const dummy = new THREE.Object3D();
  const clock = new THREE.Clock();
  let frame = 0;
  let slow = 0;
  let last = performance.now();
  let ready = false;
  let heldX = 0;
  let heldY = 0;

  const render = () => {
    if (disposed) return;
    frame = requestAnimationFrame(render);
    if (progress.hidden || document.hidden) {
      last = performance.now();
      return;
    }
    const now = performance.now();
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    const t = clock.getElapsedTime();
    const q = progress.current;
    pointer.x += (pointer.tx - pointer.x) * 0.05;
    pointer.y += (pointer.ty - pointer.y) * 0.05;

    // The loupe drifts along the voice note by itself. Once you scroll it stops where it is
    // and only grows, until it fills the screen and the next scene opens. No rolling, no sliding.
    if (q < 0.002) {
      heldX = baseX + Math.sin(t * 0.35) * (portrait ? 0.9 : 2.6) + pointer.x * 0.25;
      heldY = baseY - pointer.y * 0.15;
    }
    const e = smooth(Math.min(1, q * 1.15));
    group.position.set(heldX, heldY, 0);
    // The glass never tilts or rolls, at rest or while scrolling.
    tilt.rotation.set(0, 0, 0);
    // It grows in width and height only. Its depth stays put, so it cannot swing toward the camera.
    const base = portrait ? 0.5 : 0.85;
    const grow = base * (1 + e * (portrait ? 6 : 5));
    group.scale.set(grow, grow, base);

    for (let i = 0; i < WAVE; i++) {
      const x = (i / (WAVE - 1) - 0.5) * span;
      const u = i / WAVE;
      const flagged = (u > 0.58 && u < 0.72) || (u > 0.2 && u < 0.27);
      const speech = Math.abs(Math.sin(t * 1.1 + i * 0.23) * Math.sin(t * 0.4 + i * 0.06));
      const len = (0.08 + (0.18 + 0.62 * speech) * (flagged ? 1.3 : 1)) * (1 - q * 0.7);
      dummy.position.set(x, 0, 0);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(1, len, 1);
      dummy.updateMatrix();
      wave.setMatrixAt(i, dummy.matrix);
    }
    wave.instanceMatrix.needsUpdate = true;
    backdrop.position.x = pointer.x * 0.12;

    renderer.render(scene, camera);

    if (!ready) {
      ready = true;
      options.onReady();
    }
    // Frame-rate guard: lower the resolution first, give up if it still crawls.
    const fps = 1 / Math.max(dt, 0.001);
    if (t > 1.5) {
      slow = fps < 40 ? slow + dt : Math.max(0, slow - dt);
      if (slow > 2.5) {
        if (ratio > 1) {
          ratio = Math.max(1, ratio - 0.25);
          renderer.setPixelRatio(ratio);
          layout();
          slow = 0;
        } else if (fps < 22) {
          options.onFail();
        }
      }
    }
  };

  const resize = new ResizeObserver(() => layout());
  resize.observe(container);
  const onLost = (e: Event) => {
    e.preventDefault();
    options.onFail();
  };
  renderer.domElement.addEventListener("webglcontextlost", onLost);

  const start = () => {
    if (disposed) return;
    layout();
    frame = requestAnimationFrame(render);
  };
  // The headline needs its font loaded before it can be drawn.
  void (document.fonts?.load('400 120px "Instrument Serif"') ?? Promise.resolve())
    .then(() => document.fonts?.load('italic 400 120px "Instrument Serif"'))
    .catch(() => undefined)
    .then(start);

  return () => {
    disposed = true;
    cancelAnimationFrame(frame);
    resize.disconnect();
    window.removeEventListener("pointermove", onMove);
    renderer.domElement.removeEventListener("webglcontextlost", onLost);
    geometry.dispose();
    material.dispose();
    rimGeometry.dispose();
    rimMaterial.dispose();
    wave.geometry.dispose();
    (wave.material as THREE.Material).dispose();
    backdrop.geometry.dispose();
    (backdrop.material as THREE.Material).dispose();
    textTexture.dispose();
    pmrem.dispose();
    renderer.dispose();
    renderer.domElement.remove();
  };
}
