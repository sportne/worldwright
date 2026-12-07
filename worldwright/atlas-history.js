const living = data.living;
const years = living.years;
const stages = living.stages;
const bits = living.role_bits;
const sites = living.sites;
const livelihoods = {crop:["farming","#bc6619"], grazing:["herding","#74448c"], fishing:["fishing","#106f91"], hunting:["hunting and gathering","#c23b6b"]};
// Generator 16 records hunting and gathering; earlier histories have only the first three.
const foods = () => Object.keys(livelihoods).filter(good => living.sites.some(s => s[good]));
const peoples = living.peoples;
const peopleColors = ["#c8553d","#2d7dd2","#e0a526","#3f8f4f","#8e5bb5","#5c6b73","#d17aa5","#7a5c3e"];
// A, B, ... Z, then AA, AB, ...
const peopleLetter = k => (k>=26?String.fromCharCode(64+Math.floor(k/26)):"")+String.fromCharCode(65+k%26);
// Names from the lore file, where the region has one; otherwise ids and letters.
const names = {places:{}, peoples:{}, meanings:{}, formed:{}, ...data.names};
const placeName = id => names.places[id] ?? "place "+id;
const peopleName = k => names.peoples[k] ?? "People "+peopleLetter(k);
const polityKinds = living.polity_kinds;
const polityYears = living.polities;
const polityColors = ["#c8553d","#2d7dd2","#e0a526","#3f8f4f","#8e5bb5","#d17aa5","#7a5c3e","#1b998b","#f46036","#5c6b73"];
const polityCache = {};
// Reigns, generator 15 on: [capital, house, start, end, began, ended], reign k+1 at index k.
const reigns = living.reigns ?? [];
const reignsAt = {};
const houseFounder = {};
reigns.forEach((r,k)=>{(reignsAt[r[0]] ??= []).push(k); houseFounder[r[1]] ??= k;});
const beganText = {founded:"founding the house", heir:"as heir", contested:"after a contested succession", breakaway:"breaking away at a ruler's death", rebellion:"by rebellion", restored:"restoring the house after a ruler's death left the seat alone"};
function reignInfo(site, year){
  const at=reignsAt[site.id] ?? [];
  const k=at.find(k=>reigns[k][2]<=year && (reigns[k][3]===null || reigns[k][3]>year));
  if(k===undefined)return null;
  const [,house,start]=reigns[k];
  const ruler=names.rulers?.[k+1] ?? "A ruler";
  // A house the lore does not name is told by where and when it was founded, unless this reign
  // founded it.
  const [seat,,founded]=reigns[houseFounder[house]];
  const houseName=names.houses?.[house] ? " of the "+names.houses[house]
    : houseFounder[house]===k ? ""
    : " of a house founded "+(seat===site.id ? "here" : "at "+placeName(seat))+" in "+founded;
  const nth=at.indexOf(k)+1;
  return ruler+houseName+" has reigned since "+start+", "+beganText[living.reign_began[reigns[k][4]]]+" · reign "+nth+" at this seat";
}
function politiesAt(i){
  if(!polityCache[i]){
    const list=[...polityYears[i]].sort((a,b)=>b[2]-a[2]||a[0]-b[0]);
    const byCapital=Object.fromEntries(list.map(([c,k,n])=>[c,{kind:polityKinds[k],places:n}]));
    const colour=Object.fromEntries(list.slice(0,polityColors.length).map(([c],n)=>[c,polityColors[n]]));
    polityCache[i]={list,byCapital,colour};
  }
  return polityCache[i];
}
const travelStyles = {
  road: {label:"Road worn by heavy traffic", color:"#6b4a2b", width:1.9},
  trail: {label:"Trade route used this decade", color:"#8a4b70", width:1.1},
  boat: {label:"Boat passage", color:"#204d78", width:1.6, dash:"4 2"},
  expedition: {label:"Selected founding journey", color:"#a23f2b", width:2.2, dash:"5 2.5"},
};
const capitalize = text => text[0].toUpperCase()+text.slice(1);
const countLabel = (count, word) => count.toLocaleString()+" "+word+(count===1?"":"s");
const yearIndex = () => years.indexOf(Number($("year").value));
const siteKey = site => "s"+site.id;
const routeKey = i => "r"+i;
const depositKey = dep => "d"+dep.cell+"-"+dep.mineral;
const stageOf = households => [...stages].reverse().find(s => households >= s.min_households);
const stageIndex = households => stages.indexOf(stageOf(households));
const has = (site, i, role) => ((site.roles[i] ?? 0) & bits[role]) !== 0;
const present = (site, i) => site.households[i] !== null;
const abandoned = (site, i) => present(site, i) && has(site, i, "abandoned");
const occupied = (site, i) => present(site, i) && !abandoned(site, i);
const siteName = (site, i) => occupied(site, i) ? capitalize(stageOf(site.households[i]).name)+" "+(names.places[site.id] ?? site.id) : "Abandoned site "+(names.places[site.id] ?? site.id);
let playing = null;

