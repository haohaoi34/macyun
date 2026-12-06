class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:order,cmp,price,pricefaq*/
    const s = this.state || {};
    // Every amount comes from tools/prices.json in US cents per month; on the live site the ones set in the back office replace them.
    const P = /*PRICES*/null;
    const usd = (c) => money(c / 100);
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const chip = (v) => fmt(L.cpu_gpu, { c: v[0], g: v[1] });
    // The same scale as the configurator and the back end: the monthly rent times the term's multiplier, half up to the cent.
    const scale = (c, off) => Math.floor((c * Math.round(off * 100) + 50) / 100);
    // The options above the base configuration, each with what it adds a month; * marks memory that needs a given processor.
    const adds = (list, name) => {
      const more = list.slice(1).map((x) => (x[1] ? fmt(L.add, { o: name(x), p: usd(x[1]) }) : name(x)) + (x[2] ? '*' : ''));
      return more.length ? more.join(L.list_sep) : L.no_upgrade;
    };

    const chips = [];
    P.mac.forEach((m) => m.chips.forEach((c) => chips.push({ model: m.model, c })));
    const cards = chips.map(({ model, c }) => ({
      name: model + ' ' + c.chip,
      from: fmt(L.from, { p: usd(c.base) }),
      spec: fmt(L.spec, { chip: chip(c.variants[0]), mem: size(c.memory[0][0]), ssd: size(c.storage[0][0]) }),
      href: model === 'Mac Studio' ? 'OrderStudio.dc.html' : 'Order.dc.html'
    }));

    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };
    const terms = P.terms.map((t) => ({
      label: termLabel[t[0]] || pl(L.months, t[0]),
      tag: t[1] < 1 ? fmt(L.off, { p: Math.round((1 - t[1]) * 100), z: String(Math.round(t[1] * 100)).replace(/0$/, '') }) : ''
    }));
    const termRows = chips.map(({ model, c }) => ({ name: model + ' ' + c.chip, cells: P.terms.map((t) => usd(scale(c.base, t[1]))) }));
    const upRows = chips.map(({ model, c }) => ({
      name: model + ' ' + c.chip,
      cpu: adds(c.variants.map((v) => [v, v[2]]), (x) => chip(x[0])),
      mem: adds(c.memory, (x) => size(x[0])),
      ssd: adds(c.storage, (x) => size(x[0]))
    }));

    const host = (kind, baked, name) => ({ t: fmt(L.plan, { name, p: money(MacyunRT.hostPrice(kind, baked, this)) }) });
    const hostLines = [host('Mac mini', /*HOST_MINI*/null, 'Mac mini'), host('Mac Studio', /*HOST_STUDIO*/null, 'Mac Studio'),
                       host('desktop', /*HOST_DESKTOP*/null, L.desktop)];
    const tiers = (P.ai && P.ai.claude) || [];
    const claudePlans = tiers.map((t) => ({ t: fmt(L.plan, { name: t.name, p: usd(t.price) }) }));
    const first = tiers[0];

    const open = s.open;
    const faqs = L.pricefaqs.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                            turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    return {
      chips: cards, terms, termRows, upRows, hostLines, claudePlans,
      claudeGuard: first ? fmt(L.guard, { name: first.name, p: usd(first.guard) }) : '',
      faqs
    };
  }
}
