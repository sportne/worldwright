const $ = id => document.getElementById(id);
const svg = $("map"), width = data.width;
const nodes = new Map(data.graph.nodes.map(n => [n.cell,n]));
const reaches = new Map(data.graph.reaches.map(r => [r.id,r]));
function numbers(encoded) {
  const bytes=Uint8Array.from(atob(encoded), c=>c.charCodeAt(0));
  return new DataView(bytes.buffer);
}
const heights=numbers(data.elevation), depths=numbers(data.fill);
const lakes=new Map((data.graph.lakes || []).map(lake=>[lake.cell,lake]));
const lakeCells=data.lakeCells ? numbers(data.lakeCells) : null;
const coords = cell => [cell % width + .5, Math.floor(cell / width) + .5];
const line = r => "M"+r.cells.map(c=>coords(c).join(",")).join("L");
function path(group, reach) {
  const p=document.createElementNS(svg.namespaceURI,"path");
  p.setAttribute("vector-effect","non-scaling-stroke"); p.setAttribute("d",line(reach)); p.dataset.id=reach.id; group.append(p);
}
$("title").textContent="Region "+data.seed;
if(data.climate?.settings.kind){const kind=data.climate.settings.kind;$("subtitle").textContent+=" · "+kind[0].toUpperCase()+kind.slice(1)+" climate";}
document.title="Region "+data.seed+" · Worldwright";
for(const [id,src] of [["relief",data.base],["boundary",data.divides],["fill",data.depressions]]) {
  const img=$(id); img.setAttribute("width",width); img.setAttribute("height",data.height); img.setAttribute("href",src);
}
if(data.lakeImage){
  const image=$("lakeLayer");
  image.setAttribute("width",width);image.setAttribute("height",data.height);image.setAttribute("href",data.lakeImage);
  $("lakePanel").hidden=false;
  for(const lake of [...lakes.values()].sort((a,b)=>b.area_km2-a.area_km2 || a.cell-b.cell))
    $("lakeChoices").add(new Option("Lake "+lake.cell+" · "+lake.area_km2+" km²",lake.cell));
  if(!lakes.size)$("lakeInfo").textContent="No natural lakes at ordinary flow.";
}
const climate=data.climate;
const climateFields=climate && Object.fromEntries(["biome","temperature","moisture","rain"].map(k=>[k,numbers(climate[k])]));
const geologyFields={};
for(const [key,title] of [["bedrock","Bedrock units"],["exposure","Bedrock exposure"]]){
  if(data.geology?.[key]){
    geologyFields[key]=numbers(data.geology[key].codes);
    $("styleChoice").add(new Option(title,key));
  }
}
if(climate){
  $("mapStyles").hidden=false;
  $("styleChoice").onchange=()=>{
    const mode=$("styleChoice").value;
    $("relief").setAttribute("href",mode==="relief"?data.base:climate.images[mode]);
    $("reliefKey").hidden=mode!=="relief";
    $("lakeLayer").setAttribute("visibility",mode==="relief"?"visible":"hidden");
    const key=$("climateKey");
    key.replaceChildren();
    if(mode==="relief")return;
    const {biomes,families}=climate.settings;
    // The key lists only the biomes and families this region has.
    const present=new Set(new Uint8Array(climateFields.biome.buffer));
    const shown=biomes.filter((_,code)=>present.has(code));
    const geology=data.geology?.[mode];
    const items=geology?geology.present.map(code=>geology.legend[code]):
      mode==="detailed"?shown:mode==="grouped"?families.filter((_,i)=>shown.some(b=>b.family===i)):
      climate.scales[mode].map(([value,color])=>({label:value+(mode==="temperature"?" °C":"×"),color}));
    for(const {label,color} of [...items,{label:"Lake",color:"#34779a"},{label:"Sea",color:"#9bc2cd"}]){
      const item=document.createElement("span"),swatch=document.createElement("i");
      swatch.style.backgroundColor=color;item.append(swatch,label);key.append(item);
    }
  };
  const initialMode=new URLSearchParams(location.hash.slice(1)).get("layer");
  if(Object.hasOwn(climate.images,initialMode)){
    $("styleChoice").value=initialMode;$("styleChoice").onchange();
  }
}
for(const r of reaches.values()) {
  path($("streams"),r); path($("hit"),r);
  if(r.flow_m3s !== undefined)
    $("streams").lastElementChild.setAttribute("stroke-width",Math.min(2,.45+.36*Math.log1p(r.flow_m3s)));
  $("choices").add(new Option("Reach "+r.id,r.id));
}
function sample(cell) {
  const [x,y]=coords(cell), z=heights.getFloat32(cell*4,true), f=depths.getFloat32(cell*4,true);
  $("marker").setAttribute("cx",x); $("marker").setAttribute("cy",y); $("marker").setAttribute("visibility","visible");
  $("sample").textContent=x+" km east · "+y+" km south\nTerrain "+Math.round(z)+" m · fill "+Math.round(f)+" m";
  if(climate){
    const code=climateFields.biome.getUint8(cell),{biomes,families,water_code}=climate.settings;
    const cover=code===water_code?(lakeCells?.getInt32(cell*4,true)>=0?"Lake":"Sea"):
      biomes[code].label+" · "+families[biomes[code].family].label;
    $("sample").textContent+="\n"+cover+" · "+climateFields.temperature.getFloat32(cell*4,true).toFixed(1)+" °C annual mean"+
      "\n"+Math.round(climateFields.rain.getFloat32(cell*4,true))+" mm/year · moisture ratio "+climateFields.moisture.getFloat32(cell*4,true).toFixed(2);
  }
  if(lakeCells){
    const lake=lakes.get(lakeCells.getInt32(cell*4,true));
    if(lake)$("sample").textContent+="\nLake "+lake.cell+" · "+(lake.level_m-z).toFixed(1)+" m deep at this cell";
  }
  if(geologyFields.bedrock){
    const unit=data.geology.bedrock.legend[geologyFields.bedrock.getUint8(cell)];
    const surface=data.geology.exposure.legend[geologyFields.exposure.getUint8(cell)];
    $("sample").textContent+="\nBedrock: "+unit.label+" · "+(surface?surface.label:"Submerged");
  }
  $("sample").style.whiteSpace="pre-line";
}
function link(container,label,id) {
  const b=document.createElement("button"); b.textContent=label; b.onclick=()=>select(id); container.append(b);
}
function select(id) {
  const r=reaches.get(id); if(!r)return;
  $("choices").value=id; $("rivers").checked=true; riverVisibility();
  const start=nodes.get(r.start), end=nodes.get(r.end);
  const trace=$("trace"); trace.replaceChildren();
  let cursor=r, terminal=end;
  while(cursor){path(trace,cursor);terminal=nodes.get(cursor.end);cursor=reaches.get(terminal.downstream);}
  const destination={frame:"the region boundary",lake:"closed lake "+terminal.cell,ocean:"the sea",water:"the waterline"};
  const flow=r.flow_m3s === undefined ? "" : " · "+formatFlow(r.flow_m3s)+" ordinary flow";
  $("reachInfo").textContent=r.length_km.toFixed(1)+" km"+flow+" · "+(r.area_km2 ?? end.area_km2).toLocaleString()+" km² catchment. The trace ends at "+destination[terminal.terminal]+".";
  const controls=$("connections");controls.replaceChildren();
  if(lakes.has(end.cell)){
    const b=document.createElement("button");b.textContent="Inspect receiving lake "+end.cell;
    b.onclick=()=>showLake(end.cell,true);controls.append(b);
  }
  function row(label,ids){
    if(!ids.length)return;
    const p=document.createElement("div");p.className="actions";
    p.append(label+" "); for(const other of ids)link(p,other,other); controls.append(p);
  }
  row("Upstream",start.upstream);row("Downstream",end.downstream?[end.downstream]:[]);
  const [cx,cy]=coords(r.start);
  if(cx<x || cy<y || cx>x+span || cy>y+span){x=cx-span/2;y=cy-span/2;view();}
  sample(r.start);
}
function formatFlow(q){return q < .1 ? (q*1000).toFixed(1)+" L/s" : q.toFixed(2)+" m³/s";}
function showLake(id,focus){
  const lake=lakes.get(id);
  if(!lake)return;
  $("lakeChoices").value=String(id);
  const node=nodes.get(id),links=$("lakeLinks");links.replaceChildren();
  $("lakeInfo").textContent=lake.area_km2+" km² · surface "+lake.level_m.toFixed(1)+" m · "+
    (lake.outlet_cells.length ? "Surface outlet carries "+formatFlow(lake.outflow_m3s)+"." : "No surface outflow at ordinary supply.");
  for(const rid of node?.upstream || [])link(links,"Inlet "+rid,rid);
  if(node?.downstream)link(links,"Follow outlet",node.downstream);
  if(focus){
    const cell=lake.outlet_cells[0] ?? lake.cell,[cx,cy]=coords(cell);
    span=Math.min(width,Math.max(32,Math.sqrt(lake.area_km2)*7));x=cx-span/2;y=cy-span/2;view();sample(cell);
    $("trace").replaceChildren();
    $("choices").selectedIndex=-1;$("connections").replaceChildren();
    $("reachInfo").textContent="Select a reach or follow a lake inlet or outlet.";
  }
}
$("lakeChoices").onchange=()=>showLake(Number($("lakeChoices").value),true);
function riverVisibility(){
  for(const id of ["streams","hit","trace"])$(id).style.display=$("rivers").checked?"":"none";
}
$("rivers").onchange=riverVisibility;
for(const [control,layer] of [["divides","boundary"],["depressions","fill"]])
  $(control).onchange=()=>$(layer).setAttribute("visibility",$(control).checked?"visible":"hidden");
