class Component extends DCLogic {
  state = { products: null, failed: false };
  // Live site: the products for sale come from the back end, in the page's language, in the order set in the back office
  // (the ones shown on the home page first).
  didMount() {
    if (!this.props.live) return;
    MacyunRT.api('GET', '/api/cards?lang=' + encodeURIComponent(document.documentElement.lang)).then((r) => {
      this.setState(r.ok ? { products: r.data.products } : { failed: true });
    });
  }
  renderVals() {
    /*PRE:cards*/
    const s = this.state || {};
    const live = !!this.props.live;
    const usd = (c) => money(c / 100);
    // The sample shown on the design canvas and the static preview. Prices are examples; the real ones are set in the back office.
    const sample = [
      { slug: 'claude-pro', brand: 'Claude', name: 'Claude Pro', region: L.sample_pro, from: 2200, state: 'in', featured: true, badge: 'hot' },
      { slug: 'claude-max-5x', brand: 'Claude', name: 'Claude Max 5x', region: L.sample_max5, from: 10900, state: 'in', featured: true, badge: 'pick' },
      { slug: 'claude-max-20x', brand: 'Claude', name: 'Claude Max 20x', region: L.sample_max20, from: 21500, state: 'pre', featured: true, badge: '' },
      { slug: 'steam-us', brand: 'Steam', name: L.sample_steam, region: L.sample_region, from: 1090, state: 'in', featured: false, badge: '' },
      { slug: 'apple-us', brand: 'Apple', name: L.sample_apple, region: L.sample_region, from: 2600, state: 'pre', featured: false, badge: 'new' }
    ];
    const list = live ? s.products : sample;
    if (!list) {
      return { waiting: true, wait: s.failed ? L.load_failed : L.loading, groups: [] };
    }
    const look = {
      in: { bg: '#dff3e4', ink: '#0d5c26', text: L.st_in },
      pre: { bg: '#ffe9c7', ink: '#7a3d00', text: L.st_pre },
      out: { bg: '#e8e8ed', ink: '#6e6e73', text: L.st_out }
    };
    const tile = (p) => {
      const k = look[p.state] || look.out;
      return { href: 'CardBuy.dc.html?p=' + encodeURIComponent(p.slug), brand: p.brand, name: p.name, region: p.region || '',
               badge: (p.badge && L['badge_' + p.badge]) || '',
               from: p.from == null ? '' : fmt(L.from, { p: usd(p.from) }), state: k.text, bg: k.bg, ink: k.ink,
               cta: p.state === 'out' ? L.cta_view : L.cta_buy };
    };
    // One section per brand, in the order the products come (the back office's order, home page products first).
    const groups = [];
    const at = {};
    list.forEach((p) => {
      if (!(p.brand in at)) { at[p.brand] = groups.length; groups.push({ brand: p.brand, items: [] }); }
      groups[at[p.brand]].items.push(tile(p));
    });
    groups.forEach((g) => { g.hasHead = groups.length > 1; });
    return { waiting: list.length === 0, wait: L.empty, groups };
  }
}
