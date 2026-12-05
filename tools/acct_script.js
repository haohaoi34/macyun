class Component extends DCLogic {
  state = { tab: 0, me: null, devices: null, orders: null, cardOrders: null, show: {}, copied: '', renew: null, rterm: 0, rpay: 'alipay',
            rbusy: false, rerr: '', pwBusy: false, pwMsg: '', pwOk: false,
            tickets: null, compose: false, tdev: null, tcat: '', tbusy: false, terr: '', tinfo: '', topen: {}, tsend: {},
            wallet: null, txns: null, more: false, wamt: 10000, wpay: null, wbusy: false, werr: '', winfo: '', wok: false, wdev: '',
            dev: null, avol: '', abusy: false, aerr: '', kscope: 'read', kbusy: false, kerr: '', newKey: '', kcopied: false,
            sbusy: {}, serr: {}, resetFor: null, invoices: null, billBusy: false, billMsg: '', billOk: false,
            hooks: null, whEv: [], hookBusy: false, hookErr: '', newSecret: '', scopied: false, whInfo: '', loadErrors: {} };
  // Live site: everything on this page belongs to the signed-in user and comes from the back end.
  didMount() {
    if (!this.props.live) return;
    const params = new URLSearchParams(location.search);
    const tab = params.get('tab');
    const want = ['devices', 'orders', 'balance', 'tickets', 'api', 'settings'].indexOf(tab === 'overview' ? 'devices' : tab);
    const topup = params.get('topup') || '';
    this.topup = /^TU\d+$/.test(topup) ? topup : '';
    this.setState({ tab: want < 0 ? (this.topup ? 2 : 0) : want });
    this.requests = new Map();
    let scrollToCards = location.hash === '#cards';
    document.addEventListener('visibilitychange', () => {
      clearTimeout(this.timer);
      clearTimeout(this.topupTimer);
      if (document.hidden || !this.state.me) return;
      if (this.state.tab === 0 && this.deviceDelay) this.reload();
      if (this.topup && this.topupChecks <= 12) this.watchTopup();
    });
    // Billing details: filled in once each time the Settings tab opens (repaints keep what the customer is typing).
    document.addEventListener('mb:paint', () => {
      const cards = scrollToCards && document.getElementById('cards');
      if (cards) {
        scrollToCards = false;
        cards.scrollIntoView();
      }
      const shown = !!document.getElementById('bill-name');
      const b = this.state.me && this.state.me.billing;
      if (shown && !this.billShown && b) {
        [['bill-name', 'name'], ['bill-company', 'company'], ['bill-tax', 'tax_id'], ['bill-addr', 'address']].forEach(([id, k]) => {
          const n = document.getElementById(id); if (n) n.value = b[k] || '';
        });
      }
      this.billShown = shown && !!b;
    });
    this.loadAccount();
  }
  signIn() {
    if (window.MacyunNav) window.MacyunNav.signedOut();
    location.href = 'Login.dc.html?next=' + encodeURIComponent(location.pathname + location.search);
  }
  loadAccount() {
    this.loadData('me', '/api/me', (data) => ({ me: data })).then((r) => {
      if (!r.ok) return;
      if (window.MacyunNav) window.MacyunNav.signedIn(r.data);
      this.loadTab(this.state.tab);
      this.topupChecks = 0;
      if (this.topup) this.watchTopup();
    });
  }
  loadData(key, url, select) {
    if (this.requests.has(key)) return this.requests.get(key);
    const task = MacyunRT.api('GET', url).then((r) => {
      this.requests.delete(key);
      if (r.status === 401) { this.signIn(); return r; }
      this.setState({ ...(r.ok ? select(r.data) : {}), loadErrors: { ...this.state.loadErrors, [key]: !r.ok } });
      return r;
    });
    this.requests.set(key, task);
    return task;
  }
  tabFields(tab) {
    return [['devices'], ['orders', 'cardOrders', 'invoices'], ['wallet', 'invoices'], ['tickets', 'devices'], ['dev', 'hooks'], []][tab];
  }
  loadTab(tab) {
    clearTimeout(this.timer);
    const sources = {
      devices: ['/api/devices', (d) => ({ devices: d.devices })],
      orders: ['/api/orders', (d) => ({ orders: d.orders })],
      cardOrders: ['/api/cards/orders?lang=' + encodeURIComponent(document.documentElement.lang), (d) => ({ cardOrders: d.orders })],
      invoices: ['/api/invoices', (d) => ({ invoices: d.invoices })],
      tickets: ['/api/tickets', (d) => ({ tickets: d.tickets })],
      dev: ['/api/developer', (d) => ({ dev: d })],
      hooks: ['/api/webhooks', (d) => ({ hooks: d })],
      wallet: ['/api/wallet', (d) => ({ wallet: d, txns: d.txns, more: d.more })]
    };
    this.tabFields(tab).forEach((field) => {
      if (field !== 'devices' || tab !== 0) {
        if (this.state[field] == null || this.state.loadErrors[field]) this.loadData(field, ...sources[field]);
      }
    });
    if (tab === 0) this.reload();
  }
  pickTab(tab) {
    this.setState({ tab });
    if (this.props.live && this.state.me) this.loadTab(tab);
  }
  // The gateway can take time to confirm an existing top-up, including after a transient error.
  watchTopup(manual = false) {
    clearTimeout(this.topupTimer);
    if (manual) this.topupChecks = 0;
    if (!this.topup || this.topupInFlight || document.hidden) return;
    this.topupInFlight = true;
    const no = this.topup;
    MacyunRT.api('GET', '/api/wallet/topups/' + encodeURIComponent(no)).then((r) => {
      this.topupInFlight = false;
      if (r.status === 401) { this.signIn(); return; }
      if (r.status === 404) { this.topup = ''; this.setState({ winfo: 'missing', wok: false }); return; }
      if (r.ok && r.data.status === 'paid') {
        this.topup = '';
        this.setState({ winfo: 'paid', wok: true });
        this.reloadWallet();
        return;
      }
      if (r.ok && r.data.status === 'cancelled') {
        this.topup = '';
        this.setState({ winfo: 'cancelled', wok: false });
        return;
      }
      this.setState({ winfo: r.ok ? 'waiting' : 'stale', wok: false });
      if (++this.topupChecks <= 12 && !document.hidden) {
        this.topupTimer = setTimeout(() => this.watchTopup(), r.ok ? 5000 : Math.min(5000 * this.topupChecks, 30000));
      }
    });
  }
  reloadWallet() {
    const tab = this.state.tab;
    if (tab === 4) {
      this.loadData('dev', '/api/developer', (d) => ({ dev: d }));
      this.loadData('hooks', '/api/webhooks', (d) => ({ hooks: d }));
      return;
    }
    this.loadData('wallet', '/api/wallet', (d) => ({ wallet: d, txns: d.txns, more: d.more }));
  }
  reload() {
    clearTimeout(this.timer);
    if (document.hidden) { this.deviceDelay = 15000; return; }
    this.loadData('devices', '/api/devices', (d) => ({ devices: d.devices })).then((d) => {
      const busy = (x) => x.self && x.self.job && (x.self.job.status === 'queued' || x.self.job.status === 'sent');
      const working = d.ok && d.data.devices.some(busy);
      const pending = d.ok && d.data.devices.some((x) => x.status === 'pending' || (x.ai || []).some((a) => a.status !== 'active'));
      this.deviceDelay = working ? 15000 : pending || !d.ok ? 30000 : 0;
      clearTimeout(this.timer);
      if (this.deviceDelay && this.state.tab === 0 && !document.hidden) {
        this.timer = setTimeout(() => this.reload(), this.deviceDelay);
      }
    });
  }
  renderVals() {
    /*PRE:acct,order,cards,ui*/
    const s = this.state || {};
    const live = !!this.props.live;
    const P = /*PRICES*/null;
    const usd = (c) => money(c / 100);
    const susd = (c) => (c < 0 ? '−' + usd(-c) : usd(c));
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const day = (iso) => { try { return new Intl.DateTimeFormat(L.lang, { dateStyle: 'long' }).format(new Date(iso)); } catch (e) { return iso || ''; } };
    const when = (iso) => { try { return new Intl.DateTimeFormat(L.lang, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(iso)); } catch (e) { return iso || ''; } };
    const approve = (method) => (quote) => window.confirm(fmt(L.confirm_payment, {
      amount: method === 'alipay' ? new Intl.NumberFormat(L.lang, { style: 'currency', currency: 'CNY' }).format(quote.total_cny / 100) : usd(quote.total)
    }));
    const checkoutError = (r) => r.data.error === 'price_changed' ? L.price_changed
      : r.uncertain ? L.billing_duplicate_unknown : err(r.data.error);
    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };
    const scale = (c, off) => Math.floor((c * Math.round(off * 100) + 50) / 100);
    const err = (code) => L['err_' + code] || L.err_generic;

    // Sample data for the design canvas and the static preview.
    const sample = {
      me: { email: 'name@example.com' },
      devices: [
        { id: 1, status: 'active', model: 'Mac Studio', chip: 'M5 Max', cpu: 18, gpu: 32, memory_gb: 36, storage_gb: 512,
          starts_at: '2026-11-02T10:00:00+08:00', ends_at: '2027-02-02T10:00:00+08:00', order_no: 'MB20261102007',
          ai: [{ provider: 'claude', tier: 2, brand: 'Claude', name: 'Max', guard: true, status: 'active' },
               { provider: 'gpt', tier: 2, brand: 'ChatGPT', name: 'Pro', split: true, official: 20000, guard: false, status: 'pending' }],
          access: { ip: '203.0.113.24', ssh_user: 'admin', ssh_password: 'sample-Pw-8f3K', uu_code: '832 541 907', uu_password: 'uu-7Qm2',
                    sunlogin_id: '1 284 556 790', sunlogin_code: 'k9x2mq' },
          self: { reboot: null, reset: null, online: true, job: null,
                  compensations: [{ kind: 'outage', hours: 2, minutes: 47, at: '2026-11-20T03:10:00+08:00' }] } },
        { id: 2, status: 'pending', model: 'Mac mini', chip: 'M6', cpu: 12, gpu: 12, memory_gb: 16, storage_gb: 256, ai: [],
          order_no: 'MB20261202001', deadline_at: '2026-12-05T09:14:00+08:00' }
      ],
      orders: [
        { no: 'MB20261202004', kind: 'new', model: 'Mac mini', chip: 'M4', memory_gb: 16, storage_gb: 256, months: 1, total: 9990, status: 'unpaid', pay_method: 'alipay' },
        { no: 'MB20261202001', kind: 'new', model: 'Mac mini', chip: 'M6', memory_gb: 16, storage_gb: 256, months: 1, total: 11900, status: 'preorder', pay_method: 'alipay' },
        { no: 'MB20261102007', kind: 'new', model: 'Mac Studio', chip: 'M5 Max', memory_gb: 36, storage_gb: 512, months: 3, total: 85215, status: 'delivered', pay_method: 'usdt' },
        { no: 'MB20261020003', kind: 'new', model: 'Mac mini', chip: 'M4', memory_gb: 16, storage_gb: 256, months: 1, total: 9990, status: 'cancelled', pay_method: 'alipay' }
      ],
      tickets: [
        { no: 'T20261203418027', status: 'answered', category: 'network', created_at: '2026-12-03T09:12:00+08:00', updated_at: '2026-12-03T10:05:00+08:00',
          device: { id: 1, model: 'Mac Studio', chip: 'M5 Max', memory_gb: 36, storage_gb: 512 },
          messages: [{ staff: false, body: L.sample_q1, at: '2026-12-03T09:12:00+08:00' }, { staff: true, body: L.sample_a1, at: '2026-12-03T10:05:00+08:00' }] },
        { no: 'T20261115220931', status: 'closed', category: 'ai', created_at: '2026-11-15T20:40:00+08:00', updated_at: '2026-11-16T11:02:00+08:00',
          device: { id: 1, model: 'Mac Studio', chip: 'M5 Max', memory_gb: 36, storage_gb: 512 },
          messages: [{ staff: false, body: L.sample_q2, at: '2026-11-15T20:40:00+08:00' }, { staff: true, body: L.sample_a2, at: '2026-11-16T11:02:00+08:00' }] }
      ]
    };
    sample.invoices = [{ no: 'MY-2026-000042', kind: 'order', order_no: 'MB20261102007' }, { no: 'MY-2026-000041', kind: 'topup', topup_no: 'TU20261101552100' }];
    sample.hooks = { webhooks: [{ id: 1, url: 'https://example.com/macyun/webhook', events: ['device.ready', 'device.expiring'], all_events: false, enabled: true,
                                  last_success_at: '2026-12-03T08:14:00+08:00', last_error: null, failures_in_a_row: 0 }],
                     events: ['order.paid', 'device.ready', 'device.renewed', 'device.expiring', 'device.expired', 'device.released', 'device.compensated',
                              'device.reset', 'order.refunded'], limit: 5 };
    sample.wallet = { balance: 26410, credit_limit: 50000, available: 76410, debt: 0, due_at: null, overdue: false, grace_days: 7,
                      topup_min: 1000, topup_max: 1000000, rate: '7.20', methods: ['alipay', 'usdt'] };
    sample.txns = [
      { id: 4, kind: 'charge', amount: -85215, balance_after: 26410, order_no: 'MB20261102007', created_at: '2026-11-02T10:00:00+08:00' },
      { id: 3, kind: 'topup', amount: 100000, balance_after: 111625, topup_no: 'TU20261101552100', created_at: '2026-11-01T21:30:00+08:00' },
      { id: 2, kind: 'adjust', amount: 1625, balance_after: 11625, note: L.sample_adjust, created_at: '2026-10-28T15:12:00+08:00' },
      { id: 1, kind: 'topup', amount: 10000, balance_after: 10000, topup_no: 'TU20261020118734', created_at: '2026-10-20T09:41:00+08:00' }
    ];
    sample.dev = { access: this.props.api || 'approved', open: true, max_keys: 5, application: null,
                   keys: [{ id: 1, name: L.sample_key, hint: 'mcy_live_7Kq2…x9Fz', scope: 'trade', allowed_ips: ['203.0.113.0/24'],
                            created_at: '2026-11-05T11:20:00+08:00', last_used_at: '2026-12-03T08:14:00+08:00', last_used_ip: '203.0.113.24' }] };
    const me = live ? s.me : sample.me;
    const devices = live ? s.devices : sample.devices;
    const orders = live ? s.orders : sample.orders;
    const tickets = live ? s.tickets : (s.tickets || sample.tickets);
    const tab = s.tab || 0;
    const failed = live && (s.loadErrors.me || this.tabFields(tab).some((field) => s.loadErrors[field]));
    const ready = !live || (!!me && this.tabFields(tab).every((field) => s[field] != null));
    const tabs = [L.tab1, L.tab2, L.tab_balance, L.tab_tickets, L.tab_api, L.tab3].map((name, i) => ({
      name, on: tab === i, line: tab === i ? '#1d1d1f' : 'transparent', ink: tab === i ? '#1d1d1f' : '#6e6e73', weight: tab === i ? 600 : 400,
      index: i, pick: () => this.pickTab(i)
    }));

    // Monthly price of a rented configuration, for renewals (same rules as the configurator and the server).
    const priceOf = (d) => {
      const m = P.mac.find((x) => x.model === d.model);
      const c = m && m.chips.find((x) => x.chip === d.chip);
      if (!c) return null;
      const vi = c.variants.findIndex((v) => v[0] === d.cpu && v[1] === d.gpu);
      const mem = c.memory.find((x) => x[0] === d.memory_gb && (!x[2] || x[2].indexOf(vi) >= 0));
      const ssd = c.storage.find((x) => x[0] === d.storage_gb);
      if (vi < 0 || !mem || !ssd) return null;
      let ai = 0;
      (d.ai || []).forEach((a) => { const t = (P.ai[a.provider] || [])[(a.tier || 0) - 1]; if (t) ai += t.price + (a.guard ? t.guard : 0); });
      return { machine: c.base + c.variants[vi][2] + mem[1] + ssd[1], ai };
    };
    const wallet = live ? s.wallet : sample.wallet;
    const payName = { alipay: L.pay_alipay, usdt: L.pay_usdt, balance: L.pay_balance, wxpay: L.pay_wechat };
    const pays = [{ key: 'alipay', title: L.pay_alipay }, { key: 'usdt', title: L.pay_usdt }]
      .filter((p) => !live || (wallet && (wallet.methods || []).includes(p.key)))
      .concat(wallet ? [{ key: 'balance', title: L.pay_balance, avail: wallet.available }] : []);
    const ring = (on) => (on ? '0 0 0 2px #0071e3 inset' : '0 0 0 1px #86868b inset');
    const copyText = (text, key) => {
      try { navigator.clipboard.writeText(text); } catch (e) {}
      this.setState({ copied: key });
      clearTimeout(this.copyTimer);
      this.copyTimer = setTimeout(() => this.setState({ copied: '' }), 1800);
    };
    const pill = {
      active: { pillBg: '#dff3e4', pillInk: '#0d5c26', pillDot: 'background: #1d7a36', pillText: L.st_running },
      pending: { pillBg: '#ffe9c7', pillInk: '#7a3d00', pillDot: 'border: 2px solid #7a3d00', pillText: L.st_preorder },
      expired: { pillBg: '#e8e8ed', pillInk: '#1d1d1f', pillDot: 'background: #86868b', pillText: L.st_expired }
    };

    // Restart / reset from this page, and the outage compensation the rental got.
    const selfVals = (d) => {
      const ss = d.self || {}, job = ss.job, sb = !!s.sbusy[d.id];
      const running = !!job && (job.status === 'queued' || job.status === 'sent');
      const managed = ss.reboot !== 'no_agent' && ss.reboot !== 'inactive';
      let text = L.self_idle, ink = '#6e6e73';
      if (!managed) text = L.self_unavailable;
      else if (running) { text = job.kind === 'reset' ? L.self_reset_running : L.self_reboot_running; ink = '#0058b0'; }
      else if (!ss.online) { text = L.self_offline; ink = '#b64400'; }
      else if (job && job.status === 'done') { text = fmt(job.kind === 'reset' ? L.self_done_reset : L.self_done_reboot, { time: when(job.at) }); ink = '#1d7a36'; }
      else if (job) { text = fmt(L.self_failed, { time: when(job.at) }); ink = '#b3261e'; }
      else if (ss.reboot === 'agent_old') text = L.self_old;
      const resetOpen = s.resetFor === d.id;
      const update = (dev) => this.setState({ devices: (s.devices || []).map((x) => (x.id === d.id ? dev : x)) });
      const mark = (patch) => this.setState({ sbusy: { ...s.sbusy, [d.id]: !!patch.busy }, serr: { ...s.serr, [d.id]: patch.err || '' }, ...(patch.close ? { resetFor: null } : {}) });
      return {
        hasSelf: d.status === 'active' && !!d.self, selfTitle: L.self_title, selfText: text, selfInk: ink,
        selfButtons: managed, canReset: managed && ss.reset !== 'agent_old', selfBusy: sb || running || !ss.online,
        rebootText: L.self_reboot, resetText: resetOpen ? L.self_reset_close : L.self_reset, resetOpen,
        resetWarn: L.reset_warn, resetGoText: sb ? L.submitting : L.reset_erase,
        selfErr: s.serr[d.id] || '', hasSelfErr: !!s.serr[d.id],
        comps: (ss.compensations || []).map((c) => ({ text: c.kind === 'outage' ? fmt(L.comp_line, { time: day(c.at), minutes: c.minutes, hours: c.hours })
                                                                              : fmt(L.comp_manual, { time: day(c.at), hours: c.hours }) })),
        reboot: () => {
          if (typeof confirm === 'function' && !confirm(L.reboot_confirm)) return;
          if (!live) return;
          mark({ busy: true });
          MacyunRT.api('POST', '/api/devices/' + d.id + '/reboot').then((r) => {
            mark({ busy: false, err: r.ok ? '' : err(r.data.error) });
            if (r.ok) { update(r.data); clearTimeout(this.timer); this.timer = setTimeout(() => this.reload(), 15000); }
          });
        },
        toggleReset: () => this.setState({ resetFor: resetOpen ? null : d.id, serr: { ...s.serr, [d.id]: '' } }),
        resetGo: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          const pw = (document.getElementById('reset-pw') || {}).value || '';
          if (!pw) { mark({ err: L.err_fill }); return; }
          if (!live) { mark({ close: true }); return; }
          mark({ busy: true });
          MacyunRT.api('POST', '/api/devices/' + d.id + '/reset', { password: pw }).then((r) => {
            if (!r.ok) { mark({ busy: false, err: err(r.data.error) }); return; }
            const n = document.getElementById('reset-pw'); if (n) n.value = '';
            mark({ busy: false, close: true });
            update(r.data);
            clearTimeout(this.timer); this.timer = setTimeout(() => this.reload(), 15000);
          });
        }
      };
    };
    const list = (devices || []).map((d) => {
      const a = d.access || {};
      const sshCmd = a.ssh_user && a.ip ? 'ssh ' + a.ssh_user + '@' + a.ip : '';
      const row = (field, label, value, secret) => {
        const k = d.id + ':' + field, shown = !secret || !!s.show[k];
        return { label, value: shown ? value : '••••••••', secret, toggleText: shown ? L.hide : L.show,
                 toggle: () => this.setState({ show: { ...s.show, [k]: !shown } }),
                 copyText: s.copied === k ? L.copied : L.copy, copy: () => copyText(value, k) };
      };
      const rows = d.status !== 'active' ? [] : [
        a.ip && row('ip', L.row_ip, a.ip, false),
        a.ssh_user && row('ssh_user', L.row_ssh_user, a.ssh_user, false),
        a.ssh_password && row('ssh_password', L.row_ssh_password, a.ssh_password, true),
        sshCmd && row('ssh', L.row_ssh, sshCmd, false),
        a.uu_code && row('uu_code', L.row_uu_code, a.uu_code, false),
        a.uu_password && row('uu_password', L.row_uu_password, a.uu_password, true),
        a.sunlogin_id && row('sunlogin_id', L.row_sun_id, a.sunlogin_id, false),
        a.sunlogin_code && row('sunlogin_code', L.row_sun_code, a.sunlogin_code, true)
      ].filter(Boolean);
      const aiName = (x) => {
        const full = x.split ? fmt(L.tier_full, { name: x.brand + ' ' + x.name, usd: num(x.official / 100) }) : x.brand + ' ' + x.name;
        return x.guard ? fmt(L.guard_name, { name: full }) : full;
      };
      const price = priceOf(d);
      const open = s.renew === d.id;
      const ti = Math.min(s.rterm || 0, P.terms.length - 1);
      const months = P.terms[ti][0];
      // The customer's own discount (if we gave one) comes off the rent and the AI subscriptions, like on the server.
      const mine = (me && me.discount) || null;
      const pctOf = (c, p) => Math.floor((c * p + 50) / 100);
      const termTotal = (m, off) => {
        const rent = scale(price.machine * m, off), ai = price.ai * m;
        return rent - (mine ? Math.min(pctOf(rent, mine.rent_pct || 0), rent) : 0) + ai - (mine ? pctOf(ai, mine.ai_pct || 0) : 0);
      };
      const total = price ? termTotal(months, P.terms[ti][1]) : 0;
      const payIdx = Math.max(0, pays.findIndex((p) => p.key === s.rpay));
      const note = d.status === 'pending' ? fmt(L.pending_note, { time: when(d.deadline_at) })
        : d.status === 'expired' ? fmt(L.expired_note, { date: day(d.ends_at) }) : '';
      return {
        name: d.model,
        spec: [cap(fmt(L.chip, { c: d.chip })), cap(fmt(L.mem, { n: d.memory_gb })), cap(fmt(L.ssd, { s: size(d.storage_gb) })), L.dc_tw].join(' · '),
        ...(pill[d.status] || pill.expired),
        active: d.status === 'active', pending: d.status === 'pending',
        rows,
        hasAi: (d.ai || []).length > 0,
        ai: (d.ai || []).map((x) => ({ name: aiName(x), status: x.status === 'active' ? L.ai_active : L.ai_pending, ink: x.status === 'active' ? '#1d7a36' : '#b64400' })),
        hasNote: !!note, note,
        dates: d.status === 'pending' ? fmt(L.order_line, { no: d.order_no }) : fmt(L.dates, { start: day(d.starts_at), end: day(d.ends_at) }),
        orderHref: 'Pay.dc.html?no=' + encodeURIComponent(d.order_no || ''),
        canRenew: (d.status === 'active' || d.status === 'expired') && !!price,
        renewBtn: open ? L.renew_close : L.renew,
        toggleRenew: () => {
          this.setState({ renew: open ? null : d.id, rerr: '' });
          if (live && !open && !wallet) this.reloadWallet();
        },
        renewOpen: open,
        canAuto: live && (d.status === 'active' || d.status === 'expired') && !!price,
        autoOn: !!d.auto_renew,
        autoText: d.auto_renew ? L.autorenew_off : L.autorenew_on,
        autoNote: L.autorenew_note,
        toggleAuto: () => {
          MacyunRT.api('POST', '/api/devices/' + d.id + '/auto-renew', { enabled: !d.auto_renew }).then((r) => {
            if (r.ok) this.setState({ devices: (s.devices || []).map((x) => (x.id === d.id ? r.data : x)) });
          });
        },
        ...selfVals(d),
        canReport: d.status !== 'released',
        report: () => { this.setState({ compose: true, tdev: d.id, terr: '', tinfo: '' }); this.pickTab(3); window.scrollTo(0, 0); },
        terms: P.terms.map((t, i) => ({
          title: termLabel[t[0]], sub: price ? usd(termTotal(t[0], t[1])) : '',
          on: ti === i, ring: ring(ti === i), pick: () => this.setState({ rterm: i })
        })),
        pays: pays.map((p, i) => ({ title: p.key === 'balance' ? p.title + ' · ' + usd(p.avail) : p.title, on: payIdx === i, ring: ring(payIdx === i),
                                    pick: () => this.setState({ rpay: p.key }) })),
        renewGoText: s.rbusy && open ? L.submitting : fmt(L.renew_go, { total: usd(total) }),
        renewNote: fmt(L.renew_note, { months: pl(L.months, months) }),
        renewBusy: !!s.rbusy || !pays.length,
        renewErr: open ? s.rerr || (s.loadErrors.wallet ? L.err_pay_unavailable : '') : '',
        hasRenewErr: open && !!(s.rerr || s.loadErrors.wallet),
        renewGo: () => {
          if (!live) { location.href = 'Pay.dc.html'; return; }
          if (s.rbusy || !pays[payIdx]) return;
          const pk = pays[payIdx].key;
          const path = '/api/devices/' + d.id + '/renew';
          this.setState({ rbusy: true, rerr: '' });
          MacyunRT.checkout(path, path + '/quote', { months, pay_method: pk, lang: L.lang }, { months }, me.id, approve(pk)).then((r) => {
            if (r.status === 401) { this.signIn(); return; }
            if (!r.ok) { this.setState({ rbusy: false, rerr: r.cancelled ? '' : checkoutError(r) }); return; }
            location.href = r.data.pay_url || ('Pay.dc.html?no=' + encodeURIComponent(r.data.no));
          });
        }
      };
    });

    const opill = {
      unpaid: { bg: '#e8e8ed', ink: '#1d1d1f', status: L.st_unpaid },
      cancelled: { bg: '#f5f5f7', ink: '#6e6e73', status: L.st_cancelled },
      preorder: { bg: '#ffe9c7', ink: '#7a3d00', status: L.st_preorder },
      delivered: { bg: '#dff3e4', ink: '#0d5c26', status: L.st_delivered },
      refunded: { bg: '#f5f5f7', ink: '#6e6e73', status: L.st_refunded }
    };
    const receipts = {};
    ((live ? s.invoices : sample.invoices) || []).forEach((i) => {
      if (i.order_no) receipts['o:' + i.order_no] = i.no;
      if (i.topup_no) receipts['t:' + i.topup_no] = i.no;
      if (i.card_order_no) receipts['c:' + i.card_order_no] = i.no;
    });
    const receiptHref = (no) => '/api/invoices/' + encodeURIComponent(no) + '?lang=' + encodeURIComponent(L.lang);
    const sampleCards = [{ no: 'CD20261205001742', status: 'delivered', product: 'Claude Pro', label: L.sample_m1, qty: 2, total: 4400 },
                         { no: 'CD20261203004417', status: 'preorder', product: 'Claude Max 5x', label: L.sample_m1, qty: 1, total: 10900 }];
    const cardRows = ((live ? s.cardOrders : sampleCards) || []).map((o) => {
      const view = 'CardOrder.dc.html?no=' + encodeURIComponent(o.no);
      const act = { unpaid: L.act_pay, preorder: L.act_progress, delivered: L.card_view_codes }[o.status] || L.act_view;
      return { no: o.no, item: o.product + ' · ' + o.label, qty: o.qty, amount: usd(o.total), ...(opill[o.status] || opill.unpaid), action: act, href: view,
               hasReceipt: !!receipts['c:' + o.no], receiptHref: receipts['c:' + o.no] ? receiptHref(receipts['c:' + o.no]) : '', receiptText: L.receipt };
    });
    const orderRows = (orders || []).map((o) => {
      const view = 'Pay.dc.html?no=' + encodeURIComponent(o.no);
      const act = {
        unpaid: [L.act_pay, view], preorder: [L.act_progress, view], delivered: [L.act_view, view], refunded: [L.act_view, view],
        cancelled: [L.act_reorder, o.model === 'Mac Studio' ? 'OrderStudio.dc.html' : 'Order.dc.html']
      }[o.status] || [L.act_view, view];
      return {
        no: o.no,
        spec: (o.kind === 'renew' ? L.renew_tag + ' · ' : '') + [o.model, o.chip, size(o.memory_gb), size(o.storage_gb)].join(' · '),
        term: termLabel[o.months] || pl(L.months, o.months),
        amount: usd(o.total),
        pay: o.status === 'unpaid' || o.status === 'cancelled' ? L.pay_none : payName[o.pay_method] || L.pay_alipay,
        ...(opill[o.status] || opill.unpaid), action: act[0], href: act[1],
        hasReceipt: !!receipts['o:' + o.no], receiptHref: receipts['o:' + o.no] ? receiptHref(receipts['o:' + o.no]) : '', receiptText: L.receipt
      };
    });

    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value : ''; };

    // Support tickets: new ones about a device or the account, the conversation with our staff, replies.
    const tcatKeys = ['connect', 'network', 'hardware', 'ai', 'billing', 'other'];
    const devLine = (x) => [cap(fmt(L.chip, { c: x.chip })), cap(fmt(L.mem, { n: x.memory_gb })), cap(fmt(L.ssd, { s: size(x.storage_gb) }))].join(' · ');
    const choosable = (devices || []).filter((d) => d.status !== 'released');
    const tdev = s.tdev === undefined || s.tdev === null ? (choosable[0] ? choosable[0].id : 0) : s.tdev;
    const tdevices = choosable.map((d) => ({ title: d.model, sub: devLine(d), on: tdev === d.id, ring: ring(tdev === d.id), pick: () => this.setState({ tdev: d.id }) }))
      .concat([{ title: L.no_device, sub: L.no_device_sub, on: tdev === 0, ring: ring(tdev === 0), pick: () => this.setState({ tdev: 0 }) }]);
    const tcats = tcatKeys.map((k) => ({ title: L['cat_' + k], on: s.tcat === k, ring: ring(s.tcat === k), pick: () => this.setState({ tcat: k, terr: '' }) }));
    const tpill = {
      open: { pillBg: '#e8f2fd', pillInk: '#0058b0', statusText: L.st_t_open },
      answered: { pillBg: '#dff3e4', pillInk: '#0d5c26', statusText: L.st_t_answered },
      closed: { pillBg: '#e8e8ed', pillInk: '#515154', statusText: L.st_t_closed }
    };
    const put = (t) => this.setState({ tickets: [t].concat((s.tickets || (live ? [] : sample.tickets)).filter((x) => x.no !== t.no)) });
    const ticketRows = (tickets || []).map((t) => {
      const open = !!s.topen[t.no], sending = s.tsend[t.no] || {}, rid = 'reply-' + t.no;
      const last = t.messages[t.messages.length - 1] || { body: '' };
      const short = last.body.length > 140 ? last.body.slice(0, 140) + '…' : last.body;
      const mark = (patch) => this.setState({ tsend: { ...s.tsend, [t.no]: { ...sending, ...patch } } });
      return {
        title: L['cat_' + t.category] + (t.device ? ' · ' + t.device.model : ''),
        meta: fmt(L.ticket_meta, { no: t.no, time: when(t.updated_at) }),
        ...(tpill[t.status] || tpill.open),
        preview: (last.staff ? L.who_staff : L.who_me) + L.colon + short,
        open, showPreview: !open, toggle: () => this.setState({ topen: { ...s.topen, [t.no]: !open } }), toggleText: open ? L.hide_thread : L.view_thread,
        messages: t.messages.map((m) => ({ who: m.staff ? L.who_staff : L.who_me, at: when(m.at), body: m.body, bg: m.staff ? '#fff' : '#e8e8ed' })),
        isClosed: t.status === 'closed', closedNote: L.closed_note, canClose: t.status !== 'closed', closeText: L.close_ticket,
        replyId: rid, replyLabel: L.reply_label, replyHint: L.reply_hint,
        busy: !!sending.busy, sendText: sending.busy ? L.submitting : L.reply_send, err: sending.err || '', hasErr: !!sending.err,
        send: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          const body = val(rid).trim();
          if (body.length < 5) { mark({ err: L.err_ticket_short }); return; }
          const done = (t2) => { const n = document.getElementById(rid); if (n) n.value = ''; mark({ busy: false, err: '' }); put(t2); };
          if (!live) { done({ ...t, status: 'open', updated_at: new Date().toISOString(), messages: t.messages.concat([{ staff: false, body, at: new Date().toISOString() }]) }); return; }
          mark({ busy: true, err: '' });
          MacyunRT.api('POST', '/api/tickets/' + encodeURIComponent(t.no) + '/reply', { body }).then((r) => {
            if (!r.ok) { mark({ busy: false, err: err(r.data.error) }); return; }
            done(r.data.ticket);
          });
        },
        close: () => {
          if (!live) { put({ ...t, status: 'closed' }); return; }
          MacyunRT.api('POST', '/api/tickets/' + encodeURIComponent(t.no) + '/close').then((r) => { if (r.ok) put(r.data.ticket); });
        }
      };
    });

    // Balance: what the account holds, the credit line, top-ups and the ledger.
    const txns = live ? s.txns : sample.txns;
    const wmin = wallet ? wallet.topup_min : 1000, wmax = wallet ? wallet.topup_max : 1000000;
    const amountKeys = [5000, 10000, 20000, 50000, 'custom'];
    const custom = s.wamt === 'custom';

    const tmethods = (wallet && wallet.methods) || ['alipay', 'usdt'];
    const tpayKeys = ['alipay', 'usdt'].filter((k) => !live || tmethods.indexOf(k) >= 0);
    const wpay = tpayKeys.indexOf(s.wpay) >= 0 ? s.wpay : tpayKeys[0];
    const wrate = wallet ? wallet.rate : '7.20';
    const kindName = { topup: L.k_topup, charge: L.k_charge, refund: L.k_refund, adjust: L.k_adjust };
    const debtDate = wallet && wallet.due_at ? day(wallet.due_at) : '';
    const winfoText = { paid: L.w_paid, waiting: L.checking_payment, cancelled: L.st_cancelled,
      stale: L.status_unavailable + ' ' + L.checking_payment, missing: L.status_unavailable }[s.winfo] || '';
    const walletVals = {
      wBalance: wallet ? susd(wallet.balance) : '', wBalInk: wallet && wallet.balance < 0 ? '#b3261e' : '#1d1d1f',
      wHasCredit: !!(wallet && wallet.credit_limit > 0), wCredit: wallet ? usd(wallet.credit_limit) : '', wAvail: wallet ? usd(wallet.available) : '',
      wNote: wallet && wallet.credit_limit > 0 ? fmt(L.w_note_credit, { days: wallet.grace_days }) : L.w_note_plain,
      wHasDebt: !!(wallet && wallet.debt > 0),
      wDebt: wallet && wallet.debt > 0 ? fmt(wallet.overdue ? L.w_overdue : L.w_debt, { amount: usd(wallet.debt), date: debtDate }) : '',
      wDebtInk: wallet && wallet.overdue ? '#b3261e' : '#b64400',
      hasWInfo: !!winfoText, wInfo: winfoText, wInfoInk: s.wok ? '#1d7a36' : '#6e6e73',
      amounts: amountKeys.map((k) => ({ title: k === 'custom' ? L.w_custom : usd(k), on: s.wamt === k, ring: ring(s.wamt === k), pick: () => this.setState({ wamt: k, werr: '' }) })),
      wCustom: custom,
      tpays: tpayKeys.map((k) => ({ title: k === 'alipay' ? L.pay_alipay : L.pay_usdt, sub: k === 'alipay' ? L.pay_alipay_sub : L.pay_usdt_sub,
                                    on: wpay === k, ring: ring(wpay === k), pick: () => this.setState({ wpay: k }) })),
      topupBusy: !!s.wbusy || !wpay,
      topupText: s.wbusy ? L.submitting : custom ? L.w_topup : fmt(L.w_topup_go, { amount: usd(s.wamt) }),
      topupNote: wpay === 'alipay' ? fmt(L.w_note_alipay, { rate: wrate }) : L.w_note_usdt,
      topupErr: s.werr || (!wpay ? L.err_pay_unavailable : ''), hasTopupErr: !!s.werr || !wpay,
      retryTopup: !!(live && this.topup && s.winfo && !s.wok), checkTopup: () => this.watchTopup(true),
      showDevTopup: !!s.wdev, devTopupText: L.w_dev,
      devTopup: () => MacyunRT.api('POST', '/api/dev/topups/' + encodeURIComponent(s.wdev) + '/pay').then(() => { this.setState({ wdev: '', winfo: 'paid', wok: true }); this.reloadWallet(); }),
      topupGo: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        if (s.wbusy || !wpay) return;
        const cents = custom ? Math.round(parseFloat(String(val('w-amount')).replace(/[^\d.]/g, '')) * 100) : s.wamt;
        if (!(cents >= wmin && cents <= wmax && cents % 100 === 0)) { this.setState({ werr: L.err_bad_amount }); return; }
        if (!live) { this.setState({ winfo: 'paid', wok: true }); return; }
        this.setState({ wbusy: true, werr: '' });
        const spec = { amount: cents, pay_method: wpay };
        MacyunRT.checkout('/api/wallet/topups', '/api/wallet/topups/quote', { ...spec, lang: L.lang }, spec, me.id, approve(wpay)).then((r) => {
          if (r.status === 401) { this.signIn(); return; }
          if (!r.ok) { this.setState({ wbusy: false, werr: r.cancelled ? '' : checkoutError(r) }); return; }
          if (r.data.pay_url) { location.href = r.data.pay_url; return; }
          if (r.data.status === 'paid') {
            this.setState({ wbusy: false, winfo: 'paid', wok: true });
            this.reloadWallet();
          } else if (r.data.status === 'cancelled') {
            this.setState({ wbusy: false, winfo: 'cancelled', wok: false });
          } else {
            this.setState({ wbusy: false, wdev: r.data.no });
          }
        });
      },
      txns: (txns || []).map((x) => ({
        at: when(x.created_at), kind: kindName[x.kind] || x.kind,
        detail: x.order_no ? fmt(L.t_order, { no: x.order_no }) : x.topup_no ? x.topup_no : (x.note || ''),
        amount: (x.amount > 0 ? '+' : '−') + usd(Math.abs(x.amount)), ink: x.amount > 0 ? '#1d7a36' : '#1d1d1f', after: susd(x.balance_after),
        hasReceipt: x.kind === 'topup' && !!receipts['t:' + x.topup_no], receiptHref: receipts['t:' + x.topup_no] ? receiptHref(receipts['t:' + x.topup_no]) : '',
        receiptText: L.receipt
      })),
      noTxns: !!txns && txns.length === 0, moreTxns: live && !!s.more, moreText: L.more,
      loadMore: () => {
        const last = (s.txns || [])[s.txns.length - 1];
        if (!last) return;
        MacyunRT.api('GET', '/api/wallet/txns?before=' + last.id).then((r) => { if (r.ok) this.setState({ txns: s.txns.concat(r.data.txns), more: r.data.more }); });
      }
    };

    // Webhooks (approved API customers): add an address, see whether deliveries arrive, test, switch on again, delete.
    const hk = live ? s.hooks : sample.hooks;
    const evNames = (hk && hk.events) || [];
    const chosen = s.whEv || [];
    const hookList = (hk && hk.webhooks) || [];
    const hookVals = {
      hooks: hookList.map((w) => ({
        url: w.url, events: w.all_events ? L.wh_all : w.events.join(L.list_sep),
        state: !w.enabled ? fmt(L.wh_off, { why: w.disabled_reason || '' })
          : (w.last_success_at ? fmt(L.wh_last_ok, { time: when(w.last_success_at) }) : L.wh_never) + (w.last_error ? L.list_sep + fmt(L.wh_fail, { error: w.last_error }) : ''),
        ink: !w.enabled ? '#b3261e' : w.failures_in_a_row ? '#b64400' : '#1d7a36',
        canEnable: !w.enabled, enableText: L.wh_enable, testText: L.wh_test, removeText: L.wh_delete,
        enable: () => live && MacyunRT.api('POST', '/api/webhooks/' + w.id + '/enable').then(() => this.reloadWallet()),
        test: () => {
          if (!live) { this.setState({ whInfo: L.wh_test_sent }); return; }
          MacyunRT.api('POST', '/api/webhooks/' + w.id + '/test').then((r) => {
            this.setState({ whInfo: r.ok ? L.wh_test_sent : '', hookErr: r.ok ? '' : err(r.data.error) });
            setTimeout(() => this.reloadWallet(), 8000);
          });
        },
        remove: () => {
          if (typeof confirm === 'function' && !confirm(L.wh_delete_confirm)) return;
          if (!live) return;
          MacyunRT.api('POST', '/api/webhooks/' + w.id + '/delete').then(() => this.reloadWallet());
        }
      })),
      hasWhInfo: !!s.whInfo, whInfo: s.whInfo,
      canAddHook: hookList.length < ((hk && hk.limit) || 5),
      hooksLeft: fmt(L.wh_left, { n: Math.max(0, ((hk && hk.limit) || 5) - hookList.length) }),
      whEvents: [{ title: L.wh_all, sub: L.wh_all_sub, on: chosen.length === 0, ring: ring(chosen.length === 0), pick: () => this.setState({ whEv: [] }) }]
        .concat(evNames.map((e) => {
          const on = chosen.indexOf(e) >= 0;
          return { title: e, sub: L['ev_' + e.replace('.', '_')] || '', on, ring: ring(on),
                   pick: () => this.setState({ whEv: on ? chosen.filter((x) => x !== e) : chosen.concat([e]) }) };
        })),
      hookBusy: !!s.hookBusy, hookBtn: s.hookBusy ? L.submitting : L.wh_add, hookErr: s.hookErr, hasHookErr: !!s.hookErr,
      addHook: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const url = val('w-url').trim();
        if (!/^https:\/\/[^\s]+$/.test(url)) { this.setState({ hookErr: L.err_webhook_https_only }); return; }
        if (!live) { this.setState({ newSecret: 'whsec_' + 'x'.repeat(32), hookErr: '' }); return; }
        this.setState({ hookBusy: true, hookErr: '', whInfo: '' });
        MacyunRT.api('POST', '/api/webhooks', { url, events: chosen, password: val('w-pw') }).then((r) => {
          if (!r.ok) { this.setState({ hookBusy: false, hookErr: err(r.data.error) }); return; }
          ['w-url', 'w-pw'].forEach((id) => { const n = document.getElementById(id); if (n) n.value = ''; });
          this.setState({ hookBusy: false, newSecret: r.data.secret, scopied: false, whEv: [] });
          this.reloadWallet();
        });
      },
      hasNewSecret: !!s.newSecret, newSecret: s.newSecret, whSecretTitle: L.wh_secret_title, whSecretNote: L.wh_secret_note,
      copySecretText: s.scopied ? L.copied : L.copy,
      copySecret: () => { try { navigator.clipboard.writeText(s.newSecret); } catch (e) {} this.setState({ scopied: true }); },
      doneSecret: () => this.setState({ newSecret: '', scopied: false })
    };

    // API access: apply, wait for review, then create and revoke keys.
    const dv = live ? s.dev : sample.dev;
    const acc = dv ? dv.access : 'none';
    const appl = dv && dv.application;
    const volKeys = ['1-5', '6-20', '21-100', '100+'];
    const keys = (dv && dv.keys) || [];
    const keyScopes = ['read', 'order', 'device', 'secret', 'hooks', 'trade'];
    const kscope = keyScopes.includes(s.kscope) ? s.kscope : 'read';
    const apiVals = {
      apiIntro: !!dv && (acc === 'none' || acc === 'rejected'),
      apiForm: !!dv && (acc === 'none' || acc === 'rejected') && dv.open,
      apiClosed: !!dv && (acc === 'none' || acc === 'rejected') && !dv.open,
      apiRejected: !!dv && acc === 'rejected',
      apiRejectedText: acc === 'rejected' ? L.api_rejected + (appl && appl.note ? ' ' + fmt(L.api_review_note, { note: appl.note }) : '') : '',
      apiPending: acc === 'pending', apiSuspended: acc === 'suspended', apiOn: acc === 'approved',
      volumes: volKeys.map((k, i) => ({ title: L['vol_' + i], on: s.avol === k, ring: ring(s.avol === k), pick: () => this.setState({ avol: k }) })),
      applyBusy: !!s.abusy, applyBtn: s.abusy ? L.submitting : L.api_apply, applyErr: s.aerr, hasApplyErr: !!s.aerr,
      applyApi: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const use = val('a-use').trim();
        if (use.length < 20) { this.setState({ aerr: L.err_use_case_short }); return; }
        if (!live) { this.setState({ aerr: '' }); return; }
        this.setState({ abusy: true, aerr: '' });
        MacyunRT.api('POST', '/api/developer/apply', { company: val('a-company'), website: val('a-site'), use_case: use, volume: s.avol,
                                                        contact: val('a-contact'), lang: L.lang }).then((r) => {
          this.setState({ abusy: false, aerr: r.ok ? '' : err(r.data.error), dev: r.ok ? r.data : s.dev });
        });
      },
      scopes: keyScopes.map((k) => ({ title: L['scope_' + k] || k, sub: L['scope_' + k + '_sub'] || '', on: kscope === k, ring: ring(kscope === k),
                                               pick: () => this.setState({ kscope: k, kerr: '' }) })),
      needPw: kscope !== 'read',
      keys: keys.map((k) => ({
        name: k.name, hint: k.hint, scope: L['scope_' + k.scope] || k.scope, pillBg: k.scope === 'trade' ? '#ffe9c7' : '#e8f2fd', pillInk: k.scope === 'trade' ? '#7a3d00' : '#0058b0',
        meta: fmt(L.key_meta, { created: day(k.created_at), used: k.last_used_at ? fmt(L.key_used, { time: when(k.last_used_at), ip: k.last_used_ip || '' }) : L.key_unused }),
        ips: k.allowed_ips && k.allowed_ips.length ? fmt(L.key_ips, { ips: k.allowed_ips.join(L.list_sep) }) : L.key_any_ip,
        revokeText: L.key_revoke,
        revoke: () => {
          if (typeof confirm === 'function' && !confirm(L.key_revoke_confirm)) return;
          if (!live) return;
          MacyunRT.api('POST', '/api/developer/keys/' + k.id + '/revoke').then(() => this.reloadWallet());
        }
      })),
      noKeys: acc === 'approved' && keys.length === 0,
      keysLeft: dv ? fmt(L.keys_left, { n: Math.max(0, (dv.max_keys || 5) - keys.length) }) : '',
      keyBusy: !!s.kbusy, keyBtn: s.kbusy ? L.submitting : L.key_create, keyErr: s.kerr, hasKeyErr: !!s.kerr,
      makeKey: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const name = val('k-name').trim();
        if (!name) { this.setState({ kerr: L.err_key_name }); return; }
        if (!live) { this.setState({ newKey: 'mcy_live_' + 'x'.repeat(40), kerr: '' }); return; }
        this.setState({ kbusy: true, kerr: '' });
        MacyunRT.api('POST', '/api/developer/keys', { name, scope: kscope, allowed_ips: val('k-ips'), password: kscope !== 'read' ? val('k-pw') : '' }).then((r) => {
          if (!r.ok) { this.setState({ kbusy: false, kerr: err(r.data.error) }); return; }
          ['k-name', 'k-ips', 'k-pw'].forEach((id) => { const n = document.getElementById(id); if (n) n.value = ''; });
          this.setState({ kbusy: false, newKey: r.data.key, kcopied: false });
          this.reloadWallet();
        });
      },
      ...hookVals,
      hasNewKey: !!s.newKey, newKey: s.newKey,
      copyKeyText: s.kcopied ? L.copied : L.copy,
      copyKey: () => { try { navigator.clipboard.writeText(s.newKey); } catch (e) {} this.setState({ kcopied: true }); },
      doneKeyText: L.key_done, doneKey: () => this.setState({ newKey: '', kcopied: false })
    };
    return {
      ...walletVals, ...apiVals,
      loading: !ready && !failed, loadingText: L.loading, ready, showTabs: !!me, loadFailed: !!failed,
      loadError: L.status_unavailable, retryText: L.retry, retry: () => me ? this.loadTab(tab) : this.loadAccount(),
      email: me ? me.email : '',
      tabs, showMac: tab === 0, showOrders: tab === 1, showWallet: tab === 2, showTickets: tab === 3, showApi: tab === 4, showSettings: tab === 5,
      tickets: ticketRows, noTickets: ready && ticketRows.length === 0 && !s.compose,
      composeOpen: !!s.compose, composeText: s.compose ? L.cancel : L.new_ticket, composeClass: s.compose ? 'btn2' : 'btn',
      toggleCompose: () => this.setState({ compose: !s.compose, terr: '', tinfo: '' }),
      tdevices, tcats,
      ticketBusy: !!s.tbusy, sendTicketText: s.tbusy ? L.submitting : L.ticket_send,
      ticketErr: s.terr, hasTicketErr: !!s.terr, ticketInfo: s.tinfo, hasTicketInfo: !!s.tinfo,
      sendTicket: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const body = val('t-body').trim();
        if (!s.tcat) { this.setState({ terr: L.err_ticket_cat }); return; }
        if (body.length < 5) { this.setState({ terr: L.err_ticket_short }); return; }
        const done = (t) => {
          const n = document.getElementById('t-body'); if (n) n.value = '';
          this.setState({ compose: false, tbusy: false, terr: '', tcat: '', tinfo: L.ticket_sent, topen: { ...s.topen, [t.no]: true } });
          put(t);
        };
        const dev = choosable.find((d) => d.id === tdev);
        if (!live) {
          done({ no: 'T' + Date.now(), status: 'open', category: s.tcat, updated_at: new Date().toISOString(), device: dev || null,
                 messages: [{ staff: false, body, at: new Date().toISOString() }] });
          return;
        }
        this.setState({ tbusy: true, terr: '' });
        MacyunRT.api('POST', '/api/tickets', { category: s.tcat, body, device_id: dev ? dev.id : null, lang: L.lang }).then((r) => {
          if (!r.ok) { this.setState({ tbusy: false, terr: err(r.data.error) }); return; }
          done(r.data.ticket);
        });
      },
      devices: list, noDevices: ready && list.length === 0,
      orders: orderRows, noOrders: ready && orderRows.length === 0,
      cardOrders: cardRows, hasCardOrders: cardRows.length > 0, noCardOrders: ready && (!live || s.cardOrders !== null) && cardRows.length === 0,
      logout: () => {
        if (!live) { location.href = 'Login.dc.html'; return; }
        MacyunRT.api('POST', '/api/auth/logout').then(() => {
          if (window.MacyunNav) window.MacyunNav.signedOut();
          location.href = 'Login.dc.html';
        });
      },
      billBusy: !!s.billBusy, billMsg: s.billMsg, hasBillMsg: !!s.billMsg, billInk: s.billOk ? '#1d7a36' : '#b3261e',
      saveBill: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const billing = { name: val('bill-name'), company: val('bill-company'), tax_id: val('bill-tax'), address: val('bill-addr') };
        if (!live) { this.setState({ billMsg: L.bill_saved, billOk: true }); return; }
        this.setState({ billBusy: true, billMsg: '' });
        MacyunRT.api('PATCH', '/api/me', { billing }).then((r) => {
          this.setState({ billBusy: false, billOk: r.ok, billMsg: r.ok ? L.bill_saved : err(r.data.error), me: r.ok ? r.data : s.me });
        });
      },
      pwBusy: !!s.pwBusy, pwMsg: s.pwMsg, hasPwMsg: !!s.pwMsg, pwInk: s.pwOk ? '#1d7a36' : '#b3261e',
      savePw: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const old = val('acc-old'), nw = val('acc-new');
        if (!old || !nw) { this.setState({ pwMsg: L.err_fill, pwOk: false }); return; }
        if (!live) { this.setState({ pwMsg: L.pw_saved, pwOk: true }); return; }
        this.setState({ pwBusy: true, pwMsg: '' });
        MacyunRT.api('POST', '/api/me/password', { old, new: nw }).then((r) => {
          if (r.ok) { ['acc-old', 'acc-new'].forEach((id) => { const n = document.getElementById(id); if (n) n.value = ''; }); }
          this.setState({ pwBusy: false, pwOk: r.ok, pwMsg: r.ok ? L.pw_saved : err(r.data.error) });
        });
      }
    };
  }
}
