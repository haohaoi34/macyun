class Component extends DCLogic {
  state = { order: null, missing: false, stale: false, busy: false, err: '', dev: false };
  // Live site: the order number comes from ?no=, the order from the back end. While the order waits for payment
  // or for a machine, the page checks again by itself.
  didMount() {
    if (!this.props.live) return;
    this.no = new URLSearchParams(location.search).get('no') || '';
    this.started = Date.now();
    this.retryDelay = 0;
    document.addEventListener('visibilitychange', () => {
      clearTimeout(this.timer);
      if (!document.hidden && this.nextCheck) this.load();
    });
    MacyunRT.api('GET', '/api/config').then((r) => { if (r.ok) this.setState({ dev: !!r.data.dev }); });
    this.load();
  }
  load(manual = false) {
    clearTimeout(this.timer);
    if (manual) this.started = Date.now();
    if (document.hidden || this.loadingOrder || this.state.busy) return;
    if (!this.no) { this.setState({ missing: true }); return; }
    this.loadingOrder = true;
    MacyunRT.api('GET', '/api/orders/' + encodeURIComponent(this.no)).then((r) => {
      this.loadingOrder = false;
      if (this.state.busy) return;
      if (r.status === 401) {                      // signed out: an order bought without an account is followed on the status page
        location.href = MacyunRT.guestToken(this.no) ? 'GuestOrder.dc.html?no=' + encodeURIComponent(this.no)
          : 'Login.dc.html?next=' + encodeURIComponent(location.pathname + location.search);
        return;
      }
      if (r.status === 404) {
        this.nextCheck = 0;
        this.setState({ order: null, missing: true, stale: false });
        return;
      }
      if (r.ok) {
        this.retryDelay = 0;
        this.setState({ order: r.data, missing: false, stale: false });
        this.nextCheck = r.data.status === 'unpaid' ? 4000 : r.data.status === 'preorder' ? 30000 : 0;
      } else {
        this.retryDelay = Math.min(this.retryDelay ? this.retryDelay * 2 : 4000, 30000);
        this.nextCheck = this.retryDelay;
        this.setState({ stale: true });
      }
      if (this.nextCheck && !document.hidden && Date.now() - this.started < 30 * 60 * 1000) {
        this.timer = setTimeout(() => this.load(), this.nextCheck);
      }
    });
  }
  act(path, then) {
    if (this.state.busy || this.state.stale || this.loadingOrder) return;
    clearTimeout(this.timer);
    this.setState({ busy: true, err: '' });
    MacyunRT.api('POST', path).then((r) => {
      if (!r.ok) {
        if (r.status === 401) { location.href = 'Login.dc.html?next=' + encodeURIComponent(location.pathname + location.search); return; }
        this.setState({ busy: false, err: this.err(r.data.error) });
        if (this.nextCheck) this.load();
        return;
      }
      then(r.data);
    });
  }
  renderVals() {
    /*PRE:pay,order,acct,ui*/
    this.err = (code) => L['err_' + code] || L.err_generic;   // for the methods above, which run outside this function
    const s = this.state || {};
    const live = !!this.props.live;
    const P = /*PRICES*/null;
    const usd = (c) => money(c / 100);
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const cny = (fen) => fmt(L.cny, { n: (() => { const w = String(Math.floor(fen / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep); return w + L.dec + String(fen % 100).padStart(2, '0'); })() });
    const when = (iso) => { try { return new Intl.DateTimeFormat(L.lang, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); } catch (e) { return iso || ''; } };
    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };

    // The sample order shown on the design canvas and the static preview.
    let o = s.order;
    if (!live) {
      const chip = P.mac[0].chips.find((c) => c.chip === 'M6') || P.mac[0].chips[0];
      const st = this.props.status || 'delivered';
      o = { no: 'MB20261202001', status: st, model: 'Mac mini', chip: chip.chip, cpu: chip.variants[0][0], gpu: chip.variants[0][1],
            memory_gb: chip.memory[0][0], storage_gb: chip.storage[0][0], months: 1, ai: [], discount: 0, discount_code: null,
            total: chip.base, total_cny: Math.floor((chip.base * 72000 + 5000) / 10000), rate: '7.20', pay_method: 'alipay',
            created_at: '2026-12-02T09:12:00+08:00', paid_at: st === 'unpaid' || st === 'cancelled' ? null : '2026-12-02T09:14:00+08:00',
            deadline_at: st === 'preorder' ? '2026-12-05T09:14:00+08:00' : null, delivered_at: st === 'delivered' ? '2026-12-02T09:14:00+08:00' : null,
            pay_before: '2026-12-02T09:42:00+08:00' };
    }
    const manual = { retryStatus: live && !s.missing && !!(s.stale || (o && (o.status === 'unpaid' || o.status === 'preorder'))),
      retry: () => this.load(true), retryText: L.retry, statusUnavailable: !!s.stale,
      statusText: L.status_unavailable + ' ' + L.checking_payment };
    if (!o) {
      return { ...manual, ready: false, waiting: !s.stale, wait: s.missing ? L.not_found : L.loading,
               eyebrow: this.no ? fmt(L.eyebrow, { no: this.no }) : L.eyebrow_plain,
               title: s.missing ? L.title_missing : L.title_loading, sub: '', steps: [], d: {}, hasErr: false };
    }

    const st = o.status;
    const done = { bar: '#1d1d1f', fill: '#1d1d1f', ink: '#1d1d1f', mark: '✓' };
    const now = { bar: '#0071e3', fill: '#fff', ink: '#1d1d1f', mark: '' };
    const todo = { bar: '#d2d2d7', fill: '#fff', ink: '#6e6e73', mark: '', state: L.state_todo };
    const stop = { bar: '#86868b', fill: '#86868b', ink: '#6e6e73', mark: '×' };
    const steps = [
      { name: L.step1, ...done, state: when(o.created_at) },
      st === 'unpaid' ? { name: L.step2, ...now, state: fmt(L.pay_before, { time: when(o.pay_before) }) }
        : st === 'cancelled' ? { name: L.step2, ...stop, state: L.state_cancelled }
        : { name: L.step2, ...done, state: when(o.paid_at) },
      st === 'preorder' ? { name: L.step3, ...now, state: fmt(L.state_pre, { time: when(o.deadline_at) }) }
        : st === 'delivered' || st === 'refunded' ? { name: L.step3, ...done, state: L.state_auto }
        : { name: L.step3, ...todo },
      st === 'delivered' ? { name: L.step4, ...done, state: when(o.delivered_at) }
        : st === 'refunded' ? { name: L.step4, ...stop, state: L.state_refunded }
        : { name: L.step4, ...todo }
    ];
    const copy = {
      delivered: [L.title_delivered, L.sub_delivered, L.foot_delivered],
      preorder: [L.title_pre, fmt(L.sub_pre, { time: when(o.deadline_at) }), L.foot_pre],
      unpaid: [L.title_pending, L.sub_pending, L.foot_pending],
      cancelled: [L.title_cancelled, L.sub_cancelled, ''],
      refunded: [L.title_refunded, L.sub_refunded, '']
    }[st] || [L.title_pending, '', ''];
    const aiName = (a) => {
      const full = a.split ? fmt(L.tier_full, { name: a.brand + ' ' + a.name, usd: num(a.official / 100) }) : a.brand + ' ' + a.name;
      return a.guard ? fmt(L.guard_name, { name: full }) : full;
    };
    const paid = st !== 'unpaid' && st !== 'cancelled';
    const no = o.no;
    return {
      ...manual, ready: true, waiting: false,
      eyebrow: fmt(L.eyebrow, { no }), title: copy[0], sub: copy[1], foot: copy[2], steps,
      amountLabel: paid ? L.amount_paid : L.amount_due,
      showDevices: st === 'delivered' || st === 'preorder',
      showPay: st === 'unpaid', showCancel: st === 'unpaid' && live, showReorder: st === 'cancelled',
      showDev: st === 'unpaid' && live && !!s.dev,
      busy: !!(s.busy || s.stale), err: s.err, hasErr: !!s.err,
      payText: L.act_pay_now, devText: L.dev_pay, cancelText: L.act_cancel,
      payNow: () => { if (!live) return; this.act('/api/orders/' + encodeURIComponent(no) + '/pay', (d) => { if (d.pay_url) location.href = d.pay_url; else this.setState({ busy: false, err: L.err_pay_unavailable }); }); },
      devPay: () => this.act('/api/dev/pay/' + encodeURIComponent(no), () => { this.setState({ busy: false }); this.load(true); }),
      cancel: () => this.act('/api/orders/' + encodeURIComponent(no) + '/cancel', (d) => {
        clearTimeout(this.timer);
        this.nextCheck = 0;
        this.setState({ busy: false, order: d });
      }),
      d: {
        product: o.model + ' · ' + cap(fmt(L.chip, { c: o.chip })),
        cores: cap(fmt(L.chip_sub, { cpu: fmt(L.cpu, { n: o.cpu }), gpu: fmt(L.gpu, { n: o.gpu }) })),
        mem: cap(fmt(L.mem, { n: o.memory_gb })),
        ssd: cap(fmt(L.ssd, { s: size(o.storage_gb) })),
        hasAi: o.ai.length > 0,
        ai: o.ai.map(aiName).join(L.list_sep),
        term: fmt(L.term_line, { label: termLabel[o.months] || '', months: pl(L.months, o.months) }),
        hasDiscount: o.discount > 0,
        promoLabel: o.discount_source === 'user' ? L.member_row : fmt(L.promo_row, { code: o.discount_code || '' }),
        discount: usd(o.discount),
        hasAiDiscount: (o.ai_discount || 0) > 0,
        aiDiscount: usd(o.ai_discount || 0),
        aiDiscountLabel: L.member_ai_row,
        pay: { alipay: L.pay_alipay, usdt: L.pay_usdt, balance: L.pay_balance, wxpay: L.pay_wechat }[o.pay_method] || L.pay_alipay,
        total: usd(o.total),
        cny: o.pay_method === 'usdt' ? L.usdt_line : o.pay_method === 'balance' ? L.balance_line
          : fmt(paid ? L.cny_paid : L.cny_due, { cny: cny(o.total_cny), rate: o.rate })
      }
    };
  }
}
