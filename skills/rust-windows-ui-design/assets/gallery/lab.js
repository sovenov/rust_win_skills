"use strict";
const {profiles,components,pairs}=DESIGN;
let profile, mode="light", native=false, narrow=false, changed=false, group="Все";
let comparing=false, high=false;
const roles={paper:"Фон",surface:"Поверхность",ink:"Текст",muted:"Подпись",accent:"Акцент",on_accent:"На акценте",pressed:"Нажатие",tint:"Выделение",line:"Разделитель",success:"Успех",track:"Дорожка",outline:"Контур",danger:"Ошибка"};
function luminance(hex){
  const v=hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
  return v[0]*.2126+v[1]*.7152+v[2]*.0722;
}
function audit(){
  const errors=[];
  for (const theme of ["light","dark"]) {
    const colors=profile[theme];
    for(const [a,b,min] of pairs){
      const x=luminance(colors[a]),y=luminance(colors[b]);
      const ratio=(Math.max(x,y)+.05)/(Math.min(x,y)+.05);
      if(ratio<min)errors.push(`${theme==="light"?"Светлая":"Тёмная"} · ${roles[a]} / ${roles[b]} — ${ratio.toFixed(2)} из ${min}`);
    }
  }
  el("contrast").textContent=errors.length?errors.join("  ·  "):"Контраст проверен для обеих тем. Все "+pairs.length*2+" пары в пределах заданных порогов.";
  el("contrast").classList.toggle("bad",!!errors.length);
  el("export").disabled=!!errors.length;
  return !errors.length;
}
function paint(){
  const colors=profile[mode], metrics=profile.metrics, app=el("app");
  app.dataset.profile=profile.id;
  app.dataset.theme=mode;
  for (const [key,value] of Object.entries(colors))app.style.setProperty("--"+key,value);
  for (const [key,value] of Object.entries(metrics))app.style.setProperty("--"+key,value+"px");
  el("heading").textContent=profile.name+(changed?" · свой вариант":"");
  el("description").textContent=native?
    "Снимок клиентской области style-lab.exe. В приложении профиль выбирается через меню «Оформление».":profile.description;
  el("guidance").textContent=native?
    "Исходные параметры профиля · состояние «Пауза». Окно и меню рисует Windows. Изменения в редакторе относятся только к макету.":
    layouts[el("layout").value][1];
  el("high").hidden=native;
  el("dark").disabled=high&&!native;
  app.classList.toggle("high",high&&!native);
  if(high&&!native){
    el("guidance").textContent="Учебная контрастная палитра. В Windows используйте системные цвета. Исходная тема и ваши настройки сохранены.";
  }
  el("layout-label").hidden=native;
  el("narrow").hidden=native;
  el("tokens").hidden=native||high;
  el("sizing").hidden=native;
  el("sizing").classList.toggle("narrow",narrow);
  el("actual").hidden=!native||comparing;
  el("pair").hidden=!comparing;
  el("second-label").hidden=!comparing;
  el("native-info").hidden=!native||comparing;
  if(comparing){
    el("heading").textContent="Сравнение стилей";
    el("description").textContent="Два снимка одного окна Rust при 96 DPI. Выберите первый стиль в списке оформления.";
    el("guidance").textContent="Тема меняется для обоих окон. Нажмите на снимок, чтобы открыть его в исходном размере.";
    if(el("second").value===profile.id)el("second").value=profile.id==="classic"?"win11":"classic";
    for(const option of el("second").options)option.disabled=option.value===profile.id;
    const other=profiles.find(p=>p.id===el("second").value);
    for(const [prefix,p] of [["first",profile],["second",other]]){
      const shot=el(prefix+"-shot");
      shot.src="../previews/lab-"+p.id+"-"+mode+".png";
      shot.alt=p.name+" · "+(mode==="light"?"светлая тема":"тёмная тема")+" · открыть оригинал";
      el(prefix+"-link").href=shot.src;
      el(prefix+"-name").textContent=p.name;
    }
  }else if(native){
    el("actual").src="../previews/lab-"+profile.id+"-"+mode+".png";
    el("actual").alt=profile.name+" · "+(mode==="light"?"светлая тема":"тёмная тема");
    el("heading").textContent=profile.name;
  }
  for(const [name,active] of Object.entries({dark:mode==="dark",narrow,rust:native&&!comparing,mock:!native,compare:comparing,high})){
    el(name).setAttribute("aria-pressed",String(active));
  }
  for(const b of el("profiles").children){
    b.setAttribute("aria-pressed",String(b.dataset.id===profile.id));
    const p=profiles.find(item=>item.id===b.dataset.id);
    b.style.setProperty("--dot",p[mode].accent);
    b.style.setProperty("--base",p[mode].surface);
    b.style.setProperty("--shape",Math.min(p.metrics.radius,6)+"px");
  }
  const role=el("role").value;
  el("color").value=colors[role];
  el("hex").value=colors[role];
  el("radius").value=metrics.radius;
  el("values").innerHTML=`<span class="swatches">${["paper","tint","accent","ink"].map(k=>`<i title="${roles[k]} ${colors[k]}"></i>`).join("")}</span>
    <span>Шрифт <b>${metrics.font}</b></span><span>Радиус <b>${metrics.radius}</b></span><span>Высота <b>${metrics.control}</b></span><span>Шаг <b>${metrics.gap}</b></span>`;
  el("values").querySelectorAll("i").forEach((swatch,i)=>swatch.style.background=colors[["paper","tint","accent","ink"][i]]);
  audit();
}
const custom = new Map();
function selectProfile(id){
  const source=profiles.find(p=>p.id===id);
  profile=custom.get(id)||JSON.parse(JSON.stringify(source));
  changed=custom.has(id);
  paint();
}
function edit(){
  profile[mode][el("role").value]=el("color").value.toUpperCase();
  profile.metrics.radius=Number(el("radius").value);
  changed=true;
  custom.set(profile.id,profile);
  paint();
}
function refreshCards(){
  const q=el("lookup").value.trim().toLowerCase();
  const rows=components.filter(c=>(group==="Все"||c.group===group)&&
    [c.name,c.label,c.native,c.behavior,c.test].join(" ").toLowerCase().includes(q));
  for(const b of el("groups").children)b.setAttribute("aria-pressed",String(b.textContent===group));
  el("count").textContent=rows.length?"Найдено "+rows.length+" из "+components.length+" · развёрните карточку для проверки":"Совпадений нет. Смените категорию или очистите строку поиска.";
  el("cards").replaceChildren();
  for(const row of rows){
    const card=document.createElement("details");
    card.innerHTML="<summary><b></b><span></span></summary><code></code><p></p><h2>Как проверить</h2><p></p>";
    [row.label,row.name,row.native,row.behavior,row.test].forEach((s,i)=>card.querySelectorAll("b,span,code,p")[i].textContent=s);
    el("cards").append(card);
  }
}
function route(){
  const hash=location.hash.slice(1);
  if(["classic","fluent","minimal","professional","studio","compact","dashboard"].includes(hash)){
    location.replace("examples.html#"+hash);
    return;
  }
  for (const id of ["styles","components"]){
    const active=id===(hash==="components"?"components":"styles");
    el(id).hidden=!active;
    if(active)el(id+"-link").setAttribute("aria-current","page");
    else el(id+"-link").removeAttribute("aria-current");
  }
  window.scrollTo(0,0);
}
el("component-count").textContent=components.length;
for(const p of profiles){
  el("second").add(new Option(p.name,p.id));
  const b=document.createElement("button");
  b.dataset.id=p.id;
  const text=document.createElement("span");
  text.textContent=p.name;
  b.append(document.createElement("i"),text);
  b.onclick=()=>selectProfile(p.id);
  el("profiles").append(b);
}
for(const [id,[name]] of Object.entries(layouts))el("layout").add(new Option(name,id));
for(const [id,name] of Object.entries(roles))el("role").add(new Option(name,id));
for(const key of ["Все",...new Set(components.map(c=>c.group))]){
  const b=document.createElement("button");
  b.textContent=key;
  b.onclick=()=>{group=key;refreshCards();};
  el("groups").append(b);
}
el("layout").onchange=()=>{
  state.closed=false;state.minimized=false;state.step=0;state.help=false;
  renderApp();paint();
};
el("mock").onclick=()=>{native=false;comparing=false;paint();};
el("rust").onclick=()=>{native=true;comparing=false;paint();};
el("compare").onclick=()=>{native=true;comparing=true;paint();};
el("second").onchange=paint;
el("high").onclick=()=>{high=!high;paint();};
el("dark").onclick=()=>{mode=mode==="dark"?"light":"dark";paint();};
el("narrow").onclick=()=>{narrow=!narrow;state.zoom=false;el("sizing").classList.remove("zoom");paint();};
el("tune").onclick=()=>{
  el("editor").hidden=!el("editor").hidden;
  el("tune").setAttribute("aria-expanded",String(!el("editor").hidden));
};
el("role").onchange=paint;
el("color").oninput=edit;
el("radius").oninput=edit;
el("reset").onclick=()=>{custom.delete(profile.id);selectProfile(profile.id);};
el("export").onclick=()=>{
  if(!audit())return;
  const out={...profile};
  // Keep the preset ID so native details such as the XP header survive export.
  if(changed)out.name+=" · Custom";
  const json=JSON.stringify({pairs,profiles:[out]},null,2);
  download(new Blob([json],{type:"application/json"}),(changed?"custom-":"")+out.id+".json");
};
el("lookup").oninput=refreshCards;
window.addEventListener("hashchange",route);
bindApp();
selectProfile("win11");
renderApp();
refreshCards();
route();
