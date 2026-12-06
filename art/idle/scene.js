import {
  bakeScene, blockoutScene, buildPalette, createApp, formOf, hexToLinear,
  materialOf, paintSurface, registerPalette, setFrame, shapeOf, STEP,
} from "../../.agents/skills/pixelcore/assets/engine/pixelcore.js";

const width = 320;
const height = 180;
const seconds = 6;
const size = [width, height];
const darkBlues = [0x182137, 0x212d46, 0x2c3b54];
const starlight = 0xe4d4a4;
const box = (id, plane, x, y, w, h, tone, options = {}) => ({
  id, plane, box: [x / width, y / height, w / width, h / height], tone,
  form: "flat", cast: "none", ...options,
});
const land = (id, plane, points, tone, options = {}) => ({
  id, plane, outline: points.map(([x, y]) => [x / width, y / height]), tone,
  form: "relief", cast: "none", ...options,
});

const shapes = [
  box("sky", "sky", 0, 0, 320, 107, darkBlues[0]),
  box("horizon", "sky", 0, 60, 320, 47, darkBlues[1]),
  land("moon", "sky", [[248, 21], [257, 21], [262, 26], [262, 35], [257, 40],
    [248, 40], [243, 35], [243, 26]], starlight, { role: "light", emis: 100 }),
  land("far-ridge", "far", [[0, 79], [17, 72], [42, 50], [55, 53], [78, 76], [99, 78],
    [123, 91], [155, 85], [177, 87], [208, 65], [228, 58], [246, 69],
    [265, 80], [287, 67], [320, 77], [320, 119], [0, 119]], 0x514b69),
  land("near-ridge", "mid", [[0, 92], [30, 80], [52, 82], [76, 96], [102, 104], [145, 107],
    [198, 108], [224, 100], [248, 83], [263, 79], [292, 86], [320, 98],
    [320, 129], [0, 129]], 0x354359),
  box("lake", "play", 0, 104, 320, 76, 0x344b65, {
    form: { kind: "plane", pitch: 52, horizon: 0.11 },
  }),
  land("shore", "fore", [[0, 149], [24, 143], [53, 145], [71, 151], [103, 165],
    [141, 176], [194, 179], [235, 174], [267, 167], [320, 158], [320, 180], [0, 180]], 0x233e45),
  box("cabin", "fore", 35, 128, 36, 24, 0x71574d, {
    pattern: { kind: "courses", cell: 0.025 },
  }),
  land("roof", "fore", [[28, 130], [47, 115], [63, 115], [77, 130]], 0x493c49),
  box("door", "fore", 45, 135, 6, 17, 0x302935),
  box("window", "fore", 56, 134, 8, 7, 0xf6ad73, { role: "light", emis: 108 }),
  box("chimney", "fore", 63, 113, 4, 11, 0x4c3c43),
];

for (const [index, x, y, h] of [
  [0, 5, 152, 37], [1, 18, 150, 25], [2, 87, 155, 24],
  [3, 290, 169, 36], [4, 314, 163, 48],
]) {
  const half = Math.round(h / 4);
  shapes.push(land(`pine-${index}`, "fore", [
    [x, y - h], [x + half * .58, y - h * .55], [x + half * .38, y - h * .55],
    [x + half, y - h * .14], [x + 2, y - h * .14], [x + 2, y],
    [x - 2, y], [x - 2, y - h * .14], [x - half, y - h * .14],
    [x - half * .38, y - h * .55], [x - half * .58, y - h * .55],
  ], index > 2 ? 0x25394a : 0x304a4d));
}

const plan = {
  version: 1, size, scene: size,
  palette: { colors: [...new Set(shapes.map(shape => shape.tone))] },
  planes: [
    { name: "sky", depth: 1, value: [18, 36] },
    { name: "far", depth: 0.72, value: [25, 46] },
    { name: "mid", depth: 0.38, value: [19, 34] },
    { name: "play", depth: 0, value: [20, 42] },
    { name: "fore", depth: -0.24, value: [17, 58] },
  ],
  shapes: shapes.map(({ id, plane, box, outline, tone, form, role, cast, pattern, emis }) => ({
    id, plane, role, shape: box ? { box } : { outline },
    form: typeof form === "string" ? { kind: form } : form,
    material: { ramp: [tone], cast, pattern, emis },
  })),
  light: {
    key: { azimuth: 66, elevation: 26, color: 0xb1baff, intensity: 0.55 },
    fill: { near: 0.46, far: 0.59 },
    haze: { color: 0x566384, from: 0.27, to: 0.67 },
    lamps: [{ plane: "fore", x: 60 / width, y: 136 / height, color: 0xf6ad73, radius: 0.14 }],
  },
};

setFrame(width, height);
const art = blockoutScene(plan, { view: size, paint: { shapeOf, formOf, materialOf, paintSurface } });
registerPalette("dusk", buildPalette({ colors: art.colors }));
const environment = art.stack.apply({
  ...art.env, palette: "dusk", loop: seconds, bloom: { halo: 0 }, lights: { dither: 0 },
});
const stars = [[29, 26], [61, 35], [97, 19], [115, 44], [176, 30], [213, 38], [282, 26], [301, 50]];
const ripples = [[37, 116, 13], [85, 134, 11], [123, 123, 20], [181, 148, 14],
  [221, 126, 13], [253, 113, 10], [244, 145, 34], [271, 136, 18], [269, 154, 15]];

function lakeScene(app) {
  let time = 0;
  return {
    camera: { x: art.first[0], y: art.first[1] },
    enter() {
      app.renderer.setEnvironment(environment);
      app.renderer.preloadPalette("dusk");
      app.setLayers(bakeScene({ layers: art.stack.layers, stages: art.stages, view: size, size, seed: art.seed }));
    },
    update() { time = (time + STEP) % seconds; },
    time(secondsFromStart) { time = secondsFromStart % seconds; },
    render(renderer) {
      const phase = Math.floor(time * 10) / 60 * Math.PI * 2;
      for (const [i, [x, y]] of stars.entries()) {
        renderer.fx.rect(x, y, 1, 1, starlight, 0.44 + Math.sin(phase + i) * 0.17);
      }
      for (const [i, [x, y, length]] of ripples.entries()) {
        const shift = Math.round(Math.sin(phase + i * 1.7) * 4);
        renderer.fx.rect(x + shift, y, length, 1, 0x7f97b5, 0.22 + Math.cos(phase + i) * 0.07);
      }
      for (const [i, [x, y]] of [[27, 141], [77, 143], [88, 147], [259, 158]].entries()) {
        renderer.fx.rect(x + Math.round(Math.sin(phase + i) * 3), y + Math.round(Math.cos(phase + i) * 2),
          2, 1, 0xf6c389, 0.52 + Math.sin(phase + i) * 0.22);
      }
      for (const lamp of art.lamps) {
        renderer.addLight({ ...lamp, color: hexToLinear(lamp.color), kind: "point", soft: true });
      }
    },
    inspect: () => ({ warnings: art.warnings, loop: seconds }),
  };
}

const app = await createApp({
  canvas: document.getElementById("view"), width, height, seed: art.seed,
  rendererOptions: { depth: art.stack.depth }, scenes: { main: lakeScene }, initial: "main",
});
app.start();
