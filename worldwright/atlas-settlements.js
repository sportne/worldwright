const historyData = data.history;
const segments = historyData.segments ?? [];
const stages = historyData.stages ?? [];
const hasInfrastructure = Array.isArray(historyData.segments);
const goodsLabels = {crop:"grain", graze:"livestock products", fish:"fish"};
const roleColors = {farming:"#bc6619", herding:"#74448c", fishing:"#106f91", mining:"#454252"};
const travelStyles = {
  trail: {label:"Trail", color:"#8a4b70", width:1.2},
  road: {label:"Road", color:"#802d25", width:2.7},
  crossing: {label:"River crossing", color:"#834d12", width:1.8, dash:"2 1.4"},
  boat: {label:"Boat passage", color:"#204d78", width:2, dash:"4 2"},
};
const cargoName = good => goodsLabels[good] ?? good;
const siteKey = site => "s"+site.id;
const routeKey = route => "r"+(route.id ?? route.a+"-"+route.b);
const depositKey = dep => "d"+dep.cell+"-"+dep.mineral;
const phaseNumber = () => Number($("phase").value);
const phaseLabel = n => historyData.phases.find(p=>p.id===n).name;
const capitalize = text => text[0].toUpperCase()+text.slice(1);
const siteSize = site => site.history?.find(entry=>entry.phase===phaseNumber());
const siteName = site => capitalize(siteSize(site)?.stage ?? "village")+" "+site.id;
const placeLabel = hasInfrastructure ? "Settlement" : "Village";
const countLabel = (count, word) => count+" "+word+(count===1?"":"s");

function svgMark(parent,tag,attrs) {
  const el=document.createElementNS(svg.namespaceURI,tag);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  parent.append(el);
  return el;
}

function siteRoles(site) {
  return site.founding_roles.concat(historyData.events
    .filter(e=>e.site===site.id && e.phase<=phaseNumber()).map(e=>e.role));
}

function siteInfo(site) {
  const info=[siteName(site)+" · "+siteRoles(site).join(", "),
    "Founded during "+phaseLabel(site.phase)+"."];
  const food=site.founding_roles.filter(role=>role!=="mining");
  if(food.length)info.push("Nearby resources support "+food.join(" and ")+".");
  if(site.mineral)info.push("Works a local "+site.mineral+" deposit. "+placeLabel+" "+site.partner+" supplies "+cargoName(site.provisions)+" in exchange.");
  for(const e of historyData.events.filter(e=>e.site===site.id && e.phase<=phaseNumber())){
    if(e.role==="market"){
      const [supplier,incoming,buyer,outgoing]=e.reason[0];
      info.push("Market since "+phaseLabel(e.phase)+". Imports "+cargoName(incoming)+" from "+placeLabel.toLowerCase()+" "+supplier+" and supplies "+cargoName(outgoing)+" to "+placeLabel.toLowerCase()+" "+buyer+".");
    }else if(e.role==="wayside"){
      info.push("Founded as a stop on the existing route between "+placeLabel.toLowerCase()+"s "+e.routes[0].join(" and ")+".");
    }
  }
  const size=siteSize(site);
  if(size){
    const previous=site.history.find(entry=>entry.phase===size.phase-1);
    const change=previous ? size.households-previous.households : 0;
    const growth=previous ? " · "+(change>0?"+":"")+change+" since phase "+previous.phase : "";
    info.push("",countLabel(size.households,"household")+growth);
    info.push("Food capacity in household equivalents");
    info.push(size.local_food_households.toFixed(1)+" local · "+size.imported_food_households.toFixed(1)+" imported · "+size.exported_food_households.toFixed(1)+" exported");
    info.push(size.net_food_households.toFixed(1)+" after trade");
    if(size.trade_routes.length)info.push("Trade supports work for "+size.trade_households.toFixed(1)+" households along "+countLabel(size.trade_routes.length,"route")+".");
    info.push("Growth target "+size.target_households.toFixed(1)+" households · limited by "+size.limiting_factor);
  }
  return info.join("\n");
}

