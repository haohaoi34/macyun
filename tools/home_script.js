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
    // The sample shown on the design canvas and the static preview. Prices are examples; the real ones are set in the back office.
    const sample = [
      { slug: 'claude-pro', brand: 'Claude', name: 'Claude Pro', region: L.sample_pro, from: 2200, state: 'in', badge: 'hot' },
      { slug: 'claude-max', brand: 'Claude', name: 'Claude Max', region: L.sample_max5, from: 10900, state: 'in', badge: 'pick' },
      { slug: 'claude-ultra', brand: 'Claude', name: 'Claude Ultra', region: L.sample_max20, from: 21500, state: 'pre', badge: '' }
    ];
    const list = (this.props.live ? s.products : sample) || [];
    const href = (slug) => (this.props.live ? 'Cards.dc.html' + encodeURIComponent(slug) + '/' : 'CardBuy.dc.html?p=' + encodeURIComponent(slug));
    const plans = list.slice(0, 3).map((p) => MacyunRT.shopTile(L, p, href(p.slug), money, fmt));
    return { plans, hasPlans: plans.length > 0, noPlans: plans.length === 0 };
  }
}
