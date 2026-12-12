"use strict";
// Every layout uses the same small, fictional set of illustrations. No external files.
const scenes = [
  ["Перевал", "Горы", 8, ["#f8c290","#fc8466","#af6576","#523d62","#352c4b"]],
  ["Северный берег", "Море", 12, ["#fcdfbc","#77bccc","#44899f","#245f78","#17394e"]],
  ["Сосны в тумане", "Лес", 6, ["#e8ebbe","#a0c7b7","#579385","#266963","#153f42"]],
  ["Тихая бухта", "Море", 9, ["#fff1d0","#cbabdf","#997ab5","#645688","#3d3968"]],
  ["Ледник", "Горы", 15, ["#e7f5ff","#9fc6e6","#5a92bc","#3c6a98","#233c6a"]],
  ["Золотой склон", "Лес", 4, ["#fff4d1","#fbb85a","#dc7134","#984424","#472a32"]]
];
const layouts = {
  detail:["Список и детали","Выберите другой снимок. В узком окне список переходит над иллюстрацией."],
  classic:["Классическое меню","Откройте «Поиск» или нажмите Ctrl+F в макете. Настоящие меню Win32 и F10 доступны в примере catalog."],
  sidebar:["Боковая панель","Выберите альбом. В компактном виде разделы остаются доступны сверху."],
  dashboard:["Обзор данных","Переключайте единицы. Проверьте значения каждого столбца и сумму."],
  grid:["Таблица","Отсортируйте по размеру. Текущий снимок сохраняет выделение."],
  editor:["Редактор","Измените описание и сохраните его в памяти страницы. Черновик переживает смену оформления."],
  workspace:["Рабочая область","Поменяйте ориентацию или включите чёрно-белый режим. Сброс вернёт исходный вид."],
  single:["Одна операция","Выберите формат и создайте реальный векторный рисунок или растровый PNG в браузере."],
  wizard:["Мастер","Пройдите выбор и проверку параметров. Можно вернуться назад без потери выбора."],
  tray:["Приложение в трее","Откройте панель из условного трея и приостановите синхронизацию. Данные никуда не передаются."]
};
const state={
  scene:0, album:"Все", measure:"МБ", reverse:false, search:"",
  notes:scenes.map(s=>"Серия «"+s[1]+"». "+s[0]+" в мягком вечернем свете."),
  drafts:{}, angle:0, mono:false, format:"SVG", step:0, tray:true, paused:false,
  closed:false, minimized:false, zoom:false, status:true, help:false
};
function art(i, id) {
  const [name,kind,,c]=scenes[i], sea=kind==="Море", forest=kind==="Лес";
  const sun=sea?106:302-i*22;
  const trees = (x,y,h,count) => Array.from({length:count},(_,k)=>{
    const height=h*(0.48+0.5*Math.abs(Math.sin(7*k+x)));
    return `<path d="M${x+14*k} ${y}l10 -${height} 10 ${height}Z"/>`;
  }).join("");
  return `<svg role="img" aria-label="${name}" viewBox="0 0 420 260" xmlns="http://www.w3.org/2000/svg">
    <defs><linearGradient id="${id}" x1="0" y1="1" x2="0" y2="0"><stop stop-color="${c[0]}"/><stop offset="1" stop-color="${c[1]}"/></linearGradient></defs>
    <rect width="420" height="260" fill="url(#${id})"/><circle cx="${sun}" cy="77" r="39" fill="#fff3c7"/>
    <path d="M0 127 82 78 127 114 184 59 269 131 356 93 420 121V260H0Z" fill="${c[2]}"/>
    <path d="M151 91 184 59 217 87 196 77 202 90 182 76 173 88 171 80Z" fill="#fff" opacity=".69"/>
    <path d="M0 97 54 134 96 108 163 165 232 127 267 139 383 70 420 83V260H0Z" fill="${c[3]}"/>
    ${sea?`<path d="M0 152H420V260H0Z" fill="${c[1]}"/><path fill="none" stroke="#fff4d5" stroke-width="3" d="M74 162h59m-35 9h61m-82 9h52m-95 13h89"/><path fill="${c[3]}" d="M420 105 281 173 420 186Z"/>`:""}
    <g fill="${c[4]}"><path d="M0 155 52 170 131 213 215 238 266 210 341 195 420 145V260H0Z"/>
    ${trees(0,207,forest?124:63,8)}${trees(321,210,forest?108:56,8)}</g>
    <path d="M59 51q6 -2 11 4 4 -8 12 -8m4 -12q5 0 8 4 3 -6 10 -6" fill="none" stroke="${c[4]}" stroke-width="2.2"/>
  </svg>`;
}
function el(id) { return document.getElementById(id); }
function button(action, label, primary=false){
  return `<button type="button" data-act="${action}" class="${primary?"main-btn":""}">${label}</button>`;
}
function switchScene(index){state.scene=index;state.angle=0;state.mono=false;}
function filmstrip(){
  return `<div class="film">${scenes.map(([name,type],i)=>`<button data-scene="${i}" aria-label="${name} · ${type}" aria-pressed="${i===state.scene}">${art(i,"s"+i)}<span>${name}<small>${type}</small></span></button>`).join("")}</div>`;
}
function formatControl(){
  return `<label>Формат <select id="format">${["SVG","PNG"].map(f=>`<option ${f===state.format?"selected":""}>${f}</option>`).join("")}</select></label>`;
}
function sceneControl(){
  return `<label>Иллюстрация <select id="scene">${scenes.map(([name],i)=>`<option value="${i}" ${i===state.scene?"selected":""}>${name}</option>`).join("")}</select></label>`;
}
function grid(){
  const rows=scenes.map(([name,kind,size],i)=>({i,name,kind,size})).filter(s=>
     (s.name+" "+s.kind).toLowerCase().includes(state.search.toLowerCase().trim()));
  rows.sort((a,b)=>(a.size-b.size)*(state.reverse?-1:1));
  return `<div class="scroll"><table><thead><tr><th>Название</th><th>Альбом</th>
  <th aria-sort="${state.reverse?"descending":"ascending"}">${button("sort","Размер "+(state.reverse?"↓":"↑"))}</th></tr></thead>
  <tbody>${rows.map(({name,kind,size,i})=>`<tr class="${i===state.scene?"selected":""}"><td><button data-scene="${i}" aria-pressed="${i===state.scene}">${name}</button></td><td>${kind}</td><td>${size} МБ</td></tr>`).join("")}</tbody></table></div>
  ${rows.length?"":`<p>Ничего не найдено. ${button("clear","Сбросить поиск")}</p>`}
  ${state.status?`<small>Найдено ${rows.length} из 6 · ${rows.some(r=>r.i===state.scene)?scenes[state.scene][0]:"Нет выделения"}</small>`:""}`;
}
function menu(){
  const items=[["Файл","save","Скачать SVG"],["Правка","clear","Очистить запрос"],["Вид","status",(state.status?"✓ ":"")+"Строка состояния"],["Поиск","find","Найти…  Ctrl+F"],["Сервис","sort","Изменить порядок"],["Справка","help","О примере"]];
  return `<div class="menus">${items.map(([title,act,text])=>`<details name="commands"><summary>${title}</summary>${button(act,text)}</details>`).join("")}</div>`;
}
function pane(kind) {
  const i=state.scene,[name,type,size]=scenes[i];
  if (kind==="detail") return `<div class="split">${filmstrip()}<section class="detail"><div class="row"><h3>${name}</h3>${button("save","Скачать SVG",true)}</div>
      <div class="canvas">${art(i,"photo")}</div><div class="row"><small>Альбом «${type}»</small><small>0${i+1} / 06</small></div></section></div>`;
  if (kind==="classic"||kind==="grid") return (kind==="classic"?menu():"")+`<section class="body">
    ${state.help?`<div class="row">Шесть авторских иллюстраций. Размеры условные. ${button("help","Понятно")}</div>`:""}
    <label class="query">Поиск <input id="query" type="search" placeholder="Название или альбом"></label>
    <div id="rows">${grid()}</div></section>`;
  if (kind==="sidebar") return `<div class="split"><div class="film albums">${["Все","Горы","Море","Лес"].map(a=>`<button data-album="${a}" aria-pressed="${state.album===a}">${a}</button>`).join("")}</div>
    <section class="body"><h3>${state.album==="Все"?"Все снимки":state.album}</h3><div class="tiles">${scenes.map(([nm,category],k)=>state.album==="Все"||category===state.album?`<button data-scene="${k}" aria-label="${nm}" aria-pressed="${k===i}">${art(k,"a"+k)}${nm}</button>`:"").join("")}</div></section></div>`;
  if(kind==="dashboard"){
    const stats=["Горы","Море","Лес"].map(album=>[album,scenes.filter(s=>s[1]===album).reduce((sum,s)=>sum+(state.measure==="МБ"?s[2]:1),0)]);
    const total=stats.reduce((sum,s)=>sum+s[1],0);
    return `<section class="body"><div class="row"><h3>Альбомы</h3>${button("measure",state.measure==="МБ"?"По количеству":"По объёму")}</div>
      <p class="stat">${total} ${state.measure}</p>${stats.map(([key,n])=>`<div class="row meter"><span>${key}</span><progress value="${n}" max="${total}" aria-label="${key}"></progress><strong>${n} ${state.measure}</strong></div>`).join("")}
      <small>Условные данные · доля от общей коллекции</small></section>`;
  }
  if(kind==="editor")return `<section class="body editor-pane">${sceneControl()}<label>Описание<textarea id="note" rows="5"></textarea></label>
     <div class="row"><small id="saved" role="status">${state.drafts[i]===undefined?"Сохранено в памяти страницы":"Есть изменения"}</small>${button("commit","Сохранить",true)}</div></section>`;
  if(kind==="workspace")return `<section class="body"><div class="row">${button("rotate","Повернуть на 180°")}${button("gray",state.mono?"В цвете":"Чёрно-белый")}${button("restore","Сбросить")}</div>
    <div class="canvas ${state.mono?"gray":""} ${state.angle?"rotate":""}">${art(i,"work")}</div><small>${name} · ${state.angle?180:0}°</small></section>`;
  if(kind==="tray")return `<section class="notification"><div class="flyout" ${state.tray?"":"hidden"}><h3>Синхронизация</h3>
    <p>${state.paused?"Приостановлено":"Демонстрация · 4 из 6"}</p><progress max="6" value="4" aria-label="Обработано"></progress>
    ${button("pause",state.paused?"Продолжить":"Приостановить",true)}</div>
    <div class="row">${button("tray",state.tray?"Скрыть панель":"Показать панель")}<small>${state.paused?"Пауза":"Синхронизация"}</small></div></section>`;
  const wizard=kind==="wizard", confirm=wizard&&state.step;
  return `<section class="body single"><h3>${wizard?(confirm?"2. Проверка":"1. Параметры"):"Экспорт иллюстрации"}</h3>
    ${confirm?`<div class="canvas">${art(i,"wizard")}</div><p>${name} · ${state.format} · 420 × 260</p>`:sceneControl()+formatControl()}
    <div class="row">${confirm?button("prev","Назад"):"<small>420 × 260 px</small>"}${wizard&&!confirm?button("next","Далее",true):button("download","Скачать "+state.format,true)}</div></section>`;
}
function download(blob,filename){
  const link=document.createElement("a");
  link.href=URL.createObjectURL(blob);
  link.download=filename;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),10000);
}
async function exportScene(format){
  const i=state.scene;
  const src=art(i,"sky").replace("<svg ",'<svg width="420" height="260" ');
  const svg=new Blob([src],{type:"image/svg+xml;charset=utf-8"});
  if(format==="SVG"){download(svg,"landscape-"+(i+1)+".svg");return;}
  const img=new Image();
  img.src=URL.createObjectURL(svg);
  try{
    await img.decode();
    const canvas=document.createElement("canvas");
    canvas.width=420;
    canvas.height=260;
    canvas.getContext("2d").drawImage(img,0,0);
    const png=await new Promise(resolve=>canvas.toBlob(resolve,"image/png"));
    if (!png) throw Error("PNG unavailable");
    download(png,"landscape-"+(i+1)+".png");
  } finally {URL.revokeObjectURL(img.src);}
}
function renderApp(){
  const app=el("app"), kind=el("layout").value;
  app.classList.toggle("closed",state.closed);
  el("sizing").classList.toggle("zoom",state.zoom);
  if(state.closed){
    app.innerHTML=button("open","Открыть окно",true);
    return;
  }
  const winButton=(act,label,sym)=>`<button type="button" data-act="${act}" title="${label}" aria-label="${label}">${sym}</button>`;
  app.innerHTML=`<div class="cap"><span>Фототека</span><div>${winButton("min",state.minimized?"Восстановить":"Свернуть",state.minimized?"+":"−")}${winButton("zoom",state.zoom?"Обычный размер":"Развернуть",state.zoom?"⧉":"□")}${winButton("close","Закрыть","×")}</div></div>
    ${state.minimized?"":pane(kind)}`;
  if(el("query"))el("query").value=state.search;
  if(el("note"))el("note").value=state.drafts[state.scene]??state.notes[state.scene];
}
function bindApp(){
  const app=el("app");
  app.oninput=e=>{
    if(e.target.id==="query"){ state.search=e.target.value;el("rows").innerHTML=grid(); }
    if(e.target.id==="note"){state.drafts[state.scene]=e.target.value;el("saved").textContent="Есть изменения";}
  };
  app.onchange=e=>{
    if(e.target.id==="format")state.format=e.target.value;
    if(e.target.id==="scene"){switchScene(+e.target.value);renderApp();el("scene").focus();}
  };
  app.onkeydown=e=>{
    if(e.key==="Escape"){
      const open=app.querySelector("details[open]");
      if(open){open.open=false;open.querySelector("summary").focus();e.preventDefault();}
    }
    if(e.ctrlKey&&e.code==="KeyF"&&el("query")){
      e.preventDefault();el("query").focus();el("query").select();
    }
  };
  app.onclick=e=>{
    const b=e.target.closest("button");
    if(!b)return;
    const d=b.dataset;
    const fromMenu=b.closest("details");
    const index=fromMenu?[...app.querySelectorAll("details")].indexOf(fromMenu):-1;
    const act=d.act;
    if(d.scene!==undefined)switchScene(+d.scene);
    if(d.album)state.album=d.album;
    switch(act){
      case "open":state.closed=false;break;
      case "close":state.closed=true;break;
      case "min":state.minimized=!state.minimized;break;
      case "zoom":state.minimized=false;state.zoom=!state.zoom;break;
      case "sort":state.reverse=!state.reverse;break;
      case "clear":state.search="";break;
      case "status":state.status=!state.status;break;
      case "help":state.help=!state.help;break;
      case "measure":state.measure=state.measure==="МБ"?"шт.":"МБ";break;
      case "commit":state.notes[state.scene]=el("note").value;delete state.drafts[state.scene];break;
      case "gray":state.mono=!state.mono;break;
      case "rotate":state.angle=!state.angle;break;
      case "restore":state.angle=0;state.mono=false;break;
      case "pause":state.paused=!state.paused;break;
      case "tray":state.tray=!state.tray;break;
      case "next":state.step=1;break;
      case "prev":state.step=0;break;
      case "save":case "download":
        exportScene(act==="save"?"SVG":state.format).catch(()=>{el("guidance").textContent="Ошибка экспорта. Попробуйте сохранить SVG.";});
        break;
    }
    renderApp();
    const follow={open:"min",close:"open",next:"prev",prev:"next"};
    const focus=act==="find"||act==="clear"?el("query"):index>=0?app.querySelectorAll("summary")[index]:
       d.scene!==undefined?app.querySelector(`[data-scene="${d.scene}"]`):d.album?app.querySelector(`[data-album="${d.album}"]`):
       app.querySelector(`[data-act="${follow[act]||act}"]`);
    focus?.focus({preventScroll:true});
    if(act==="find")focus?.select();
  };
}
