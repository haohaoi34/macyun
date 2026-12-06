class Component extends DCLogic {
  // The live site serves this page with the product already in it (page data, from /cards/<slug>/); otherwise the
  // product comes from the address (/cards/<slug>/ or ?p=) and is asked for.
  state = { product: ((MacyunRT.pageData && MacyunRT.pageData()) || {}).product || null, missing: false, value: null, qty: 1, pay: null,
            me: null, wallet: null, rate: null, busy: false, err: '', open: 0 };
  didMount() {
    if (!this.props.live) return;
    const api = MacyunRT.api;
    const at = location.pathname.match(/\/cards\/([a-z0-9][a-z0-9-]*)\/?$/);
    const have = this.state.product;
    this.slug = (have && have.slug) || (at && at[1] !== 'buy' ? at[1] : '') || new URLSearchParams(location.search).get('p') || '';
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem('mb_card') || 'null'); sessionStorage.removeItem('mb_card'); } catch (e) {}
    if (saved && saved.slug === this.slug) {
      this.setState({ value: saved.value, qty: saved.qty, pay: saved.pay });
      const agree = document.getElementById('agree');
      if (agree) agree.checked = !!saved.agree;
      this.refill = saved;                      // the email and contact fields appear once we know the visitor is signed out
    }
    if (!this.slug) { this.setState({ missing: true }); return; }
    Promise.all([have ? Promise.resolve({ ok: true, data: have })
                      : api('GET', '/api/cards/products/' + encodeURIComponent(this.slug) + '?lang=' + encodeURIComponent(document.documentElement.lang)),
                 api('GET', '/api/config'), api('GET', '/api/me')]).then(([p, cf, me]) => {
      if (!p.ok) { this.setState({ missing: true }); return; }
      this.setState({ product: p.data, rate: cf.ok ? cf.data.rate : null, dev: cf.ok && !!cf.data.dev, me: me.ok ? me.data : false });
      if (me.ok) api('GET', '/api/wallet').then((w) => { if (w.ok) this.setState({ wallet: w.data }); });
      else {
        MacyunRT.captchaWarm();                 // buying without an account goes through the bot check (when it is on)
        setTimeout(() => { const f = this.refill || {}; [['gmail', f.gmail], ['gim', f.gim]].forEach(([id, v]) => { const n = document.getElementById(id); if (n && v) n.value = v; }); }, 0);
      }
      if (!have) { try { document.title = p.data.name + ' – MacYun'; } catch (e) {} }
    });
  }
  renderVals() {
    /*PRE:cards,order,pay,acct,ui*/
    this.err = (code) => L['err_' + code] || L.err_generic;   // for the methods above, which run outside this function
    const s = this.state || {};
    const live = !!this.props.live;
    const usd = (c) => money(c / 100);
    const sample = {
      slug: 'claude-pro', brand: 'Claude', name: 'Claude Pro', region: L.sample_pro, intro: L.sample_intro, howto: [L.sample_how1, L.sample_how2, L.sample_how3],
      highlights: [L.sample_hl1, L.sample_hl2, L.sample_hl3], body_html: '<p>' + L.sample_body + '</p>', notes: [L.sample_note1, L.sample_note2],
      faq: [{ q: L.sample_q1, a: L.sample_a1 }, { q: L.sample_q2, a: L.sample_a2 }],
      related: [{ slug: 'claude-max', brand: 'Claude', name: 'Claude Max', region: L.sample_max5, from: 10900, state: 'in', badge: 'pick' },
                { slug: 'claude-ultra', brand: 'Claude', name: 'Claude Ultra', region: L.sample_max20, from: 21500, state: 'pre', badge: '' }],
      methods: ['balance', 'alipay', 'usdt'],
      skus: [{ id: 1, label: L.sample_m1, price: 2200, max_qty: 10, state: this.props.stock === 'pre' ? 'pre' : 'in', left: null, ship_hours: 72 },
             { id: 2, label: L.sample_m3, price: 6400, max_qty: 10, state: 'in', left: 3, ship_hours: 72 },
             { id: 3, label: L.sample_m6, price: 12600, max_qty: 5, state: 'pre', left: null, ship_hours: 72 },
             { id: 4, label: L.sample_m12, price: 24800, max_qty: 5, state: 'out', left: null, ship_hours: 72 }]
    };
    const p = live ? s.product : sample;
    if (!p) {
      return { ready: false, waiting: true, wait: s.missing ? L.p_not_found : L.loading, back: s.missing ? L.back_all : '',
               brand: L.eyebrow, title: s.missing ? L.p_title_missing : L.p_title_loading, hasRegion: false, hasIntro: false, hasHowto: false,
               hasHighlights: false, hasBody: false, hasNotes: false, hasFaq: false, hasRelated: false,
               values: [], pays: [], howto: [], highlights: [], notes: [], faqs: [], related: [], sum: {} };
    }
    // What the page says about the product (the back end writes the same values into the page it serves: shop_pages.py).
    const href = (slug) => (live ? 'Cards.dc.html' + encodeURIComponent(slug) + '/' : 'CardBuy.dc.html?p=' + encodeURIComponent(slug));
    const open = s.open;
    const about = {
      brand: p.brand, title: p.name, region: p.region || '', hasRegion: !!p.region, intro: p.intro || '', hasIntro: !!p.intro,
      hlLabel: L.hl_label, highlights: (p.highlights || []).map((t) => ({ text: t })), hasHighlights: !!(p.highlights && p.highlights.length),
      body: p.body_html || '', hasBody: !!p.body_html,
      howto: (p.howto || []).map((t, i) => ({ n: String(i + 1).padStart(2, '0'), text: t })), hasHowto: !!(p.howto && p.howto.length),
      notes: (p.notes || []).map((t) => ({ text: t })), hasNotes: !!(p.notes && p.notes.length),
      faqs: (p.faq || []).map((f, i) => ({ q: f.q, a: f.a, id: 'faq-' + (i + 1), open: open === i ? 'true' : 'false', closed: open !== i,
                                           turn: open === i ? 'rotate(180deg)' : 'none', toggle: () => this.setState({ open: open === i ? -1 : i }) })),
      hasFaq: !!(p.faq && p.faq.length),
      related: (p.related || []).map((q) => MacyunRT.shopTile(L, q, href(q.slug), money, fmt)), hasRelated: !!(p.related && p.related.length)
    };
    const sellable = p.skus.filter((k) => k.state !== 'out');
    const pick = p.skus.find((k) => k.id === s.value && k.state !== 'out') || sellable[0] || p.skus[0];
    const maxQty = Math.max(1, Math.min(pick.max_qty, pick.state === 'in' && pick.left ? Math.max(pick.left, 1) : pick.max_qty));
    const qty = Math.min(Math.max(1, s.qty || 1), maxQty);
    const total = pick.price * qty;
    // Payment methods this product takes; the balance only when it covers the total (cards are never bought on credit).
    const wallet = live ? s.wallet : { balance: 76410 };
    const payData = [
      { key: 'balance', title: L.pay_balance, sub: wallet ? fmt(L.pay_balance_sub, { n: usd(wallet.balance) }) : L.balance_signin },
      { key: 'alipay', title: L.pay_alipay, sub: L.pay_alipay_sub },
      { key: 'usdt', title: L.pay_usdt, sub: L.pay_usdt_sub }
    ].filter((m) => p.methods.indexOf(m.key) >= 0);
    // Signed out: the balance needs an account, so it is shown greyed out and never picked.
    const guestMode = live && s.me === false;
    const usable = (m) => !(guestMode && m.key === 'balance');
    const payKey = (payData.find((m) => m.key === s.pay && usable(m)) || payData.find((m) => usable(m) && (m.key !== 'balance' || !wallet || wallet.balance >= total))
                    || payData.find(usable) || {}).key;
    const ring = (on, off) => (on ? '0 0 0 2px #0071e3 inset' : off ? '0 0 0 1px #d2d2d7 inset' : '0 0 0 1px #86868b inset');
    const mk = (o) => ({ sub: '', price: '', off: false, ...o, hasSub: !!o.sub, ring: ring(o.on, o.off), ink: o.off ? '#86868b' : '#1d1d1f', subInk: o.off ? '#86868b' : '#6e6e73' });
    const stockText = (k) => k.state === 'in' ? (k.left ? fmt(L.left_n, { n: k.left }) : L.st_in_long)
      : k.state === 'pre' ? fmt(L.st_pre_long, { h: k.ship_hours }) : L.st_out;
    const shipText = pick.state === 'in' ? L.ship_now : fmt(L.ship_pre, { h: pick.ship_hours });
    // CNY at the rate set in the back office (fen, half up, integer arithmetic like the server).
    const rate = live ? s.rate : '7.20';
    const fen = rate ? Math.floor((total * Math.round(parseFloat(rate) * 10000) + 5000) / 10000) : null;
    const cnyText = (f) => fmt(L.cny, { n: (() => { const w = String(Math.floor(f / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep); return w + L.dec + String(f % 100).padStart(2, '0'); })() });
    const payLine = payKey === 'alipay' && fen != null ? fmt(L.pay_cny, { method: L.pay_alipay, cny: cnyText(fen), rate })
      : payKey === 'usdt' ? fmt(L.pay_usdt_line, { usd: usd(total) }) : payKey === 'balance' ? fmt(L.pay_balance_line, { usd: usd(total) }) : '';
    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value.trim() : ''; };
    const toLogin = () => {
      try {
        const a = document.getElementById('agree');
        sessionStorage.setItem('mb_card', JSON.stringify({ slug: p.slug, value: pick.id, qty, pay: payKey, agree: !!(a && a.checked), gmail: val('gmail'), gim: val('gim') }));
      } catch (e) {}
      location.href = 'Login.dc.html?next=' + encodeURIComponent(location.pathname + location.search);
    };
    // Signed out: buy without an account. The cards go to the email given; signing up with it later shows the codes.
    const guestBuy = () => {
      const email = val('gmail');
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) {
        this.setState({ err: L.err_bad_email });
        const n = document.getElementById('gmail'); if (n) n.focus();
        return;
      }
      this.setState({ busy: true, err: '' });
      MacyunRT.captcha('guest').then((captcha) => MacyunRT.api('POST', '/api/guest/cards', { sku_id: pick.id, qty, pay_method: payKey, lang: L.lang, email,
                                                                                         contact: val('gim'), captcha, max_total: total,
                                                                                         expected_total_cny: payKey === 'alipay' ? fen : null })).then((r) => {
        if (!r.ok) {
          const e = r.data.error || '';
          if (e === 'signed_in') { location.reload(); return; }
          this.setState({ busy: false, err: e === 'too_many_unpaid' ? L.err_guest_unpaid : e === 'price_changed' ? L.price_changed : this.err(e) });
          return;
        }
        MacyunRT.guestSave(r.data.no, r.data.token);
        location.href = r.data.pay_url || ('GuestOrder.dc.html?no=' + encodeURIComponent(r.data.no));
      });
    };
    const submit = () => {
      if (!live || s.busy) return;
      const agree = document.getElementById('agree');
      if (!agree || !agree.checked) { this.setState({ err: L.err_agree }); return; }
      if (s.me === false) { if (payKey) guestBuy(); return; }
      if (!s.me || !payKey) return;
      if (payKey === 'balance' && wallet && wallet.balance < total) { this.setState({ err: L.err_insufficient_funds }); return; }
      this.setState({ busy: true, err: '' });
      const spec = { sku_id: pick.id, qty, pay_method: payKey };
      const approve = (quote) => window.confirm(fmt(L.confirm_payment, { amount: payKey === 'alipay' ? cnyText(quote.total_cny) : usd(quote.total) }));
      MacyunRT.checkout('/api/cards/orders', '/api/cards/quote', { ...spec, lang: L.lang }, spec, s.me.id, approve).then((r) => {
        if (r.cancelled) { this.setState({ busy: false }); return; }
        if (r.status === 401) { toLogin(); return; }
        if (!r.ok) {
          const err = r.uncertain ? L.billing_duplicate_unknown : r.data.error === 'price_changed' ? L.price_changed : this.err(r.data.error || '');
          this.setState({ busy: false, err }); return;
        }
        location.href = r.data.pay_url || ('CardOrder.dc.html?no=' + encodeURIComponent(r.data.no));
      });
    };
    return {
      ready: true, waiting: false, ...about,
      values: p.skus.map((k) => mk({ title: k.label, sub: stockText(k), price: usd(k.price), on: k.id === pick.id, off: k.state === 'out',
                                      pick: () => this.setState({ value: k.id, err: '' }) })),
      qty, lessOff: qty <= 1, moreOff: qty >= maxQty,
      less: () => this.setState({ qty: qty - 1, err: '' }), more: () => this.setState({ qty: qty + 1, err: '' }),
      qtyHint: fmt(L.qty_hint, { n: maxQty }),
      pays: payData.map((m) => mk({ ...m, on: m.key === payKey, off: !usable(m), pick: () => { if (usable(m)) this.setState({ pay: m.key, err: '' }); } })),
      guestMode,
      sum: { name: p.name, label: pick.label, price: usd(pick.price), qty, ship: shipText, shipInk: pick.state === 'in' ? '#1d7a36' : '#b64400',
             total: usd(total), payLine },
      submit, busy: !!s.busy, submitText: s.busy ? L.submitting : L.submit,
      err: s.err, hasErr: !!s.err
    };
  }
}