function svgMark(parent,tag,attrs) {
  const el=document.createElementNS(svg.namespaceURI,tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  parent.append(el);
  return el;
}

function mainLivelihood(site, i) {
  let best=null, amount=0;
  for(const good of Object.keys(livelihoods)){
    if((site[good]?.[i] ?? 0) > amount){best=good; amount=site[good][i];}
  }
  return best;
}

function majorityPeople(site, i) {
  const shares=site.identity?.[i];
  if(!shares)return null;
  return shares.indexOf(Math.max(...shares));
}

function sharesText(shares) {
  return shares.map((s,k)=>[s,k]).filter(([s])=>s>=5).sort((a,b)=>b[0]-a[0]).map(([s,k])=>(names.peoples[k] ?? peopleLetter(k))+" "+s+"%").join(" · ");
}

function roles(site, i) {
  const list=[];
  const main=mainLivelihood(site,i);
  if(main)list.push(livelihoods[main][0]);
  for(const role of ["market","town","city","mine","workshop","salt","quarry"])if(has(site,i,role))list.push(role==="town"||role==="city"?role+" food hub":role==="salt"?"salt works":role);
  return list;
}

const foundingRecords = new Map();
const resettlementRecords = new Map();
for (const record of Object.values(data.statements.records)) {
  if (!record.type_id.startsWith("event.settlement_founded.")) continue;
  const site = Number(record.roles.settlement.split(":")[1]);
  if (record.type_id.endsWith(".resettled")) resettlementRecords.set(site + "/" + record.values.year, record);
  else foundingRecords.set(site, record);
}

function statementText(record, mode = "native") {
  const {catalog, names} = data.statements;
  const words = {...record.values};
  for (const [key, ref] of Object.entries(record.roles)) words[key] = ref === null ? "unknown" : names[ref][mode];
  for (const [key, term] of Object.entries(record.terms)) words[key] = catalog.terms[term];
  return catalog.types[record.type_id].replace(/{(\w+)}/g, (_, key) => words[key]);
}

function founding(site) {
  const record = foundingRecords.get(site.id);
  let text = record ? statementText(record) : "Founded in " + site.founded +
    (site.parent == null ? "." : " by households from " + placeName(site.parent) + ".");
  if(site.cause==="founding group")return text;
  if(site.cause==="drift landing")return text+" Their vessel went astray on a trade route and came ashore on this island.";
  if(site.cause==="refuge")text+=" The settlers fled after raiders from "+placeName(site.raider)+(site.outcome==="seized"?" seized their home.":" drove them out.");
  if(site.marginal)text+=" They settled on hard ground that other settlers passed over.";
  if(site.island)text+=" The settlement is on an island.";
  if(site.cause==="longer expedition")text+=" The expedition covered "+site.journey_cost.toFixed(1)+" travel units.";
  if(site.by_boat)text+=" The journey included a boat passage.";
  if(site.kind==="pioneer")text+=" The settlers cleared their first fields from woodland.";
  if(site.kind==="well")text+=" With no lake or river nearby, the village relies on a well that can supply at most "+countLabel(site.well_households,"household")+".";
  return text;
}

function siteInfo(site) {
  const i=yearIndex(), year=years[i];
  const kinds=occupied(site,i)?roles(site,i):[];
  const formed=names.formed[site.id], note=[];
  if(names.meanings[site.id])note.push("“"+names.meanings[site.id]+"”");
  if(formed)note.push("named "+formed[0]+" in "+formed[1]);
  const meaning=note.length?" ("+note.join(", ")+")":"";
  const info=[siteName(site,i)+meaning+(kinds.length?" · "+kinds.join(", "):""), founding(site)];
  for(const [resettled,parent] of site.resettlements ?? []){
    const record = resettlementRecords.get(site.id + "/" + resettled);
    if(resettled<=year)info.push(record ? statementText(record) : "Resettled in "+resettled+" by households from "+placeName(parent)+".");
  }
  if(occupied(site,i)){
    const h=site.households[i];
    const before=i>0 && present(site,i-1) ? h-site.households[i-1] : null;
    info.push("",countLabel(Math.round(h*10)/10,"household")+" in "+year+(before===null?"":" · "+(before>=0?"+":"")+before.toFixed(1)+" in the last decade"));
    info.push("Local food this decade · "+foods().map(good=>livelihoods[good][0]+" "+site[good][i].toFixed(1)).join(" · "));
    info.push("Food imports "+site.imports[i].toFixed(1)+" · exports "+site.exports[i].toFixed(1)+" · stores "+site.stocks[i].toFixed(1));
    if(site.querns_used?.[i])info.push("Querns used this decade: "+site.querns_used[i]+".");
    if(site.identity?.[i])info.push("Identifies as "+sharesText(site.identity[i])+" · descends from "+sharesText(site.descent[i]));
    const capital=site.polity?.[i];
    const polity=capital!=null?politiesAt(i).byCapital[capital]:null;
    if(polity){
      const role=site.polity_role[i];
      const realm=names.realms?.[site.id];
      const where=role===2?"Capital of "+(realm?"the "+polity.kind+" of "+realm:(polity.kind==="empire"?"an ":"a ")+polity.kind):(role===1?"Provincial seat of the "+polity.kind:role===3?"Vassal seat of the "+polity.kind:"Part of the "+polity.kind)+" ruled from "+placeName(capital);
      info.push(where+" · "+countLabel(polity.places,"place"));
    }
    const reign=reignInfo(site,year);
    if(reign)info.push(reign);
  }
  const recent=living.events.filter(e=>e.site===site.id && e.year<=year && e.type!=="settlement_founded").slice(-5);
  if(recent.length){
    info.push("","Recent events");
    for (const event of recent) {
      const record = data.statements.records["event:" + event.id];
      info.push(record ? statementText(record) : event.year + " · " + event.type.replaceAll("_", " "));
    }
  }
  return info.join("\n");
}

function routeInfo(i) {
  const route=living.routes[i];
  const mode=route.transfers.length?"Overland and by boat":"Overland";
  const info=[mode+" between places "+route.a+" and "+route.b, "Base travel cost · "+route.cost.toFixed(1)+" units"];
  if(route.crossings.length)info.push(countLabel(route.crossings.length,"river crossing"));
  info.push(living.active_routes[yearIndex()].includes(i)?"Carried goods this decade.":"Not used this decade.");
  for(const [year,buyer,amount] of living.quern_shipments?.[i] ?? []){
    if(year===years[yearIndex()])info.push(amount+" querns delivered to "+placeName(buyer)+".");
  }
  return info.join("\n");
}

function depositInfo(dep) {
  const year=years[yearIndex()];
  const info=[dep.mineral+(dep.salt||dep.quern?"":" deposit")+" · "+coords(dep.cell).join(", ")+" km"];
  if(dep.trace)info.push("Mapped copper trace through "+countLabel(dep.trace.length,"cell")+".");
  if(dep.found<=year)info.push("Found in year "+dep.found+" by prospectors from "+placeName(dep.finder)+".");
  if(dep.deep<=year)info.push("Deep workings opened in year "+dep.deep+" at half the original yield.");
  const last=dep.worked?.findLast(([worked])=>worked<=year);
  if(last){
    const [worked,place]=last;
    info.push(worked===year?"Worked this decade from "+placeName(place)+".":"Last worked in year "+worked+" from "+placeName(place)+".");
    if(dep.quern)info.push("Querns produced that decade: "+last[2]+".");
  }
  else if(dep.quern)info.push("Potential quern stone. No recorded working by this year.");
  return info.join("\n");
}

function showHouseholdHistory(site) {
  const rows=$("householdRows");
  rows.replaceChildren();
  const now=yearIndex();
  const entries=site ? years.map((year,i)=>i).filter(i=>i<=now && present(site,i) && (years[i]%50===0 || years[i]===site.founded || i===now)) : [];
  $("householdHistory").hidden=!entries.length;
  for(const i of entries){
    const row=rows.insertRow();
    if(i===now)row.setAttribute("aria-current","step");
    const size=occupied(site,i)?capitalize(stageOf(site.households[i]).name):"Abandoned";
    for(const value of [years[i],site.households[i].toFixed(1),size])row.insertCell().textContent=value;
  }
}

function inspectFeature(key, focus=false) {
  $("placeChoice").value=key;
  const site=sites.find(s=>siteKey(s)===key);
  const routeIndex=key.startsWith("r")?Number(key.slice(1)):-1;
  const route=living.routes[routeIndex];
  const deposit=living.deposits.find(d=>depositKey(d)===key);
  $("historyInfo").textContent=site?siteInfo(site):route?routeInfo(routeIndex):deposit?depositInfo(deposit):"";
  showHouseholdHistory(site);
  $("selectedJourney").replaceChildren();
  const journey=route ?? (site?.journey!==undefined ? living.routes[site.journey] : null);
  if(journey && $("inhabited").checked){
    svgMark($("selectedJourney"),"path",{d:line({cells:journey.path}),fill:"none",stroke:"#f7d85e","stroke-width":6,"stroke-linejoin":"round","stroke-linecap":"round","vector-effect":"non-scaling-stroke"});
    if(!route){
      travelPath($("selectedJourney"),line({cells:journey.path}),travelStyles.expedition);
      drawBoatLeg($("selectedJourney"),journey);
    }
  }
  for(const mark of $("map").querySelectorAll("[data-feature]")){
    if(mark.dataset.feature===key && !route)mark.setAttribute("filter","drop-shadow(0 0 2px #ffde75)");
    else mark.removeAttribute("filter");
  }
  if(!focus || !key)return;
  const cell=site?.id ?? deposit?.cell ?? route?.path[Math.floor(route.path.length/2)];
  if(cell===undefined)return;
  const [cx,cy]=coords(cell);
  if(cx<x || cy<y || cx>x+span || cy>y+span){x=cx-span/2;y=cy-span/2;view();}
}

function stageRadius(index){
  return 1.6+index*0.9;
}

function villageMarker(site, i){
  const [cx,cy]=coords(site.id);
  const group=svgMark($("villages"),"g",{
    "data-feature":siteKey(site),"data-position":cx+" "+cy,
    transform:`translate(${cx} ${cy}) scale(${span/width})`,cursor:"pointer",
  });
  if(abandoned(site,i)){
    svgMark(group,"circle",{r:2,fill:"#f5f3ec",stroke:"#6b6458","stroke-width":.7});
    svgMark(group,"path",{d:"M-1.2 -1.2L1.2 1.2M-1.2 1.2L1.2 -1.2",stroke:"#6b6458","stroke-width":.7});
  }else{
    const radius=stageRadius(stageIndex(site.households[i]));
    if(["market","mine","workshop","salt","quarry"].some(role=>has(site,i,role))){
      svgMark(group,"circle",{r:radius+1.4,fill:"#eab04e",stroke:"#4c341f","stroke-width":.6});
    }
    const main=mainLivelihood(site,i);
    const edge=site.island||site.cause==="longer expedition"?"#a23f2b":"white";
    const mode=$("placeColour").value;
    const people=mode==="people"?majorityPeople(site,i):null;
    const fill=mode==="polity"?(politiesAt(i).colour[site.polity?.[i]] ?? "#a8a79e")
      :people!==null?peopleColors[people%peopleColors.length]:main?livelihoods[main][1]:"#4b5c51";
    svgMark(group,"circle",{r:radius,fill,stroke:edge,"stroke-width":site.island?1.1:.7});
  }
  svgMark(group,"circle",{r:4,fill:"transparent"});
  svgMark(group,"title",{}).textContent=siteName(site,i)+(occupied(site,i)?" · "+countLabel(Math.round(site.households[i]),"household"):"");
}

function travelPath(parent,shape,style) {
  const {color,width,dash}=style;
  const attrs={d:shape,fill:"none","stroke-linecap":"round","stroke-linejoin":"round","vector-effect":"non-scaling-stroke"};
  svgMark(parent,"path",{...attrs,stroke:"#fff4dc","stroke-width":width+1.3});
  const stroke=svgMark(parent,"path",{...attrs,stroke:color,"stroke-width":width});
  if(dash)stroke.setAttribute("stroke-dasharray",dash);
}

function drawBoatLeg(parent, route) {
  if(!route.transfers.length)return;
  const [boarding,landing]=route.transfers;
  travelPath(parent,line({cells:[boarding[0],...route.boat,landing[1]]}),travelStyles.boat);
}

function drawJourney(i) {
  const route=living.routes[i];
  const group=svgMark($("journeys"),"g",{"data-feature":routeKey(i),cursor:"pointer"});
  const shape=line({cells:route.path});
  travelPath(group,shape,travelStyles.trail);
  drawBoatLeg(group,route);
  svgMark(group,"path",{d:shape,fill:"none",stroke:"transparent","stroke-width":6,"pointer-events":"stroke","vector-effect":"non-scaling-stroke"});
  svgMark(group,"title",{}).textContent=placeName(route.a)+" ↔ "+placeName(route.b);
}

function roadsAt(year) {
  const active=(built,ended)=>built<=year && (ended===null || year<ended);
  const cells=living.roads.filter(([,built,ended])=>active(built,ended)).map(([cell])=>cell);
  const edges=living.road_edges.filter(([,,built,ended])=>active(built,ended));
  return {cells,edges};
}

function drawRoads({cells,edges}) {
  const joined=new Set();
  let shape="";
  for(const [a,b] of edges){
    const [ax,ay]=coords(a), [bx,by]=coords(b);
    shape+=`M${ax} ${ay}L${bx} ${by}`;
    joined.add(a).add(b);
  }
  for(const cell of cells){
    if(joined.has(cell))continue;
    const [cx,cy]=coords(cell);
    shape+=`M${cx} ${cy}l0 0`;
  }
  if(shape)travelPath($("infrastructure"),shape,travelStyles.road);
}

function optionGroup(label) {
  const group=document.createElement("optgroup");
  group.label=label;
  $("placeChoice").append(group);
  return group;
}

function showHistory(){
  const i=yearIndex(), year=years[i];
  $("yearLabel").textContent="Year "+year;
  const visible=sites.filter(s=>present(s,i));
  const live=visible.filter(s=>occupied(s,i));
  const households=live.reduce((sum,s)=>sum+s.households[i],0);
  const towns=live.filter(s=>s.households[i]>=stages[3].min_households && s.households[i]<stages[4].min_households).length;
  const cities=live.filter(s=>s.households[i]>=stages[4].min_households).length;
  const markets=live.filter(s=>has(s,i,"market")).length;
  const active=living.active_routes[i];
  const road=roadsAt(year);
  const roadKm=road.edges.reduce((distance,[a,b])=>{
    const [ax,ay]=coords(a), [bx,by]=coords(b);
    return distance+Math.hypot(ax-bx,ay-by);
  },0);
  const lines=[countLabel(live.length,"place")+" · "+countLabel(Math.round(households),"household"),
    countLabel(towns,"town")+" and "+countLabel(cities,"city").replace("citys","cities")+" by size · "+countLabel(markets,"market"),
    countLabel(active.length,"trade route")+" used this decade"+(roadKm?" · about "+Math.round(roadKm).toLocaleString()+" km of road":"")];
  const ruins=visible.length-live.length;
  if(ruins)lines.push(countLabel(ruins,"abandoned site"));
  if(polityYears.length){
    const count=Object.fromEntries(polityKinds.map(k=>[k,0]));
    for(const [,k] of polityYears[i])count[polityKinds[k]]++;
    lines.push(countLabel(count.kingdom,"kingdom")+" · "+countLabel(count.empire,"empire")+" · "+countLabel(count["city-state"],"city-state")+" · "+countLabel(count.chiefdom,"chiefdom"));
  }
  if($("placeColour").value!=="livelihood")colourLegend();
  $("historySummary").textContent=lines.join("\n");
  const choice=$("placeChoice"), prior=choice.value;
  choice.replaceChildren(new Option("Choose a place or route",""));
  for(const id of ["villages","infrastructure","journeys","occurrences"])$(id).replaceChildren();
  const shown=$("inhabited").checked;
  const places=optionGroup("Places");
  for(const s of [...visible].sort((a,b)=>b.households[i]-a.households[i])){
    places.append(new Option(siteName(s,i)+(occupied(s,i)?" · "+countLabel(Math.round(s.households[i]),"household"):""),siteKey(s)));
  }
  const routes=optionGroup("Trade routes this decade");
  for(const r of active){
    routes.append(new Option(placeName(living.routes[r].a)+" ↔ "+placeName(living.routes[r].b),routeKey(r)));
    if(shown)drawJourney(r);
  }
  if($("roads").checked)drawRoads(road);
  if(shown)for(const s of [...visible].sort((a,b)=>a.households[i]-b.households[i]))villageMarker(s,i);
  if($("minerals").checked){
    const group=optionGroup("Mineral and stone sources");
    for(const dep of living.deposits){
      if(dep.found>year)continue;
      const [cx,cy]=coords(dep.cell);
      const fill=dep.quern?"#796235":dep.salt?"#f4f1e8":dep.mineral==="copper"?"#bc6035":"#4d5261";
      if(dep.trace?.length>1)svgMark($("occurrences"),"path",{d:line({cells:dep.trace}),fill:"none",stroke:fill,"stroke-width":1.3,"data-feature":depositKey(dep)});
      const mark=svgMark($("occurrences"),"rect",{"data-feature":depositKey(dep),x:cx-1.8,y:cy-1.8,width:3.6,height:3.6,fill,stroke:"#444b44","stroke-width":.55,cursor:"pointer"});
      svgMark(mark,"title",{}).textContent=dep.mineral+(dep.salt||dep.quern?"":" deposit");
      group.append(new Option(dep.mineral+" · "+cx+", "+cy,depositKey(dep)));
    }
  }
  inspectFeature([...choice.options].some(o=>o.value===prior)?prior:"");
}

function legendEntry(id,label,style) {
  const entry=document.createElement("span"), swatch=document.createElement("i");
  for(const [key,value] of Object.entries(style))swatch.style.setProperty(key,value);
  entry.append(swatch,label);
  $(id).append(entry);
}

function colourLegend(){
  $("roleLegend").replaceChildren();
  if($("placeColour").value==="people"){
    // Refuge peoples are listed only while some place identifies with them.
    const i=yearIndex(), held=new Set(sites.map(s=>majorityPeople(s,i)));
    for(const p of peoples){
      const origin=p.year===undefined?"founding group at "+placeName(p.founder):"refuge people begun at "+placeName(p.founder)+" in "+p.year;
      if(p.year===undefined||held.has(p.id))legendEntry("roleLegend",peopleName(p.id)+" · "+origin,{"background-color":peopleColors[p.id%peopleColors.length]});
    }
  }else if($("placeColour").value==="polity"){
    const {list,colour}=politiesAt(yearIndex());
    for(const [c,k,n] of list.slice(0,polityColors.length))legendEntry("roleLegend",capitalize(polityKinds[k])+" ruled from "+placeName(c)+" · "+countLabel(n,"place"),{"background-color":colour[c]});
    legendEntry("roleLegend","other polities and independent places",{"background-color":"#a8a79e"});
  }else{
    for(const good of foods())legendEntry("roleLegend",livelihoods[good][0],{"background-color":livelihoods[good][1]});
  }
  legendEntry("roleLegend","red edge: longer expedition, island or drift landing",{"background-color":"#fff","border":"2px solid #a23f2b"});
}

function step(delta){
  const next=clamp(yearIndex()+delta,0,years.length-1);
  $("year").value=years[next];
  showHistory();
  return next;
}

function initHistory(){
  $("historyPanel").hidden=false;
  for(const key of ["road","trail","boat","expedition"]){
    const {label,color,width,dash}=travelStyles[key];
    legendEntry("travelLegend",label,{"--mark-color":color,"--mark-width":width+"px","--mark-style":dash?"dashed":"solid"});
  }
  colourLegend();
  $("placeColourRow").hidden=!peoples.length;
  $("placeColour").querySelector('option[value="polity"]').hidden=!polityYears.length;
  $("placeColour").onchange=()=>{colourLegend();showHistory();};
  for(const [index,stage] of stages.entries()){
    const max=stages[index+1]?.min_households;
    const range=max===undefined?stage.min_households+"+":stage.min_households+"–"+(max-1);
    legendEntry("sizeLegend",capitalize(stage.name)+" · "+range+" households",{"--mark-size":stageRadius(index)*2.4+"px"});
  }
  $("year").min=years[0];$("year").max=years.at(-1);$("year").value=years.at(-1);
  $("year").oninput=showHistory;
  $("yearBack").onclick=()=>step(-1);
  $("yearNext").onclick=()=>step(1);
  $("yearPlay").onclick=()=>{
    if(playing){clearInterval(playing);playing=null;$("yearPlay").textContent="Play";return;}
    if(yearIndex()===years.length-1){$("year").value=years[0];showHistory();}
    $("yearPlay").textContent="Pause";
    playing=setInterval(()=>{if(step(1)===years.length-1){clearInterval(playing);playing=null;$("yearPlay").textContent="Play";}},350);
  };
  for(const id of ["minerals","inhabited","roads"])$(id).onchange=showHistory;
  $("placeChoice").onchange=()=>inspectFeature($("placeChoice").value,true);
  showHistory();
}

function initStatements() {
  const {records, preview} = data.statements;
  const panel = $("statementPanel"), selector = $("statementNames"), list = $("statementList");
  const search = $("statementId");
  function drawStatements() {
    list.replaceChildren();
    const id = search.value.trim();
    const keys = id ? [id] : preview;
    for (const key of keys) {
      const record = Object.hasOwn(records, key) ? records[key] : null;
      if (!record) {
        list.textContent = "No event or claim has that ID.";
        return;
      }
      const paragraph = document.createElement("p"), source = document.createElement("small");
      source.textContent = record.id + " [" + record.type_id + "]" +
        (record.basis?.length ? " (basis " + record.basis.join(", ") + ")" : "");
      paragraph.append(statementText(record, selector.value), document.createElement("br"), source);
      list.append(paragraph);
    }
  }
  if (!Object.keys(records).length) return;
  selector.addEventListener("change", drawStatements);
  search.addEventListener("input", drawStatements);
  drawStatements();
  panel.hidden = false;
  if (location.hash === "#statements") $("statements").open = true;
}