$("choices").onchange=()=>select($("choices").value);
let x=0,y=0,span=width;
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
function view(){
  x=clamp(x,0,width-span);y=clamp(y,0,width-span);svg.setAttribute("viewBox",[x,y,span,span].join(" "));
  $("marker").setAttribute("r",span*.005);$("marker").setAttribute("stroke-width",span*.0015);
  for(const mark of $("villages").children){
    mark.setAttribute("transform",`translate(${mark.dataset.position}) scale(${span/width})`);
  }
  const km=span>=256?100:span>=100?25:10;
  $("distance").textContent=km+" km";$("scale").style.width=(100*km/span/.55)+"%";
}
function zoom(f,cx=x+span/2,cy=y+span/2){
  const next=clamp(span*f,32,width);x=cx-(cx-x)*next/span;y=cy-(cy-y)*next/span;span=next;view();
}
$("in").onclick=()=>zoom(.5);$("out").onclick=()=>zoom(2);$("fit").onclick=()=>{span=width;view();};
$("deep").onclick=()=>{
  $("depressions").checked=true;$("depressions").onchange();
  const [cx,cy]=coords(data.deepest);span=100;x=cx-span/2;y=cy-span/2;view();sample(data.deepest);if(lakeCells)showLake(lakeCells.getInt32(data.deepest*4,true),false);
};
function position(e){
  const p=svg.createSVGPoint();p.x=e.clientX;p.y=e.clientY;return p.matrixTransform(svg.getScreenCTM().inverse());
}
svg.addEventListener("wheel",e=>{e.preventDefault();const p=position(e);zoom(e.deltaY<0?.8:1.25,p.x,p.y);},{passive:false});
let drag=null;
svg.onpointerdown=e=>{if(e.button!==0)return;drag={cx:e.clientX,cy:e.clientY,x,y,id:e.target.dataset.id,feature:e.target.closest("[data-feature]")?.dataset.feature,moved:false};svg.setPointerCapture(e.pointerId);};
svg.onpointermove=e=>{
  if(!drag)return;const dx=e.clientX-drag.cx,dy=e.clientY-drag.cy;
  if(Math.hypot(dx,dy)>3)drag.moved=true;
  if(drag.moved){const k=span/svg.getBoundingClientRect().width;x=drag.x-dx*k;y=drag.y-dy*k;view();}
};
svg.onpointerup=e=>{
  if(!drag)return;
  if(!drag.moved){const p=position(e);if(drag.feature)inspectFeature(drag.feature);else if(drag.id)select(drag.id);
    const cell=clamp(Math.floor(p.y),0,data.height-1)*width+clamp(Math.floor(p.x),0,width-1);
    sample(cell);if(lakeCells)showLake(lakeCells.getInt32(cell*4,true),false);}
  drag=null;
};
svg.onpointercancel=()=>{drag=null;};
view();
