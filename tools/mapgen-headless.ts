// Bundle inside the pinned Mapgen4 checkout. Geometry and simulation come from upstream.
import fs from "node:fs";
import path from "node:path";
import {choosePoints} from "./generate-points.ts";
import {toPointsFile} from "./serialize-points.ts";
import {makeMesh} from "./mesh.ts";
import Terrain from "./map.ts";
import Geometry from "./geometry.ts";
import config from "./config.js";

const [operation, root, seedText, windText] = process.argv.slice(2);
const seed = Number(seedText);
config.spacing = 2.25;
const meshFile = path.join(root, "points.data");
function save(file, data) {
    fs.writeFileSync(file, Buffer.from(data.buffer, data.byteOffset, data.byteLength));
}

async function generate() {
    // The original UI reads knobs and registers input handlers at import time.
    // Its unpainted constraint generator only needs inert controls in this adapter.
    const element = {addEventListener() {}, classList: {remove() {}, add() {}}};
    globalThis.document = {getElementById: () => element, querySelectorAll: () => []};
    globalThis.window = {addEventListener() {}};
    globalThis.fetch = async () => new Response(fs.readFileSync(meshFile));
    const painting = (await import("./painting.ts")).default;
    const elevation = {seed, island: 0.5, noisy_coastlines: 0.01, hill_height: 0.02,
        mountain_jagged: 0, mountain_sharpness: 9.8, mountain_folds: 0.05, ocean_depth: 1.4};
    const biomes = {wind_angle_deg: 0, raininess: 0.9, rain_shadow: 0.5, evaporation: 0.5};
    const rivers = {flow: 0.2, lg_min_flow: 2.7, lg_river_width: -2.4};
    const {mesh, t_peaks} = await makeMesh();
    const map = new Terrain(mesh, t_peaks, config);
    painting.setElevationParam(elevation);
    map.assignElevation(elevation, {constraints: painting.constraints, size: painting.size});
    if (windText !== undefined) biomes.wind_angle_deg = Number(windText);
    map.assignRainfall(biomes);
    map.assignRivers(rivers);
    const count = mesh.numRegions + mesh.numTriangles;
    const positions = new Float32Array(count * 2), fields = new Float32Array(count * 2);
    const indices = new Int32Array(mesh.numSolidSides * 3);
    Geometry.setMeshGeometry(mesh, positions);
    Geometry.setMapGeometry(map, elevation.mountain_folds, indices, fields);
    const dir = path.join(root, "mapgen4-" + seed);
    fs.mkdirSync(dir, {recursive: true});
    for (const [name, values] of Object.entries({constraints:painting.constraints, elevation_t:map.elevation_t,
        elevation_r:map.elevation_r, flow_s:map.flow_s, rainfall_r:map.rainfall_r,
        downslope_s:map.s_downslope_t, height:rasterize(positions, indices, fields)})) {
        save(path.join(dir, name+".f32-or-i32"), values);
    }
    const lengths = mesh.length_s.slice(0,mesh.numSolidSides).sort();
    fs.writeFileSync(path.join(dir, "mesh.json"), JSON.stringify({elevation, biomes, rivers,
        meshSeed:config.mesh.seed, spacing:config.spacing, mountainSpacing:config.mountainSpacing,
        solidRegions:mesh.numSolidRegions, solidTriangles:mesh.numSolidTriangles,
        medianDirectedEdgeKm:lengths[Math.floor(lengths.length/2)] * 0.512}, null, 2));
}

// Sample the actual indexed 3D surface (including its folds) at 1 km cell centers.
function rasterize(positions, indices, fields) {
    const n = 512, scale = n / 1000;
    const raster = new Float32Array(n*n).fill(NaN);
    for (let i=0; i<indices.length; i+=3) {
        const [a,b,c] = indices.subarray(i,i+3);
        const ax=positions[2*a]*scale, ay=positions[2*a+1]*scale;
        const bx=positions[2*b]*scale, by=positions[2*b+1]*scale;
        const cx=positions[2*c]*scale, cy=positions[2*c+1]*scale;
        const det=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
        if (Math.abs(det)<1e-10) continue;
        const left=Math.max(0,Math.ceil(Math.min(ax,bx,cx)-0.5));
        const right=Math.min(n-1,Math.floor(Math.max(ax,bx,cx)-0.5));
        const top=Math.max(0,Math.ceil(Math.min(ay,by,cy)-0.5));
        const bottom=Math.min(n-1,Math.floor(Math.max(ay,by,cy)-0.5));
        for (let y=top; y<=bottom; y++) {
            for (let x=left; x<=right; x++) {
                const u=((by-cy)*(x+0.5-cx)+(cx-bx)*(y+0.5-cy))/det;
                const v=((cy-ay)*(x+0.5-cx)+(ax-cx)*(y+0.5-cy))/det;
                if (Math.min(u,v,1-u-v)>=-1e-7)
                    raster[y*n+x]=u*fields[2*a]+v*fields[2*b]+(1-u-v)*fields[2*c];
            }
        }
    }
    if (!raster.every(Number.isFinite)) throw Error("Incomplete mesh raster");
    return raster;
}
if (operation === "points") {
    fs.mkdirSync(root,{recursive:true});
    save(meshFile, toPointsFile(choosePoints(config.mesh.seed, config.spacing, config.mountainSpacing)));
} else if (operation === "generate") {
    await generate();
} else {
    throw Error("Expected points or generate");
}
