class Component extends DCLogic {
  state = { order: null, none: false, busy: false, err: '', dev: false };
  // Live site: the order number comes from ?no=. The browser that placed the order (without an account) has its token
  // and follows the order here until it is paid and delivered. Any other browser, or no token, gets the explanation:
  // the order is waiting for whoever signs up with the email it was placed with. A signed-in owner goes to the order page.
  didMount() {
    if (!this.props.live) return;
    this.no = (new URLSearchParams(location.search).get('no') || '').slice(0, 32);
    this.token = this.no ? MacyunRT.guestToken(this.no) : '';
    this.started = Date.now();
    const card = this.no.indexOf('CD') === 0;
    MacyunRT.api('GET', '/api/me').then((me) => {
      if (!me.ok || !this.no) return;
      MacyunRT.api('GET', (card ? '/api/cards/orders/' : '/api/orders/') + encodeURIComponent(this.no)).then((r) => {
        if (r.ok) location.replace((card ? 'CardOrder.dc.html?no=' : 'Pay.dc.html?no=') + encodeURIComponent(this.no));
      });
    });
    if (!this.token) { this.setState({ none: true }); return; }
    MacyunRT.api('GET', '/api/config').then((r) => { if (r.ok) this.setState({ dev: !!r.data.dev }); });
    this.load();
  }
  head() { return { 'X-Order-Token': this.token }; }
  load() {
    MacyunRT.api('GET', '/api/guest/orders/' + encodeURIComponent(this.no) + '?lang=' + encodeURIComponent(document.documentElement.lang), null, this.head()).then((r) => {
      if (!r.ok) { this.setState({ none: true }); return; }
      this.setState({ order: r.data, busy: false });
      clearTimeout(this.timer);
      const wait = r.data.status === 'unpaid' ? 4000 : r.data.status === 'preorder' ? 30000 : 0;
      if (wait && Date.now() - this.started < 30 * 60 * 1000) this.timer = setTimeout(() => this.load(), wait);
    });
  }
  act(path, then) {
    this.setState({ busy: true, err: '' });
    MacyunRT.api('POST', path, null, this.head()).then((r) => {
      if (!r.ok) { this.setState({ busy: false, err: this.err(r.data.error) }); return; }
      then(r.data);
    });
  }
  renderVals() {
    /*PRE:gorder,pay,cards,order,acct*/
    this.err = (code) => L['err_' + code] || L.err_generic;   // for the methods above, which run outside this function
    const s = this.state || {};
    const live = !!this.props.live;
    const usd = (c) => money(c / 100);
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const cny = (fen) => fmt(L.cny, { n: (() => { const w = String(Math.floor(fen / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep); return w + L.dec + String(fen % 100).padStart(2, '0'); })() });
    const when = (iso) => { try { return new Intl.DateTimeFormat(L.lang, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); } catch (e) { return iso || ''; } };
    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };

    // The sample shown on the design canvas and the static preview.
    let o = s.order;
    let none = !!s.none;
    if (!live) {
      const st = this.props.status || 'delivered';
      none = st === 'none';
      const card = this.props.kind === 'card';
      o = { no: card ? 'CD20261205001742' : 'MB20261205004217', kind: card ? 'card' : 'mac', status: st, email: 'buyer@example.com', email_masked: 'b***@example.com',
            model: 'Mac mini', chip: 'M4', cpu: 10, gpu: 10, memory_gb: 16, storage_gb: 256, months: 1, ai: [],
            product: 'Claude Pro', label: L.sample_m1, qty: 2, price: 2200, slug: 'claude-pro',
            total: card ? 4400 : 5990, total_cny: card ? 31680 : 43128, rate: '7.20', pay_method: 'alipay',
            created_at: '2026-12-05T09:12:00+08:00', paid_at: st === 'unpaid' || st === 'cancelled' ? null : '2026-12-05T09:13:00+08:00',
            delivered_at: st === 'delivered' ? '2026-12-05T09:13:00+08:00' : null,
            deadline_at: st === 'preorder' ? '2026-12-08T09:13:00+08:00' : null, pay_before: '2026-12-05T09:42:00+08:00' };
    }
    const no = live ? this.no : o.no;
    const card = (o ? o.kind === 'card' : String(no || '').indexOf('CD') === 0);
    // After signing up or signing in, straight to what was bought: the Mac under My Devices, the cards on their order page.
    const target = card ? 'CardOrder.dc.html?no=' + encodeURIComponent(no || '') : 'Account.dc.html';
    const registerHref = 'Register.dc.html?next=' + encodeURIComponent(target);
    const loginHref = 'Login.dc.html?next=' + encodeURIComponent(target);
    if (none) {
      return { ready: false, none: true, waiting: false, eyebrow: no ? fmt(L.eyebrow, { no }) : L.eyebrow_plain, title: L.gtitle_none, sub: L.gsub_none,
               foot: L.gfoot, registerHref, loginHref, registerText: L.act_signup, loginText: L.act_login, steps: [], d: {}, hasErr: false };
    }
    if (!o) {
      return { ready: false, none: false, waiting: true, wait: L.loading, eyebrow: L.eyebrow_plain, title: L.title_loading, sub: '', steps: [], d: {}, hasErr: false };
    }

    const st = o.status;
    const email = o.email_masked;
    const item = card ? o.product + ' ' + o.label + ' × ' + o.qty : '';
    const done = { bar: '#1d1d1f', fill: '#1d1d1f', ink: '#1d1d1f', mark: '✓' };
    const now = { bar: '#0071e3', fill: '#fff', ink: '#1d1d1f', mark: '' };
    const todo = { bar: '#d2d2d7', fill: '#fff', ink: '#6e6e73', mark: '', state: L.state_todo };
    const stop = { bar: '#86868b', fill: '#86868b', ink: '#6e6e73', mark: '×' };
    const paid = st === 'preorder' || st === 'delivered' || st === 'refunded';
    const steps = [
      { name: L.step1, ...done, state: when(o.created_at) },
      st === 'unpaid' ? { name: L.step2, ...now, state: fmt(L.pay_before, { time: when(o.pay_before) }) }
        : st === 'cancelled' ? { name: L.step2, ...stop, state: L.state_cancelled }
        : { name: L.step2, ...done, state: when(o.paid_at) },
      st === 'preorder' ? { name: card ? L.step_ship : L.step3, ...now, state: fmt(card ? L.state_wait : L.state_pre, { time: when(o.deadline_at) }) }
        : st === 'delivered' || st === 'refunded' ? { name: card ? L.step_ship : L.step3, ...done, state: when(o.delivered_at || o.paid_at) }
        : { name: card ? L.step_ship : L.step3, ...todo },
      st === 'preorder' || st === 'delivered' ? { name: L.gstep_claim, ...now, state: fmt(L.gstate_claim, { email }) }
        : st === 'refunded' ? { name: L.gstep_claim, ...stop, state: L.state_refunded }
        : { name: L.gstep_claim, ...todo }
    ];
    const copy = {
      unpaid: [L.title_pending, fmt(L.gsub_pending, { time: when(o.pay_before), email }), L.foot_pending],
      preorder: [card ? L.title_wait : L.title_pre, fmt(card ? L.gsub_pre_card : L.gsub_pre_mac, { time: when(o.deadline_at), email, item }), L.gfoot],
      delivered: [card ? L.gtitle_card : L.gtitle_mac, fmt(card ? L.gsub_card : L.gsub_mac, { email }), card ? L.gfoot : L.gfoot_mac + ' ' + L.gfoot],
      cancelled: [L.title_cancelled, L.sub_cancelled, ''],
      refunded: [L.title_refunded, L.sub_refunded, '']
    }[st] || [L.title_pending, '', ''];
    const aiName = (a) => {
      const full = a.split ? fmt(L.tier_full, { name: a.brand + ' ' + a.name, usd: num(a.official / 100) }) : a.brand + ' ' + a.name;
      return a.guard ? fmt(L.guard_name, { name: full }) : full;
    };
    const base = '/api/guest/orders/' + encodeURIComponent(no);
    return {
      ready: true, none: false, waiting: false,
      eyebrow: fmt(L.eyebrow, { no }), title: copy[0], sub: copy[1], foot: copy[2], steps,
      amountLabel: paid ? L.amount_paid : L.amount_due,
      isMac: !card, isCard: card,
      showClaim: st === 'preorder' || st === 'delivered',
      showPay: st === 'unpaid', showCancel: st === 'unpaid' && live, showDev: st === 'unpaid' && live && !!s.dev,
      showAgain: st === 'cancelled', againHref: card ? (o.slug ? 'Cards.dc.html' + encodeURIComponent(o.slug) + '/' : 'Cards.dc.html') : 'Order.dc.html',
      registerHref, loginHref, registerText: L.act_register, loginText: L.act_login,
      // The sign-up and sign-in forms start with the address the order was placed with.
      remember: () => { try { sessionStorage.setItem('mb_email', o.email); } catch (e) {} },
      busy: !!s.busy, err: s.err, hasErr: !!s.err,
      payText: L.act_pay_now, devText: L.dev_pay, cancelText: L.act_cancel,
      payNow: () => { if (!live) return; this.act(base + '/pay', (d) => { if (d.pay_url) location.href = d.pay_url; else this.setState({ busy: false, err: L.err_pay_unavailable }); }); },
      devPay: () => this.act(base + '/dev-pay', () => this.load()),
      cancel: () => this.act(base + '/cancel', (d) => this.setState({ busy: false, order: d })),
      d: card ? {
        product: o.product, label: o.label, qty: o.qty, price: usd(o.price), email,
        pay: { alipay: L.pay_alipay, usdt: L.pay_usdt }[o.pay_method] || L.pay_alipay, total: usd(o.total),
        cny: o.pay_method === 'usdt' ? L.usdt_line : fmt(paid ? L.cny_paid : L.cny_due, { cny: cny(o.total_cny), rate: o.rate })
      } : {
        product: o.model + ' · ' + cap(fmt(L.chip, { c: o.chip })),
        cores: cap(fmt(L.chip_sub, { cpu: fmt(L.cpu, { n: o.cpu }), gpu: fmt(L.gpu, { n: o.gpu }) })),
        mem: cap(fmt(L.mem, { n: o.memory_gb })),
        ssd: cap(fmt(L.ssd, { s: size(o.storage_gb) })),
        hasAi: o.ai.length > 0,
        ai: o.ai.map(aiName).join(L.list_sep),
        term: fmt(L.term_line, { label: termLabel[o.months] || '', months: pl(L.months, o.months) }),
        email,
        pay: { alipay: L.pay_alipay, usdt: L.pay_usdt }[o.pay_method] || L.pay_alipay, total: usd(o.total),
        cny: o.pay_method === 'usdt' ? L.usdt_line : fmt(paid ? L.cny_paid : L.cny_due, { cny: cny(o.total_cny), rate: o.rate })
      }
    };
  }
}