function corridorLengths(corridors) {
  const lengths={trail:0, road:0};
  for(const edge of corridors){
    const [a,b]=edge.cells.map(coords);
    const kind=edge.road_phase!==null && edge.road_phase<=phaseNumber()?"road":"trail";
    lengths[kind]+=Math.hypot(a[0]-b[0],a[1]-b[1]);
  }
  return lengths;
}

function routeInfo(route) {
  const mode=route.transfers.length?"Overland and by boat":"Overland";
  const info=[mode+" between "+placeLabel.toLowerCase()+"s "+route.a+" and "+route.b,
    "Opened during "+phaseLabel(route.phase)+" · "+route.cost.toFixed(1)+" travel units"];
  if(hasInfrastructure){
    const phase=phaseNumber();
    const corridors=segments.filter(edge=>edge.trail_phase<=phase && edge.journeys.includes(route.id));
    const lengths=corridorLengths(corridors);
    const cost=route.service_costs?.find(entry=>entry.phase===phase)?.cost;
    if(cost!==undefined && phase!==route.phase)info.push("This phase · "+cost.toFixed(1)+" travel units");
    const parts=[];
    if(lengths.road)parts.push(lengths.road.toFixed(1)+" km of road");
    if(lengths.trail)parts.push(lengths.trail.toFixed(1)+" km of trail");
    if(route.crossings.length)parts.push(countLabel(route.crossings.length,"river crossing"));
    if(route.transfers.length)parts.push("boat passage with "+countLabel(route.transfers.length,"landing"));
    if(parts.length)info.push(parts.join(" · "));
  }
  info.push("",...route.goods.map(g=>placeLabel+" "+g.from+" sends "+cargoName(g.good)+" to "+placeLabel.toLowerCase()+" "+g.to+"."));
  if(historyData.food_flows){
    const shipments=historyData.food_flows.find(entry=>entry.phase===phaseNumber())
      ?.shipments.filter(entry=>entry.route===route.id) ?? [];
    info.push("","Food delivered this phase");
    if(shipments.length){
      for(const entry of shipments)info.push(placeLabel+" "+entry.from+" → "+entry.to+" · "+cargoName(entry.good)+" for "+entry.food_households.toFixed(1)+" households");
    }else info.push("No food shipments.");
  }
  return info.join("\n");
}

function depositInfo(dep) {
  const active=historyData.phases.find(p=>p.id===phaseNumber()).minerals.includes(dep.mineral);
  const state=dep.opened_phase<=phaseNumber()?"Worked by "+placeLabel.toLowerCase()+" "+dep.site+".":
    active?"Valued in this phase. No working settlement here.":"Regional buyers have yet to seek this material.";
  return dep.mineral+" deposit · "+coords(dep.cell).join(", ")+" km\n"+state;
}

function showHouseholdHistory(site) {
  const rows=$("householdRows");
  rows.replaceChildren();
  const entries=site?.history?.filter(entry=>entry.phase<=phaseNumber()) ?? [];
  $("householdHistory").hidden=!entries.length;
  for(const entry of entries){
    const row=rows.insertRow();
    if(entry.phase===phaseNumber())row.setAttribute("aria-current","step");
    for(const value of [entry.phase,entry.households,capitalize(entry.stage)])row.insertCell().textContent=value;
  }
}

function inspectFeature(key, focus=false) {
  $("placeChoice").value=key;
  const site=historyData.sites.find(s=>siteKey(s)===key);
  const route=historyData.routes.find(r=>routeKey(r)===key);
  const deposit=historyData.deposits.find(d=>depositKey(d)===key);
  $("historyInfo").textContent=site?siteInfo(site):route?routeInfo(route):deposit?depositInfo(deposit):"";
  showHouseholdHistory(site);
  $("selectedJourney").replaceChildren();
  if(route && $("inhabited").checked){
    svgMark($("selectedJourney"),"path",{d:line({cells:route.path}),fill:"none",stroke:"#f7d85e","stroke-width":6,"stroke-linejoin":"round","stroke-linecap":"round","vector-effect":"non-scaling-stroke"});
  }
  for(const mark of $("map").querySelectorAll("[data-feature]")){
    if(mark.dataset.feature===key && !route)mark.setAttribute("filter","drop-shadow(0 0 2px #ffde75)");
    else mark.removeAttribute("filter");
  }
  if(!focus || !key)return;
  const cell=site?.cell ?? deposit?.cell ?? route?.path[Math.floor(route.path.length/2)];
  if(cell===undefined)return;
  const [cx,cy]=coords(cell);
  if(cx<x || cy<y || cx>x+span || cy>y+span){x=cx-span/2;y=cy-span/2;view();}
}

