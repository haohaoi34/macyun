class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:cmp,order,cmpfaq*/
    const s = this.state || {};
    // Prices come from tools/prices.json in US cents per month; on the live site the ones set in the back office replace them.
    const P = /*PRICES*/null;
    const usd = (c) => money(c / 100);
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const cores = (n) => pl(L.cores, n);
    const uniq = (list) => list.filter((v, i) => list.indexOf(v) === i).sort((a, b) => a - b);
    // Two options read "A or B", three or four are listed, more read "A to B".
    const options = (list, name) => {
      const v = uniq(list).map(name);
      if (v.length === 1) return v[0];
      // Chinese and Japanese put no space between a word and 或 / または: "15 核或 18 核", but "16GB 或 24GB".
      const tight = (t) => t.replace(/([\u3040-\u30ff\u3400-\u9fff]) (?=[\u3040-\u30ff\u3400-\u9fff])/g, '$1');
      if (v.length === 2) return tight(fmt(L.or, { a: v[0], b: v[1] }));
      if (v.length <= 4) return v.join(L.list_sep);
      return fmt(L.range, { a: v[0], b: v[v.length - 1] });
    };
    // The same scale as the configurator and the back end: the monthly rent times the term's multiplier, half up to the cent.
    const scale = (c, off) => Math.floor((c * Math.round(off * 100) + 50) / 100);
    const order = (model) => (model === 'Mac Studio' ? 'OrderStudio.dc.html' : 'Order.dc.html');
    const more = (model) => (model === 'Mac Studio' ? 'MacStudio.dc.html' : 'MacMini.dc.html');
    const fit = (chip) => L['fit_' + chip.toLowerCase().replace(/\s+/g, '')] || '';

    const chips = [];
    P.mac.forEach((m) => m.chips.forEach((c) => chips.push({
      model: m.model, chip: c.chip, base: c.base,
      from: fmt(L.from, { p: usd(c.base) }),
      cpu: options(c.variants.map((v) => v[0]), cores),
      gpu: options(c.variants.map((v) => v[1]), cores),
      mem: options(c.memory.map((x) => x[0]), size),
      ssd: options(c.storage.map((x) => x[0]), size),
      fit: fit(c.chip),
      href: order(m.model),
      pick: fmt(L.pick, { name: m.model + ' ' + c.chip })
    })));

    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };
    const terms = P.terms.map((t) => ({
      label: termLabel[t[0]] || pl(L.months, t[0]),
      tag: t[1] < 1 ? fmt(L.off, { p: Math.round((1 - t[1]) * 100), z: String(Math.round(t[1] * 100)).replace(/0$/, '') }) : ''
    }));
    const termRows = chips.map((c) => ({ model: c.model, chip: c.chip, cells: P.terms.map((t) => usd(scale(c.base, t[1]))) }));

    const max = (list) => Math.max.apply(null, list);
    const models = P.mac.map((m) => ({
      name: m.model,
      chips: m.chips.map((c) => c.chip).join(L.list_sep),
      from: fmt(L.from, { p: usd(Math.min.apply(null, m.chips.map((c) => c.base))) }),
      cpu: fmt(L.up_to, { v: cores(max(m.chips.map((c) => max(c.variants.map((v) => v[0]))))) }),
      gpu: fmt(L.up_to, { v: cores(max(m.chips.map((c) => max(c.variants.map((v) => v[1]))))) }),
      mem: fmt(L.up_to, { v: size(max(m.chips.map((c) => max(c.memory.map((x) => x[0]))))) }),
      ssd: fmt(L.up_to, { v: size(max(m.chips.map((c) => max(c.storage.map((x) => x[0]))))) }),
      fit: m.model === 'Mac Studio' ? L.fit_studio : L.fit_mini,
      more: more(m.model), order: order(m.model),
      moreLabel: fmt(L.more_about, { name: m.model }), pick: fmt(L.pick, { name: m.model })
    }));

    const mini = P.mac.find((m) => m.model === 'Mac mini');
    const rentFrom = mini ? Math.min.apply(null, mini.chips.map((c) => c.base)) : 0;
    const host = MacyunRT.hostPrice('Mac mini', /*HOST*/null, this);

    // Claude: the official price of each plan, the price when added to a rental, and the account guarantee on top.
    const tiers = (P.ai && P.ai.claude) || [];
    const list = (key) => tiers.map((t) => fmt(L.plan, { name: t.name, p: usd(t[key]) })).join(L.list_sep);
    const first = tiers[0];

    const open = s.open;
    const faqs = L.cmpfaqs.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                          turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    return {
      chips, count: chips.length, terms, termRows, models,
      waysRent: fmt(L.ways_rent, { p: usd(rentFrom) }),
      waysHost: fmt(L.ways_host, { p: money(host) }),
      claudeOfficial: list('official'),
      claudeAddon: list('price'),
      claudeGuard: first ? fmt(L.guard, { name: first.name, p: usd(first.guard) }) : '',
      faqs
    };
  }
}
