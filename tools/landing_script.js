class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:order,FAQ*/
    const s = this.state || {};
    // Starting prices of every chip ({{m4}}, {{m6}}, {{m5pro}}, {{m5max}}, {{m5ultra}}), from tools/prices.json in US cents
    // per month; on the live site the ones set in the back office replace them.
    const P = /*PRICES*/null;
    const out = {};
    P.mac.forEach((m) => m.chips.forEach((c) => { out[c.chip.toLowerCase().replace(/\s+/g, '')] = fmt(L.from, { p: money(c.base / 100) }); }));
    const open = s.open;
    out.faqs = L.FAQs.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                      turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    return out;
  }
}
