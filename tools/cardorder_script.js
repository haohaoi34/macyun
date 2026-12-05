class Component extends DCLogic {
  state = { order: null, missing: false, busy: false, err: '', dev: false, codes: null, copied: -2 };
  // Live site: the order number comes from ?no=, the order from the back end. While it waits for payment or for
  // cards, the page checks again by itself. Codes are fetched only when the customer asks to see them.
  didMount() {
    if (!this.props.live) return;
    this.no = new URLSearchParams(location.search).get('no') || '';
    this.started = Date.now();
    MacyunRT.api('GET', '/api/config').then((r) => { if (r.ok) this.setState({ dev: !!r.data.dev }); });
    this.load();
  }
  load() {
    if (!this.no) { this.setState({ missing: true }); return; }
    MacyunRT.api('GET', '/api/cards/orders/' + encodeURIComponent(this.no) + '?lang=' + encodeURIComponent(document.documentElement.lang)).then((r) => {
      if (r.status === 401) {                      // signed out: an order bought without an account is followed on the status page
        location.href = MacyunRT.guestToken(this.no) ? 'GuestOrder.dc.html?no=' + encodeURIComponent(this.no)
          : 'Login.dc.html?next=' + encodeURIComponent(location.pathname + location.search);
        return;
      }
      if (!r.ok) { this.setState({ missing: true }); return; }
      this.setState({ order: r.data, busy: false });
      if (r.data.status === 'delivered' && r.data.revealed && !this.state.codes) this.reveal();
      clearTimeout(this.timer);
      const wait = r.data.status === 'unpaid' ? 4000 : r.data.status === 'preorder' ? 30000 : 0;
      if (wait && Date.now() - this.started < 30 * 60 * 1000) this.timer = setTimeout(() => this.load(), wait);
    });
  }
  act(path, then) {
    this.setState({ busy: true, err: '' });
    MacyunRT.api('POST', path).then((r) => {
      if (!r.ok) { this.setState({ busy: false, err: this.err(r.data.error) }); return; }
      then(r.data);
    });
  }
  reveal() { this.act('/api/cards/orders/' + encodeURIComponent(this.no) + '/reveal', (d) => this.setState({ busy: false, codes: d.codes })); }
  copy(text, i) {
    const done = () => { this.setState({ copied: i }); clearTimeout(this.ct); this.ct = setTimeout(() => this.setState({ copied: -2 }), 2000); };
    try { navigator.clipboard.writeText(text).then(done, () => {}); } catch (e) {}
  }
  renderVals() {
    /*PRE:cards,pay,order,acct*/
    this.err = (code) => L['err_' + code] || L.err_generic;   // for the methods above, which run outside this function
    const s = this.state || {};
    const live = !!this.props.live;
    const usd = (c) => money(c / 100);
    const cny = (fen) => fmt(L.cny, { n: (() => { const w = String(Math.floor(fen / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep); return w + L.dec + String(fen % 100).padStart(2, '0'); })() });
    const when = (iso) => { try { return new Intl.DateTimeFormat(L.lang, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); } catch (e) { return iso || ''; } };

    // The sample order shown on the design canvas and the static preview.
    let o = s.order;
    let codes = s.codes;
    if (!live) {
      const st = this.props.status || 'delivered';
      o = { no: 'CD20261205001742', status: st, product: 'Claude Pro', label: L.sample_m1, qty: 2, price: 2200, total: 4400, rate: '7.20',
            total_cny: 31680, pay_method: 'alipay', created_at: '2026-12-05T09:12:00+08:00',
            paid_at: st === 'unpaid' || st === 'cancelled' ? null : '2026-12-05T09:13:00+08:00',
            delivered_at: st === 'delivered' ? '2026-12-05T09:13:00+08:00' : null,
            deadline_at: st === 'preorder' ? '2026-12-08T09:13:00+08:00' : null, pay_before: '2026-12-05T09:42:00+08:00', revealed: true, slug: 'claude-pro' };
      codes = st === 'delivered' ? ['7RFX-2KQ9-MZ4T-8HWD', '3LPN-6VBC-QJ8R-1TXE'] : null;
    }
    if (!o) {
      return { ready: false, waiting: true, wait: s.missing ? L.not_found : L.loading, eyebrow: L.eyebrow, title: s.missing ? L.title_missing : L.title_loading,
               sub: '', steps: [], codes: [], d: {}, hasErr: false };
    }
    const st = o.status;
    const item = o.product + ' ' + o.label + ' × ' + o.qty;
    const done = { bar: '#1d1d1f', fill: '#1d1d1f', ink: '#1d1d1f', mark: '✓' };
    const now = { bar: '#0071e3', fill: '#fff', ink: '#1d1d1f', mark: '' };
    const todo = { bar: '#d2d2d7', fill: '#fff', ink: '#6e6e73', mark: '', state: L.state_todo };
    const stop = { bar: '#86868b', fill: '#86868b', ink: '#6e6e73', mark: '×' };
    const shown = !!codes;
    const steps = [
      { name: L.step1, ...done, state: when(o.created_at) },
      st === 'unpaid' ? { name: L.step2, ...now, state: fmt(L.pay_before, { time: when(o.pay_before) }) }
        : st === 'cancelled' ? { name: L.step2, ...stop, state: L.state_cancelled }
        : { name: L.step2, ...done, state: when(o.paid_at) },
      st === 'preorder' ? { name: L.step_ship, ...now, state: fmt(L.state_wait, { time: when(o.deadline_at) }) }
        : st === 'delivered' ? { name: L.step_ship, ...done, state: when(o.delivered_at) }
        : st === 'refunded' ? { name: L.step_ship, ...stop, state: L.state_refunded }
        : { name: L.step_ship, ...todo },
      st === 'delivered' ? (shown || o.revealed ? { name: L.step_view, ...done, state: L.state_shown } : { name: L.step_view, ...now, state: L.state_ready })
        : { name: L.step_view, ...todo }
    ];
    const copy = {
      delivered: [L.title_sent, shown ? L.sub_shown : L.sub_sent, ''],
      preorder: [L.title_wait, fmt(L.sub_wait, { item, time: when(o.deadline_at) }), L.foot_wait],
      unpaid: [L.title_pending, L.sub_pending, L.foot_pending],
      cancelled: [L.title_cancelled, L.sub_cancelled, ''],
      refunded: [L.title_refunded, L.sub_card_refunded, '']
    }[st] || [L.title_pending, '', ''];
    const paid = st !== 'unpaid' && st !== 'cancelled';
    const no = o.no;
    const list = (codes || []).map((c, i) => ({ n: String(i + 1), code: c, copyText: s.copied === i ? L.copied : L.copy, copy: () => this.copy(c, i) }));
    const download = () => {
      try {
        const text = item + '\n' + no + '\n\n' + (codes || []).join('\n') + '\n';
        const a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
        a.download = 'macyun-' + no + '.txt';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      } catch (e) {}
    };
    return {
      ready: true, waiting: false,
      eyebrow: fmt(L.eyebrow_no, { no }), title: copy[0], sub: copy[1], foot: copy[2], steps,
      showCodes: st === 'delivered' && shown, codes: list, codesNote: L.codes_note,
      copyAllText: s.copied === -1 ? L.copied : L.copy_all, copyAll: () => this.copy((codes || []).join('\n'), -1),
      downloadText: L.download, download,
      showReveal: st === 'delivered' && !shown, revealText: L.reveal, reveal: () => { if (live) this.reveal(); },
      amountLabel: paid ? L.amount_paid : L.amount_due,
      showPay: st === 'unpaid' && o.pay_method !== 'balance', showCancel: st === 'unpaid' && live,
      showDev: st === 'unpaid' && live && !!s.dev, showAgain: (st === 'cancelled' || st === 'delivered' || st === 'refunded') && !!o.slug,
      againHref: (o.slug ? 'Cards.dc.html' + encodeURIComponent(o.slug) + '/' : 'Cards.dc.html'),
      busy: !!s.busy, err: s.err, hasErr: !!s.err,
      payText: L.act_pay_now, devText: L.dev_pay, cancelText: L.act_cancel,
      payNow: () => { if (!live) return; this.act('/api/cards/orders/' + encodeURIComponent(no) + '/pay', (d) => { if (d.pay_url) location.href = d.pay_url; else this.setState({ busy: false, err: L.err_pay_unavailable }); }); },
      devPay: () => this.act('/api/cards/orders/' + encodeURIComponent(no) + '/dev-pay', () => this.load()),
      cancel: () => this.act('/api/cards/orders/' + encodeURIComponent(no) + '/cancel?lang=' + encodeURIComponent(L.lang), (d) => this.setState({ busy: false, order: d })),
      d: {
        product: o.product, label: o.label, price: usd(o.price), qty: o.qty,
        pay: { alipay: L.pay_alipay, usdt: L.pay_usdt, balance: L.pay_balance }[o.pay_method] || L.pay_alipay,
        total: usd(o.total),
        cny: o.pay_method === 'usdt' ? L.usdt_line : o.pay_method === 'balance' ? L.balance_line
          : fmt(paid ? L.cny_paid : L.cny_due, { cny: cny(o.total_cny), rate: o.rate })
      }
    };
  }
}