function stageRadius(index){
  return index<0?4:2.8+index*1.45;
}

function villageMarker(site){
  const roles=site.founding_roles;
  const [cx,cy]=coords(site.cell);
  const radius=stageRadius(stages.findIndex(stage=>stage.name===siteSize(site)?.stage));
  const group=svgMark($("villages"),"g",{
    "data-feature":siteKey(site),"data-position":cx+" "+cy,
    transform:`translate(${cx} ${cy}) scale(${span/width})`,cursor:"pointer",
  });
  if(siteRoles(site).length>roles.length || site.mineral){
    svgMark(group,"circle",{r:radius+2,fill:"#eab04e",stroke:"#4c341f","stroke-width":.8});
  }
  if(roles.length===1){
    svgMark(group,"circle",{r:radius,fill:roleColors[roles[0]]});
  }else{
    roles.forEach((role,i)=>{
      const a=2*Math.PI*i/roles.length-Math.PI/2,b=a+2*Math.PI/roles.length;
      const start=[radius*Math.cos(a),radius*Math.sin(a)],end=[radius*Math.cos(b),radius*Math.sin(b)];
      svgMark(group,"path",{d:`M0 0 L${start.join(" ")} A${radius} ${radius} 0 0 1 ${end.join(" ")} Z`,fill:roleColors[role]});
    });
  }
  svgMark(group,"circle",{r:radius,fill:"none",stroke:"white","stroke-width":.8});
  svgMark(group,"circle",{r:Math.max(6,radius),fill:"transparent"});
  svgMark(group,"text",{x:radius+1.5,y:-3,"font-size":7,"font-weight":"bold",stroke:"#faf8ef","stroke-width":1.5,"paint-order":"stroke",fill:"#253a34"}).textContent=site.id;
  const size=siteSize(site);
  const details=[siteName(site),...(size?[countLabel(size.households,"household")]:[]),siteRoles(site).join(", ")];
  svgMark(group,"title",{}).textContent=details.join(" · ");
}

function travelPath(parent,shape,style) {
  const {color,width,dash}=style;
  const attrs={d:shape,fill:"none","stroke-linecap":"round","stroke-linejoin":"round","vector-effect":"non-scaling-stroke"};
  svgMark(parent,"path",{...attrs,stroke:"#fff4dc","stroke-width":width+1.5});
  const stroke=svgMark(parent,"path",{...attrs,stroke:color,"stroke-width":width});
  if(dash)stroke.setAttribute("stroke-dasharray",dash);
}

function drawInfrastructure(corridors, phase) {
  const shapes={trail:[],road:[]};
  for(const edge of corridors){
    const kind=edge.road_phase!==null && edge.road_phase<=phase?"road":"trail";
    shapes[kind].push(line(edge));
  }
  for(const [kind,paths] of Object.entries(shapes)){
    if(!paths.length)continue;
    const group=svgMark($("infrastructure"),"g",{"data-kind":kind});
    travelPath(group,paths.join(""),travelStyles[kind]);
  }
}

function drawJourney(route) {
  const group=svgMark($("journeys"),"g",{"data-feature":routeKey(route),cursor:"pointer"});
  const shape=line({cells:route.path});
  if(hasInfrastructure){
    for(const crossing of route.crossings){
      const i=route.path.indexOf(crossing);
      travelPath(group,line({cells:route.path.slice(i-1,i+2)}),travelStyles.crossing);
    }
    if(route.transfers.length){
      const [boarding,landing]=route.transfers;
      const passage=[boarding[0],...route.boat,landing[1]];
      travelPath(group,line({cells:passage}),travelStyles.boat);
    }
  }else{
    travelPath(group,shape,travelStyles.trail);
    if(route.boat.length>1)travelPath(group,line({cells:route.boat}),{...travelStyles.boat,dash:null});
  }
  svgMark(group,"path",{d:shape,fill:"none",stroke:"transparent","stroke-width":6,"pointer-events":"stroke","vector-effect":"non-scaling-stroke"});
  svgMark(group,"title",{}).textContent=placeLabel+"s "+route.a+" ↔ "+route.b;
}

