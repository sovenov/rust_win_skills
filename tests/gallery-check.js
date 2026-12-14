// Run with playwright-cli run-code against the local gallery in an isolated tab.
async page => {
  const failures = [];
  const expect = (value, label) => { if (!value) failures.push(label); };
  const find = selector => page.locator(selector);
  const click = selector => find(selector).click();
  const errors=[];
  page.on("pageerror", error => errors.push(String(error)));
  await page.reload();
  await page.setViewportSize({width:1376,height:890});
  const ids = await find("#profiles button").evaluateAll(nodes=>nodes.map(b=>b.dataset.id));
  const layouts = await find("#layout option").evaluateAll(nodes=>nodes.map(o=>o.value));
  expect(ids.length===12 && layouts.length===10,"Profile / layout count");
  const choose = name => find("#layout").selectOption(name);
  const act = name => click('#app [data-act="'+name+'"]');
  // Check all combinations without pointer delays. Real interactions follow below.
  const matrix = await page.evaluate(({ids,layouts})=>{
    const errors=[];
    const find = selector => document.querySelector(selector);
    let count=0;
    for(const narrow of [false,true]){
      if(narrow)find("#narrow").click();
      for(const id of ids){
        find('#profiles [data-id="'+id+'"]').click();
        for(const layout of layouts){
          const select=find("#layout");
          select.value=layout;
          select.dispatchEvent(new Event("change"));
          for(const theme of ["light","dark"]){
            if(find("#app").dataset.theme!==theme)find("#dark").click();
            const app=find("#app");
            if(app.dataset.profile!==id || app.dataset.theme!==theme || app.children.length<2 ||
               find("#export").disabled || app.scrollWidth>app.clientWidth+1 || document.documentElement.scrollWidth>innerWidth+1){
              errors.push([id,layout,theme,narrow,app.scrollWidth-app.clientWidth]);
            }
            count++;
          }
        }
      }
    }
    return {count,errors};
  },{ids,layouts});
  expect(!matrix.errors.length,JSON.stringify(matrix.errors.slice(0,8)));
  await click("#narrow");
  await click("#dark");
  await click("#rust");
  const captures=new Set();
  for(const id of ids){
    await click('#profiles [data-id="'+id+'"]');
    for(let i=0;i<2;i++){
      captures.add(await find("#actual").evaluate(async img=>{await img.decode(); return img.src;}));
      await click("#dark");
    }
  }
  expect(captures.size===24,"Missing native captures");
  await click("#compare");
  await find("#second").selectOption("win7");
  await click('[data-id="win11"]');
  for(const mode of ["light","dark"]){
    const shots=await find("#pair img").evaluateAll(async nodes=>Promise.all(nodes.map(async img=>{
      await img.decode();
      return img.src===img.parentElement.href && img.src.split("/").pop();
    })));
    expect(shots.join()===["lab-win11-"+mode+".png","lab-win7-"+mode+".png"].join(),"Paired previews "+mode);
    await click("#dark");
  }
  await click("#mock");
  await choose("detail");
  await click("#high");
  expect(await find("#app").evaluate(node=>getComputedStyle(node).backgroundColor==="rgb(0, 0, 0)"),"High contrast preview");
  expect(await find("#tokens").isHidden() && await find("#dark").isDisabled(),"Contrast mode hides export");
  await click("#high");
  expect(await find("#tokens").isVisible() && await find("#dark").isEnabled(),"Restore editable theme");
  await click('[data-scene="2"]');
  await click('[data-id="win7"]');
  expect(await find("#app h3").innerText()==="Сосны в тумане","Selection lost on restyle");
  await act("min"); await act("min"); await act("close"); await act("open");
  await choose("classic");
  await find("#query").fill("море");
  expect(await find("#rows tbody tr").count()===2,"Filtering");
  await find("#app summary").nth(3).click();
  await act("find");
  expect(await find("#query").evaluate(n=>document.activeElement===n),"Focus search");
  await find("#query").fill("xyz");
  await find("#rows [data-act=clear]").click();
  expect(await find("#rows tbody tr").count()===6,"Empty result reset");
  await choose("sidebar");
  await click('[data-album="Горы"]');
  expect(await find(".tiles button").count()===2,"Albums");
  await choose("grid"); await find("th button").click();
  expect(await find("tbody tr").first().innerText().then(s=>s.includes("Ледник")),"Numeric sort");
  await choose("dashboard"); await act("measure");
  expect(await find(".stat").innerText()==="6 шт.","Summary");
  await choose("editor"); await find("#note").fill("Черновик");
  await click('[data-id="macos"]'); await act("commit");
  await choose("workspace");await act("rotate");await act("gray");
  expect(await find(".gray.rotate").count()===1,"Workspace");await act("restore");
  await choose("editor"); expect(await find("#note").inputValue()==="Черновик","Note retention");
  await choose("single");await find("#format").selectOption("PNG");
  await choose("wizard"); await act("next"); await act("prev");
  expect(await find("#format").inputValue()==="PNG","Wizard selection");
  await choose("tray"); await act("pause");await act("tray");await act("tray");
  expect(await find(".flyout p").innerText()==="Приостановлено","Tray state");
  await click("#tune"); await find("#role").selectOption("ink");
  await find("#color").fill("#ffffff");
  expect(await find("#export").isDisabled(),"Bad palette accepted");
  await click("#reset");expect(await find("#export").isEnabled(),"Profile reset");
  await click("#components-link");
  await find("#lookup").fill("TrackPopupMenuEx");
  expect(await find("#cards details").count()===1,"Win32 lookup");
  await find("#cards summary").first().click();
  expect(await find("#cards code").isVisible(),"Component details");
  await find("#lookup").fill("");
  expect(await find("#cards details").count()===56,"Component count");
  await click("#styles-link");
  await page.setViewportSize({width:375,height:850});
  for (const layout of layouts){
    await choose(layout);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1 && document.querySelector("#app").scrollWidth<=document.querySelector("#app").clientWidth+1),"Overflow at 375: "+layout);
  }
  await click('nav a[href="examples.html"]');
  await find("#list a").first().waitFor();
  const tools = find("#tools button");
  const names = ["Classic Windows", "Fluent", "Minimal", "Professional", "Dark Studio", "Compact", "Dashboard"];
  const images = new Set();
  async function checkImage() {
    const url = await find(".shot").evaluate(async img => {
      await img.decode();
      return img.naturalWidth > 0 && img.src;
    });
    expect(url, "Image unavailable");
    images.add(url);
  }
  async function checkLayout(label) {
    const width = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(width <= 1, label + " page overflow " + width);
    expect(await find("#list [aria-current=page]").count() === 1, label + " current link");
  }
  for (const width of [1280, 375]) {
    await page.setViewportSize({width, height: 900});
    for (const name of names) {
      await page.getByRole("link", {name, exact:true}).click();
      await page.getByRole("heading", {name, exact:true}).waitFor();
      await checkLayout(name);
      switch (name) {
        case "Classic Windows":
          await checkImage();
          await tools.first().click();
          await checkImage();
          break;
        case "Fluent":
          await click("#copies");
          expect(await find("#period").isDisabled(), "Dependency");
          await click("#copies");
          expect(await find("#period").isEnabled(), "Re-enable");
          break;
        case "Minimal":
          await checkImage();
          // Toggle one control at a time to visit the other seven states.
          for (const i of [0,1,0,2,0,1,0]) {
            await tools.nth(i).click();
            await checkImage();
          }
          break;
        case "Professional":
          await find(".editor button").nth(1).click();
          expect((await find("#note").innerText()).includes("Что взять"), "Document switch");
          break;
        case "Dark Studio":
          await find("#cursor").press("End");
          expect(await find("#time").innerText() === "01:00.0", "End of recording");
          break;
        case "Compact":
          await click("#order");
          expect(await find("#jobs td").last().innerText() === "1 с", "Sort");
          await click("#errors");
          expect(await find("#jobs tr").count() === 2, "Filter");
          break;
        case "Dashboard":
          await find("#range").selectOption("14");
          await click("summary");
          const numbers = await find("#daily td:last-child").allTextContents();
          const amount = Number((await find("#amount").innerText()).replace(/\s/g, ""));
          expect(numbers.length === 14 && numbers.reduce((a,b)=>a+Number(b),0) === amount, "Period sum");
          break;
      }
      if (name !== "Classic Windows") await tools.first().click();
      await checkLayout(name + " narrow");
    }
  }
  expect(images.size === 10, "Unique native previews");
  failures.push(...errors);
  if (failures.length) throw Error(failures.join(", "));
  return {combinations:matrix.count, profiles:ids.length, layouts:layouts.length, native:captures.size, previousExamples:names.length, widths:[1376,1280,375], previousImages:images.size};
}
