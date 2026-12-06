class Component extends DCLogic {
  state = { open: 0 };
  renderVals() {
    /*PRE:prvfaq*/
    const s = this.state || {};
    // Our own row: the base rent of the M4 and M6 Mac mini from tools/prices.json, or the live prices set in the back office.
    const P = /*PRICES*/null;
    const mini = P.mac.find((m) => m.model === 'Mac mini') || { chips: [] };
    const base = (chip) => { const c = mini.chips.find((x) => x.chip === chip); return c ? money(c.base / 100) : ''; };
    const open = s.open;
    const faqs = L.prvfaqs.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                          turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    return { m4: base('M4'), m6: base('M6'), faqs };
  }
}
