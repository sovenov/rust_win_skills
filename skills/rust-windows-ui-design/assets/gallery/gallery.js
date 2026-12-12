"use strict";
// All data are synthetic. Links select views and work with Back and Forward.
const $ = id => document.getElementById(id);
const studies = [
  ["classic","Classic Windows","M2 4h20v16H2zM2 9h20M6 13h6M6 16h10",
   "Поиск по каталогу с системной рамкой, строкой меню и таблицей результатов.",
   "Рамку и кнопки окна рисует Windows. Меню и клавиши запускают одни и те же команды.",
   "В программе нажмите Ctrl+F, введите .pdf и нажмите F3. Откройте «Поиск» через F10 и стрелки.",catalog],
  ["fluent","Fluent","M3 7h6m4 0h8M3 17h12m4 0h2M9 4h4v6H9zM15 14h4v6h-4z",
   "Настройки с понятной зависимостью между параметрами и немедленным применением.",
   "Ставьте подпись перед переключателем. Зависимая настройка остаётся на месте и объясняет ограничение.",
   "Отключите сохранение копий и пройдите по форме с Tab. Затем верните переключатель в исходное положение.",settings],
  ["minimal","Minimal","M4 6h16M4 12h10M4 18h6",
   "Одна задача, три файла и заметное действие на постоянном месте.",
   "Назначение, прогресс и состояние каждого файла. В узком окне размеры можно скрыть первыми.",
   "Сравните ширину, тему и паузу. Имя, состояние и основная кнопка должны оставаться читаемыми во всех восьми вариантах.",queue],
  ["professional","Professional","M2 4h20v16H2zM9 4v16M13 9h5m-5 4h4",
   "Блокнот с постоянным списком документов и спокойной областью чтения.",
   "Выделение записи и заголовок связаны. В узком окне навигация перемещается выше документа.",
   "Выберите другую запись и уменьшите ширину. Активный документ и его содержимое должны сохраниться.",editor],
  ["studio","Dark Studio","M3 10v4m4-8v12m5-15v18m5-14v10m4-7v4",
   "Просмотр сигнала с точным положением курсора на временной шкале.",
   "Контрастный курсор, числовое время и диапазон. Сетка уходит на второй план.",
   "Переместите курсор стрелками, Home и End. Время должно совпадать с положением на графике.",studio],
  ["compact","Compact","M3 5h18v14H3zM3 10h18M3 14h18M15 5v14",
   "Очередь заданий для быстрого сравнения статусов, номеров и длительности.",
   "Числа выровнены по правому краю. Заголовок показывает сортировку. Ошибка обозначена текстом.",
   "Измените порядок по времени и оставьте только ошибки. Проверьте доступность правого столбца в узком окне.",compact],
  ["dashboard","Dashboard","M3 4v16h18M6 15l5-6 4 3 6-7",
   "Динамика обработанных документов с выбором периода и доступом к точным значениям.",
   "Единицы измерения, период и итог остаются рядом. Таблица дублирует все точки графика.",
   "Переключите период. Сверьте даты, точки графика и сумму с таблицей.",dashboard]
];
const list = $("list"), tools = $("tools"), box = $("preview");
for (const [id,label,path] of studies) {
  const a = document.createElement("a");
  a.href = "#" + id;
  a.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"><path d="${path}"/></svg>${label}`;
  list.append(a);
}
function toggle(label,change) {
  const button=document.createElement("button");
  button.textContent=label;
  button.setAttribute("aria-pressed","false");
  button.onclick=()=>{
    const active=button.getAttribute("aria-pressed")!=="true";
    button.setAttribute("aria-pressed",String(active));
    change(active);
  };
  tools.append(button);
}
function screenshot(file,description) {
  const url = "../previews/"+file+".png";
  box.innerHTML=`<img class="shot" src="${url}" alt="${description}">`;
  let link=tools.querySelector("a");
  if (!link) {
    link=document.createElement("a");
    link.textContent="Оригинал PNG ↗";
    link.target="_blank";
    link.rel="noopener";
    tools.append(link);
  }
  link.href=url;
}
function catalog() {
  function draw(initial) {
    screenshot(initial?"catalog":"catalog-menu",initial?"Каталог из десяти документов":"Меню «Поиск», три PDF и выбранная строка");
  }
  toggle("Исходное окно",draw);
  draw(false);
}
function queue() {
  let compact=false,dark=false,paused=false;
  function draw(){
    const file=(compact?"compact":"wide")+(dark?"-dark":paused?"":"-light")+(paused?"-paused":"");
    screenshot(file,
      [compact?"Узкое окно":"Широкое окно",dark?"тёмная тема":"светлая тема",paused?"пауза":"отправка"].join(", "));
  }
  toggle("Узкое окно",value=>{compact=value;draw();});
  toggle("Тёмная тема",value=>{dark=value;draw();});
  toggle("Пауза",value=>{paused=value;draw();});
  draw();
}
function settings() {
  box.innerHTML=`<div class="study settings"><h3>Работа с файлами</h3>
  <label class="row"><span>Сохранять копии<small>При изменении документа</small></span><input type="checkbox" role="switch" id="copies" checked></label>
  <label class="row"><span>Срок хранения<small id="retention">Старые копии удаляются автоматически</small></span><select id="period"><option>7 дней</option><option selected>30 дней</option><option>90 дней</option></select></label>
  <label class="row"><span>Открывать последние файлы<small>При запуске редактора</small></span><input type="checkbox" role="switch"></label>
  <label class="row"><span>Показывать расширения<small>В списке документов</small></span><input type="checkbox" role="switch" checked></label></div>`;
  $("copies").onchange=()=>{
    $("period").disabled=!$("copies").checked;
    $("retention").textContent=$("copies").checked?"Старые копии удаляются автоматически":"Включите сохранение копий";
  };
}
function editor() {
  const notes=[
    ["Маршрут","12 июня","Прогулка вдоль реки","Выйти к набережной с первым трамваем. У старого причала тропа поворачивает на север, к соснам. Отсюда до маяка ещё четыре километра.","Метка 01 · Маяк"],
    ["Снаряжение","10 июня","Что взять с собой","Лёгкая куртка, карта, две фляги и фонарик. Положить фотоаппарат в верхний карман и проверить запасную батарею.","Метка 02 · Подготовка"],
    ["Наблюдения","8 июня","У камышовой отмели","На мелководье видны следы цапли. С высокого берега удобно наблюдать за птицами, если подойти тихо и остаться в тени.","Метка 03 · Птицы"]
  ];
  box.innerHTML=`<div class="study editor"><aside><small>Полевые заметки</small>${notes.map(n=>`<button>${n[0]}</button>`).join("")}</aside><section aria-live="polite" id="note"></section></div>`;
  const buttons=box.querySelectorAll("button");
  function select(index){
    const [,date,title,text,tag]=notes[index];
    buttons.forEach((b,i)=>b.setAttribute("aria-pressed",String(index===i)));
    $("note").innerHTML=`<small>${date} · Блокнот</small><h3>${title}</h3><p>${text}</p><hr><small>${tag}</small>`;
  }
  buttons.forEach((b,i)=>b.onclick=()=>select(i));
  select(0);
}
function studio() {
  const wave=Array.from({length:240},(_,i)=>{
    const energy=Math.abs(Math.sin(i*.049)*Math.cos(i*.024));
    const h=5+Math.round((17+52*energy)*(.56+.44*Math.sin(i*13.1)**2));
    return `M${i*3+1} ${80-h}v${h*2}`;
  }).join("");
  box.innerHTML=`<div class="study studio">
    <div class="bar"><div>Полевая запись.wav<small>Моно · 48 кГц</small></div><output for="cursor" id="time"></output></div>
    <svg viewBox="0 0 720 160" preserveAspectRatio="none" aria-label="Пример волновой формы" role="img">
      <path stroke="#303948" d="M0 80h720M180 0v160M360 0v160M540 0v160"/>
      <path stroke="#70d1c1" stroke-width="2" d="${wave}"/><path stroke="#fed785" stroke-width="3" id="needle"/>
    </svg>
    <label><input type="range" min="0" max="600" value="224" id="cursor" aria-label="Позиция записи">
    <span class="bar"><small>00:00</small><small>Позиция</small><small>01:00</small></span></label></div>`;
  function move(){
    const v=Number($("cursor").value);
    const time=v===600?"01:00.0":"00:"+String(Math.floor(v/10)).padStart(2,"0")+"."+v%10;
    $("time").value=time;
    $("cursor").setAttribute("aria-valuetext",time);
    $("needle").setAttribute("d",`M${1.5+v/600*717} 0v160`);
  }
  $("cursor").oninput=move;
  move();
}
function compact() {
  const jobs=["Экспорт PDF","Копия базы","Проверка ссылок","Сборка пакета","Сверка имён","Выгрузка XML","Журнал событий","Проверка диска","Сжатие архива","Отчёт за сутки"].map((name,i)=>[8032-i,name,i===2||i===6,[1,2,4,7,8,12,15,17,26,42][i]]);
  box.innerHTML=`<div class="study"><div class="row"><b id="total" aria-live="polite"></b><label><input type="checkbox" id="errors"> Только ошибки</label></div>
    <div class="tableWrap" tabindex="0" role="region" aria-label="Список заданий"><table>
    <thead><tr><th>№</th><th>Задание</th><th>Статус</th><th id="sort"><button id="order"></button></th></tr></thead>
    <tbody id="jobs"></tbody></table></div></div>`;
  let asc=true;
  function draw(){
    const items=jobs.filter(job=>!$("errors").checked||job[2]);
    if(!asc) items.reverse();
    $("sort").setAttribute("aria-sort",asc?"ascending":"descending");
    $("order").textContent=asc?"Время ↑":"Время ↓";
    $("total").textContent="Задания · "+items.length;
    $("jobs").innerHTML=items.map(([id,name,error,s])=>`<tr><td>${id}</td><td>${name}</td><td>${error?"<strong>Ошибка</strong>":"Готово"}</td><td>${s} с</td></tr>`).join("");
  }
  $("errors").onchange=draw;
  $("order").onclick=()=>{asc=!asc;draw();};
  draw();
}
function dashboard() {
  const data=[104,123,116,136,149,135,141,133,148,165,154,183,167,191];
  box.innerHTML=`<div class="study report"><div class="row"><b>Обработка документов</b><select id="range" aria-label="Период"><option value="7">7 дней</option><option value="14">14 дней</option></select></div>
    <output for="range" id="amount"></output><small>Документов за период · обновлено 14 июня</small>
    <div class="axis"><small>200<br>160<br>120<br>80<br>40<br>0</small>
    <svg viewBox="0 0 600 200" preserveAspectRatio="none" role="img" aria-label="Документы за день. Точные значения в таблице ниже">
    <defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#86dac0" stop-opacity=".68"/><stop offset="1" stop-color="#dcf8ec" stop-opacity=".3"/></linearGradient></defs>
    <path stroke="#d2e1dc" d="M0 0h600M0 40h600M0 80h600M0 120h600M0 160h600M0 200h600"/>
    <path id="area" fill="url(#fill)"/><path id="trend" fill="none" stroke="#097862" stroke-width="3" vector-effect="non-scaling-stroke"/></svg></div>
    <small class="bar"><span id="start"></span><span>14 июня</span></small>
    <details><summary>По дням</summary><table><thead><tr><th>Дата</th><th>Документов</th></tr></thead><tbody id="daily"></tbody></table></details></div>`;
  function draw(){
    const rows=data.slice(-Number($("range").value)), start=15-rows.length;
    const points=rows.map((n,i)=>`${i*600/(rows.length-1)} ${200-n}`).join(" L");
    $("start").textContent=start+" июня";
    $("amount").value=rows.reduce((a,b)=>a+b,0).toLocaleString("ru-RU");
    $("area").setAttribute("d","M"+points+" L600 200 L0 200 Z");
    $("trend").setAttribute("d","M"+points);
    $("daily").innerHTML=rows.map((n,i)=>`<tr><td>${i+start} июня</td><td>${n}</td></tr>`).join("");
  }
  $("range").onchange=draw;
  draw();
}
function show(){
  const [id,label,,intro,keep,test,render]=studies.find(s=>s[0]===location.hash.slice(1))||studies[0];
  for(const a of list.children) {
    if (a.hash==="#"+id) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  }
  document.title=label+" · Rust Windows UI Design";
  $("name").textContent=label;
  $("intro").textContent=intro;
  $("keep").textContent=keep;
  $("test").textContent=test;
  const real=id==="classic"||id==="minimal";
  $("kind").textContent=real?"Снимок · Rust / Win32":"Макет · HTML";
  tools.replaceChildren();
  box.replaceChildren();
  box.classList.remove("narrow");
  if (!real) toggle("Узкое окно",v=>box.classList.toggle("narrow",v));
  render();
}
window.addEventListener("hashchange",show);
show();
