/** Extract visible text from a previously saved public HTML file, without contacting the site. */
const fs = require("node:fs/promises");
const { chromium } = require("playwright");

async function extract() {
  const [input, output] = process.argv.slice(2);
  if (!input || !output) throw Error("Usage: node visible-text.cjs saved.html prospect.txt");
  const source = await fs.readFile(input, "utf8");
  if (source.length > 2000000) throw Error("Use a smaller HTML file.");
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({javaScriptEnabled:false, offline:true});
    await page.route("**/*", route => route.abort());
    await page.setContent(source, {waitUntil:"domcontentloaded"});
    const text = await page.evaluate(() => {
      document.querySelectorAll("nav,footer,header,aside,form,noscript,iframe").forEach(el => el.remove());
      return (document.querySelector("article,main") || document.body).innerText.trim();
    });
    if (!text) throw Error("No visible content. Save the rendered page as text.");
    await fs.writeFile(output, text, {flag:"wx"});
  } finally {
    await browser.close();
  }
}
extract().catch(error => { console.error(error.message); process.exitCode = 1; });