function optionGroup(label) {
  const group=document.createElement("optgroup");
  group.label=label;
  $("placeChoice").append(group);
  return group;
}

function showHistory(){
  const phase=phaseNumber();
  const visibleSites=historyData.sites.filter(s=>s.phase<=phase);
  const visibleRoutes=historyData.routes.filter(r=>r.phase<=phase);
  const visibleSegments=segments.filter(edge=>edge.trail_phase<=phase);
  const active=historyData.phases.find(p=>p.id===phase).minerals;
  const place=placeLabel.toLowerCase();
  const summary=[countLabel(visibleSites.length,place)+" · "+countLabel(visibleRoutes.length,"route")];
  if(hasInfrastructure){
    const lengths=corridorLengths(visibleSegments);
    summary.push(Math.round(lengths.trail)+" km of trail · "+Math.round(lengths.road)+" km of road");
  }
  if(active.length)summary.push("Buyers seek "+active.join(" and "));
  $("historySummary").textContent=summary.join("\n");
  const choice=$("placeChoice"), prior=choice.value;
  choice.replaceChildren(new Option("Choose a place or route",""));
  for(const id of ["villages","infrastructure","journeys","occurrences"])$(id).replaceChildren();
  const visible=$("inhabited").checked;
  if(visible)drawInfrastructure(visibleSegments,phase);
  const villages=optionGroup(placeLabel+"s");
  const routes=optionGroup("Trade routes");
  for(const s of visibleSites){
    const size=siteSize(s);
    villages.append(new Option(siteName(s)+" · "+(size?countLabel(size.households,"household"):siteRoles(s).join(", ")),siteKey(s)));
    if(visible)villageMarker(s);
  }
  for(const r of visibleRoutes){
    routes.append(new Option(placeLabel+"s "+r.a+" ↔ "+r.b,routeKey(r)));
    if(visible)drawJourney(r);
  }
  if($("minerals").checked){
    const group=optionGroup("Mineral occurrences");
    for(const dep of historyData.deposits){
      const [cx,cy]=coords(dep.cell);
      const mark=svgMark($("occurrences"),"rect",{"data-feature":depositKey(dep),x:cx-1.8,y:cy-1.8,width:3.6,height:3.6,fill:active.includes(dep.mineral)?(dep.mineral==="copper"?"#bc6035":"#4d5261"):"#d6d4c6",stroke:"#444b44","stroke-width":.55,cursor:"pointer"});
      svgMark(mark,"title",{}).textContent=dep.mineral+" deposit";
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

function initHistory(){
  $("historyPanel").hidden=false;
  $("inhabitedLabel").textContent=placeLabel+"s and trade routes";
  for(const key of hasInfrastructure?["trail","road","crossing","boat"]:["trail","boat"]){
    const {label,color,width,dash}=travelStyles[key];
    legendEntry("travelLegend",label,{"--mark-color":color,"--mark-width":width+"px","--mark-style":dash&&hasInfrastructure?"dashed":"solid"});
  }
  for(const [role,color] of Object.entries(roleColors)){
    legendEntry("roleLegend",role,{"background-color":color});
  }
  for(const [index,stage] of stages.entries()){
    const max=stages[index+1]?.min_households;
    const range=max===undefined?stage.min_households+"+":stage.min_households+"–"+(max-1);
    legendEntry("sizeLegend",capitalize(stage.name)+" · "+range+" households",{"--mark-size":stageRadius(index)*2+"px"});
  }
  for(const p of historyData.phases)$("phase").add(new Option(p.id+" · "+p.name,p.id));
  $("phase").value=historyData.phases.at(-1).id;
  for(const id of ["phase","minerals","inhabited"])$(id).onchange=showHistory;
  $("placeChoice").onchange=()=>inspectFeature($("placeChoice").value,true);
  showHistory();
}
