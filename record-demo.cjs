const { chromium } = require("playwright");
const fs = require("node:fs/promises");
const path = require("node:path");

async function main() {
  const base = new URL("http://127.0.0.1:" + (process.env.SALES_DESK_PORT || "8730"));
  const browser = await chromium.launch();
  const context = await browser.newContext({viewport:{width:1440,height:960},
    recordVideo:{dir:"evidence/capture",size:{width:1440,height:960}}});
  await context.route("**/*", route => {
    return new URL(route.request().url()).origin === base.origin ? route.continue() : route.abort();
  });
  const page = await context.newPage();
  const video = page.video();
  const pause = ms => page.waitForTimeout(ms);
  try {
    await page.goto(base.origin);
    await page.getByText("Application restricted to loopback",{exact:false}).waitFor();
    for (const [index,product,intent] of [[0,"Dispatch Board","interested"],[1,"Ledger Match","later"]]) {
      await page.getByLabel("Sample campaign").selectOption(String(index));
      await page.getByLabel("Seller",{exact:true}).scrollIntoViewIfNeeded();
      await pause(7000);
      await page.getByLabel("Saved prospect evidence").scrollIntoViewIfNeeded();
      await pause(7000);
      const response = page.waitForResponse(r => r.url().endsWith("/api/jobs") && r.request().method()==="POST");
      await page.getByRole("button",{name:"Run local workflow"}).click();
      const {id} = await (await response).json();
      let job;
      for (let attempt=0;attempt<600;attempt++) {
        job = await (await page.request.get(base.origin+"/api/jobs/"+id)).json();
        if(job.error) throw Error(job.error);
        if(job.status==="complete") break;
        await pause(2000);
      }
      if(job.status!=="complete" || job.logs.length!==8 || job.results["Reply classification"].intent!==intent)
        throw Error("Incomplete run or incorrect sample reply classification for "+product);
      await page.locator(".status",{hasText:"complete"}).waitFor();
      await fs.writeFile("evidence/"+(index===0?"dispatch-reviewed":"ledger-reviewed")+".json",JSON.stringify(job,null,2));
      await page.getByText("Source and campaign inputs",{exact:true}).click();
      await pause(5000);
      await page.getByText("Source and campaign inputs",{exact:true}).click();
      for(const card of await page.locator("article").all()) {
        await card.evaluate(el=>el.scrollIntoView({block:"center"}));
        await pause(index===0 ? 13500 : 10500);
      }
      await page.getByText("Local inference log",{exact:true}).click();
      await page.locator("pre").evaluate(el=>el.scrollIntoView({block:"start"}));
      await pause(6000);
      if(index===0) await page.screenshot({path:"evidence/inference-reviewed.png"});
    }
    await page.getByLabel("Filter by product").selectOption("Ledger Match");
    await pause(6000);
    await page.getByLabel("Filter by product").selectOption("");
    await page.getByRole("heading",{name:"Prospect pipeline"}).scrollIntoViewIfNeeded();
    await pause(6000);
    await page.screenshot({path:"evidence/pipeline-reviewed.png"});
    await context.close();
    await fs.rename(await video.path(),path.resolve("evidence/Harvey-Local.webm"));
  } finally { await browser.close(); }
}
main().catch(error=>{console.error(error);process.exitCode=1});
