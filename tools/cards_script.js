class Component extends DCLogic {
  // Keep the catalog order set in the back office within each category. The live site serves this page with the
  // products already in it (page data); otherwise they are asked for.
  state = { products: ((MacyunRT.pageData && MacyunRT.pageData()) || {}).products || null, failed: false, open: 0 };
  didMount() {
    if (!this.props.live || this.state.products) return;
    MacyunRT.api('GET', '/api/cards?lang=' + encodeURIComponent(document.documentElement.lang)).then((r) => {
      this.setState(r.ok && Array.isArray(r.data?.products) ? { products: r.data.products } : { failed: true });
    });
  }
  renderVals() {
    /*PRE:cards,shopfaq*/
    const s = this.state || {};
    const live = !!this.props.live;
    // The sample shown on the design canvas and the static preview. Prices are examples; the real ones are set in the back office.
    const sample = [
      { slug: 'claude-pro', category: 'membership', brand: 'Claude', name: 'Claude Pro', region: L.sample_pro, from: 2200, state: 'in', featured: true, badge: 'hot' },
      { slug: 'claude-max', category: 'membership', brand: 'Claude', name: 'Claude Max', region: L.sample_max5, from: 10900, state: 'in', featured: true, badge: 'pick' },
      { slug: 'claude-ultra', category: 'membership', brand: 'Claude', name: 'Claude Ultra', region: L.sample_max20, from: 21500, state: 'pre', featured: true, badge: '' }
    ];
    // Questions and answers: every answer is in the page; the closed ones are hidden.
    const open = s.open;
    const faqs = L.shopfaqs.map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                             turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) }));
    const list = live ? s.products : sample;
    const href = (slug) => (live ? 'Cards.dc.html' + encodeURIComponent(slug) + '/' : 'CardBuy.dc.html?p=' + encodeURIComponent(slug));
    const categories = { membership: [], gift_card: [], other: [] };
    for (const product of list || []) {
      const category = Object.hasOwn(categories, product.category) ? product.category : 'other';
      categories[category].push(MacyunRT.shopTile(L, product, href(product.slug), money, fmt));
    }
    // A category with nothing on sale is left out; while the products are loading every heading stays.
    const show = {};
    for (const category of Object.keys(categories)) {
      show[category] = !list || categories[category].length > 0;
    }
    const allEmpty = Boolean(list) && Object.values(categories).every((c) => c.length === 0);
    return { waiting: !list, wait: s.failed ? L.load_failed : L.loading, emptyLabel: L.empty, categories, show, allEmpty, faqs };
  }
}
