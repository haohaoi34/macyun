// Build step: runs every page script once and writes the page's initial HTML, so the content is in the HTML that search engines fetch.
const fs = require('fs');
const rt = require('./rt.js');
global.MacyunRT = rt;            // page scripts call MacyunRT.prices() and friends while rendering
const jobs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = {};
for (const job of jobs) {
  let vals = {};
  if (job.script) {
    const Component = new Function('DCLogic', job.script + '\n;return Component;')(rt.DCLogic);
    const c = new Component();
    c.props = job.props || {};
    vals = c.renderVals();
  }
  out[job.id] = rt.render(job.tpl, vals, []);
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
