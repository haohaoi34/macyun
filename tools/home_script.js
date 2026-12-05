class Component extends DCLogic {
  state = { products: null };
  // Live site: the home page shows up to three products marked "show on the home page" in the back office, of any brand.
  // If the request fails or nothing is marked, the band keeps its three plain facts instead.
  didMount() {
    if (!this.props.live) return;
    MacyunRT.api('GET', '/api/cards?featured=1&lang=' + encodeURIComponent(document.documentElement.lang)).then((r) => {
      if (r.ok) this.setState({ products: r.data.products });
    });
  }
  renderVals() {
    /*PRE:cards*/
    const s = this.state || {};
    const usd = (c) => money(c / 100);
    // The sample shown on the design canvas and the static preview. Prices are examples; the real ones are set in the back office.
    const sample = [
      { slug: 'claude-pro', brand: 'Claude', name: 'Claude Pro', region: L.sample_pro, from: 2200, state: 'in', badge: 'hot' },
      { slug: 'claude-max-5x', brand: 'Claude', name: 'Claude Max 5x', region: L.sample_max5, from: 10900, state: 'in', badge: 'pick' },
      { slug: 'claude-max-20x', brand: 'Claude', name: 'Claude Max 20x', region: L.sample_max20, from: 21500, state: 'pre', badge: '' }
    ];
    const list = (this.props.live ? s.products : sample) || [];
    const look = {
      in: { bg: '#dff3e4', ink: '#0d5c26', text: L.st_in },
      pre: { bg: '#ffe9c7', ink: '#7a3d00', text: L.st_pre },
      out: { bg: '#e8e8ed', ink: '#6e6e73', text: L.st_out }
    };
    const plans = list.slice(0, 3).map((p) => {
      const k = look[p.state] || look.out;
      return { href: 'CardBuy.dc.html?p=' + encodeURIComponent(p.slug), brand: p.brand, name: p.name, region: p.region || '',
               badge: (p.badge && L['badge_' + p.badge]) || '',
               from: p.from == null ? '' : fmt(L.from, { p: usd(p.from) }), state: k.text, bg: k.bg, ink: k.ink,
               cta: p.state === 'out' ? L.cta_view : L.cta_buy };
    });
    return { plans, hasPlans: plans.length > 0, noPlans: plans.length === 0 };
  }
}
