class Component extends DCLogic {
  state = { prod: null, chip: null, variant: 0, mem: 0, ssd: 0, term: 0, pay: 'alipay', ai: {}, guard: {},
            stock: null, rate: null, methods: null, me: null, wallet: null, configErr: false, promo: null, promoErr: '', promoBusy: false, busy: false, err: '' };
  // On the live site: stock, exchange rate, payment methods and the signed-in user come from the back end.
  // A configuration saved before a sign-in redirect is restored here.
  didMount() {
    if (!this.props.live) return;
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem('mb_cfg') || 'null'); sessionStorage.removeItem('mb_cfg'); } catch (e) {}
    if (saved && saved.path === location.pathname) {
      this.setState(saved.state);
      ['im', 'memo', 'promo', 'gmail'].forEach((id) => { const n = document.getElementById(id); if (n && saved[id]) n.value = saved[id]; });
      const agree = document.getElementById('agree');
      if (agree) agree.checked = !!saved.agree;
      if (saved.promoCode) this.applyCode(saved.promoCode);
    }
    this.loadOptions();
  }
  loadOptions() {
    if (this.loadingOptions) return;
    this.loadingOptions = true;
    const api = MacyunRT.api;
    api('GET', '/api/stock').then((r) => { if (r.ok) this.setState({ stock: r.data.in_stock }); });
    Promise.all([api('GET', '/api/config'), api('GET', '/api/me')]).then(([cf, me]) => {
      this.loadingOptions = false;
      this.setState({ rate: cf.ok ? cf.data.rate : null, methods: cf.ok ? cf.data.methods : null,
                      me: me.ok ? me.data : me.status === 401 ? false : null, configErr: !cf.ok || (!me.ok && me.status !== 401) });
      if (me.ok) api('GET', '/api/wallet').then((w) => {
        this.setState(w.ok ? { wallet: w.data } : { configErr: true });
      });
      if (me.status === 401) MacyunRT.captchaWarm();
    });
  }
  body() { return this.cur || {}; }
  applyCode(code) {
    code = String(code || '').trim();
    if (!code) { this.setState({ promo: null, promoErr: '' }); return; }
    if (!this.props.live) { this.setState({ promo: { code: code.toUpperCase(), kind: 'percent', value: 10 }, promoErr: '' }); return; }
    this.setState({ promoBusy: true, promoErr: '' });
    MacyunRT.api('POST', '/api/quote', { ...this.body(), code }).then((r) => {
      if (!r.ok) this.setState({ promoBusy: false, promo: null, promoErr: this.err(r.data.error) });
      else if (r.data.code_error) this.setState({ promoBusy: false, promo: null, promoErr: this.promoText(r.data.code_error) });
      else this.setState({ promoBusy: false, promo: r.data.promo, promoErr: '' });
    });
  }
  renderVals() {
    /*PRE:order,acct,ui*/
    const s = this.state || {};
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const C = (c) => cap(fmt(L.chip, { c }));
    // Prices come from tools/prices.json, in US cents per month. A machine rents for its Apple US price / 10;
    // an option costs its Apple upgrade price / 10. AI subscriptions are added at the provider's own monthly price.
    const P = /*PRICES*/null;
    const usd = (c) => money(c / 100);
    const blurbs = { 'Mac mini': L.blurb_mini, 'Mac Studio': L.blurb_studio };
    const catalog = P.mac.map((m) => ({ name: m.model, blurb: blurbs[m.model], first: m.first, chips: m.chips.map((c) => ({
      name: C(c.chip),
      base: c.base,
      variants: c.variants.map((v) => ({ cpu: v[0], gpu: v[1], add: v[2] })),
      mem: c.memory.map((x) => ({ gb: x[0], add: x[1], only: x[2] })),
      ssd: c.storage.map((x) => ({ gb: x[0], add: x[1] }))
    })) }));
    // An AI tier: official is the provider's price, add our monthly price, guard the extra charge for ban protection.
    const tier = (t) => ({
      name: t.split ? fmt(L.tier, { name: t.name, usd: num(t.official / 100) }) : t.name,
      full: t.split ? fmt(L.tier_full, { name: t.brand + ' ' + t.name, usd: num(t.official / 100) }) : t.brand + ' ' + t.name,
      official: t.official, add: t.price, guard: t.guard
    });
    // The providers in the price list the page was built with: it has a block for each of them.
    const AI_PROPS = { gpt: ['aiGpt', 'gGpt'], claude: ['aiClaude', 'gClaude'], gemini: ['aiGemini', 'gGemini'] };
    const aiKeys = /*AI_KEYS*/null ?? Object.keys(P.ai);
    const aiData = aiKeys.filter((key) => P.ai[key]).map((key) => ({ key, tiers: P.ai[key].map(tier) }));
    const termLabel = { 1: L.term1, 3: L.term3, 6: L.term6, 12: L.term12 };
    const termData = P.terms.map((t) => ({
      label: termLabel[t[0]],
      months: t[0],
      off: t[1],
      tag: t[1] < 1 ? fmt(L.off, { p: Math.round((1 - t[1]) * 100), z: String(Math.round(t[1] * 100)).replace(/0$/, '') }) : ''
    }));
    const live = !!this.props.live;
    this.err = (code) => L['err_' + code] || L.err_generic;
    this.promoText = (code) => L['promo_' + code] || L.promo_invalid;
    // Alipay and crypto (USDT) through the gateways; the account balance once signed in (it can include a credit line).
    const wallet = live ? s.wallet : { available: 76410 };
    const payData = [
      { key: 'alipay', title: L.pay_alipay, sub: L.pay_alipay_sub },
      { key: 'usdt', title: L.pay_usdt, sub: L.pay_usdt_sub }
    ].filter((p) => !live || (Array.isArray(s.methods) && s.methods.includes(p.key)))
      .concat(wallet ? [{ key: 'balance', title: L.pay_balance, sub: fmt(L.pay_balance_sub, { n: usd(wallet.available) }) }] : []);
    const at = (list, i) => (i >= 0 && i < list.length ? i : 0);
    const ok = (m, v) => !m.only || m.only.indexOf(v) >= 0;
    const firstMem = (c, v) => Math.max(0, c.mem.findIndex((m) => ok(m, v)));
    const cores = (v) => fmt(L.cpu, { n: v.cpu });
    const gfx = (v) => fmt(L.gpu, { n: v.gpu });
    const memName = (m) => fmt(L.mem, { n: m.gb });
    const ssdName = (d) => fmt(L.ssd, { s: size(d.gb) });
    const months = (n) => pl(L.months, n);

    const startIdx = Math.max(0, catalog.findIndex((p) => p.name === (this.props.start ?? 'Mac mini')));
    const prodIdx = s.prod == null ? startIdx : at(catalog, s.prod);
    const prod = catalog[prodIdx];
    const chipIdx = s.chip == null ? prod.first : at(prod.chips, s.chip);
    const chip = prod.chips[chipIdx];
    const varIdx = at(chip.variants, s.variant);
    const variant = chip.variants[varIdx];
    let memIdx = at(chip.mem, s.mem);
    if (!ok(chip.mem[memIdx], varIdx)) memIdx = firstMem(chip, varIdx);
    const mem = chip.mem[memIdx];
    const ssdIdx = at(chip.ssd, s.ssd);
    const ssd = chip.ssd[ssdIdx];
    const termIdx = at(termData, s.term);
    const term = termData[termIdx];
    const payIdx = Math.max(0, payData.findIndex((p) => p.key === s.pay));
    const payment = payData[payIdx];

    // AI subscriptions: 0 means none for that provider, 1 and up is the tier.
    const picked = s.ai || {};
    const aiSel = aiData.map((p) => { const i = picked[p.key] || 0; return i > 0 && i <= p.tiers.length ? p.tiers[i - 1] : null; });
    // Ban protection is chosen per provider and only counts while a tier of that provider is selected.
    const guarded = s.guard || {};
    const isGuarded = (n) => !!(aiSel[n] && guarded[aiData[n].key]);
    const aiMonthly = aiSel.reduce((sum, t, n) => sum + (t ? t.add + (isGuarded(n) ? t.guard : 0) : 0), 0);
    const aiNames = aiSel.map((t, n) => (t ? (isGuarded(n) ? fmt(L.guard_name, { name: t.full }) : t.full) : null)).filter(Boolean);

    // Long-term discount in whole cents, rounded half up with integer arithmetic (the server does the same).
    const scale = (c, off) => Math.floor((c * Math.round(off * 100) + 50) / 100);
    const machine = chip.base + variant.add + mem.add + ssd.add;
    const full = machine * term.months;
    const rent = scale(full, term.off);
    const rawChip = P.mac[prodIdx].chips[chipIdx].chip;

    // Discount code: it only ever reduces the machine rent, never AI subscriptions or ban protection.
    const promo = s.promo;
    const promoFits = !!promo && (!promo.model || promo.model === prod.name) && term.months >= (promo.min_months || 1);
    const codeCut = !promoFits ? 0 : promo.kind === 'percent' ? Math.floor((rent * promo.value + 50) / 100) : Math.min(promo.value, rent);
    // The customer's own discount (set by us): it does not add to a code; whichever takes more off the rent applies.
    const mine = (s.me && s.me.discount) || null;
    const pctOf = (c, p) => Math.floor((c * p + 50) / 100);
    const userCut = mine && mine.rent_pct ? Math.min(pctOf(rent, mine.rent_pct), rent) : 0;
    const byCode = codeCut > 0 && codeCut >= userCut;
    const discount = byCode ? codeCut : userCut;
    const aiDiscount = mine && mine.ai_pct ? pctOf(aiMonthly * term.months, mine.ai_pct) : 0;
    const total = rent - discount + aiMonthly * term.months - aiDiscount;
    const promoNote = promo && !promoFits ? this.promoText(promo.model && promo.model !== prod.name ? 'wrong_model' : 'min_months') : s.promoErr;

    // Stock: a configuration in stock is delivered the moment the payment arrives; anything else is a pre-order.
    const key = [prod.name, rawChip, variant.cpu, variant.gpu, mem.gb, ssd.gb].join('|');
    const stockState = live ? (s.stock ? (s.stock.indexOf(key) >= 0 ? 'in' : 'pre') : 'unknown') : (this.props.stock || 'in');
    const stockText = { in: L.stock_in, pre: L.stock_pre, unknown: L.stock_unknown }[stockState];
    const stockInk = { in: '#1d7a36', pre: '#b64400', unknown: '#6e6e73' }[stockState];

    // Amount actually charged in CNY at the rate set in the back office (fen, half up, integer arithmetic like the server).
    const rate = live ? s.rate : '7.20';
    const cnyText = (fen) => fmt(L.cny, { n: (() => { const w = String(Math.floor(fen / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep); return w + L.dec + String(fen % 100).padStart(2, '0'); })() });
    const fen = rate ? Math.floor((total * Math.round(parseFloat(rate) * 10000) + 5000) / 10000) : null;
    const aiPick = {};
    aiSel.forEach((t, n) => { if (t) aiPick[aiData[n].key] = { tier: aiData[n].tiers.indexOf(t) + 1, guard: isGuarded(n) }; });
    this.cur = { model: prod.name, chip: rawChip, cpu: variant.cpu, gpu: variant.gpu, memory_gb: mem.gb, storage_gb: ssd.gb, months: term.months, ai: aiPick };
    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value : ''; };
    const toLogin = () => {
      try {
        const a = document.getElementById('agree');
        sessionStorage.setItem('mb_cfg', JSON.stringify({ path: location.pathname, agree: !!(a && a.checked), im: val('im'), memo: val('memo'), promo: val('promo'), gmail: val('gmail'),
          promoCode: promo ? promo.code : '', state: { prod: prodIdx, chip: chipIdx, variant: varIdx, mem: memIdx, ssd: ssdIdx, term: termIdx, pay: payment ? payment.key : s.pay, ai: picked, guard: guarded } }));
      } catch (e) {}
      location.href = 'Login.dc.html?next=' + encodeURIComponent(location.pathname);
    };
    const failed = (r) => {
      const e = r.data.error || '';
      if (e === 'signed_in') { location.reload(); return; }
      const message = e === 'price_changed' ? L.price_changed : r.uncertain ? L.billing_duplicate_unknown
        : e.startsWith('discount_') ? this.promoText(e.slice(9))
        : e === 'too_many_unpaid' && s.me === false ? L.err_guest_unpaid : this.err(e);
      this.setState({ busy: false, err: message });
    };
    // Signed out: buy without an account. The order goes to the email given; signing up with it later shows the Mac.
    const guestBuy = () => {
      const email = val('gmail').trim();
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(email)) {
        this.setState({ err: L.err_bad_email });
        const n = document.getElementById('gmail'); if (n) n.focus();
        return;
      }
      this.setState({ busy: true, err: '' });
      MacyunRT.captcha('guest').then((captcha) => MacyunRT.api('POST', '/api/guest/orders', { ...this.cur, code: promoFits ? promo.code : '', pay_method: payment.key,
                                                                                         contact: val('im'), note: val('memo'), lang: L.lang, email, captcha,
                                                                                         max_total: total, expected_total_cny: payment.key === 'alipay' ? fen : null })).then((r) => {
        if (!r.ok) { failed(r); return; }
        MacyunRT.guestSave(r.data.no, r.data.token);
        location.href = r.data.pay_url || ('GuestOrder.dc.html?no=' + encodeURIComponent(r.data.no));
      });
    };
    const submit = () => {
      if (s.busy || !payment) return;
      const agree = document.getElementById('agree');
      if (!agree || !agree.checked) { this.setState({ err: L.err_agree }); return; }
      if (s.me === false) { guestBuy(); return; }
      if (!s.me) return;
      const quoteSpec = { ...this.cur, code: promoFits ? promo.code : '' };
      const request = { ...quoteSpec, pay_method: payment.key, contact: val('im'), note: val('memo'), lang: L.lang };
      this.setState({ busy: true, err: '' });
      const approve = (quote) => window.confirm(fmt(L.confirm_payment, {
        amount: payment.key === 'alipay' ? cnyText(quote.total_cny) : usd(quote.total)
      }));
      MacyunRT.checkout('/api/orders', '/api/quote', request, quoteSpec, s.me.id, approve).then((r) => {
        if (r.cancelled) { this.setState({ busy: false }); return; }
        if (r.status === 401) { toLogin(); return; }
        if (!r.ok) { failed(r); return; }
        location.href = r.data.pay_url || ('Pay.dc.html?no=' + encodeURIComponent(r.data.no));
      });
    };

    const ring = (on, off) => (on ? '0 0 0 2px #0071e3 inset' : off ? '0 0 0 1px #d2d2d7 inset' : '0 0 0 1px #86868b inset');
    const delta = (d) => (d === 0 ? '' : fmt(d > 0 ? L.delta_plus : L.delta_minus, { p: usd(Math.abs(d)) }));
    const from = (n) => fmt(L.from, { p: usd(n) });
    const mk = (o) => ({ sub: '', price: '', off: false, ...o, hasSub: !!o.sub, ring: ring(o.on, o.off), ink: o.off ? '#86868b' : '#1d1d1f', subInk: o.off ? '#86868b' : '#6e6e73' });
    const keep = { prod: prodIdx, chip: chipIdx };
    const aiList = (n) => {
      const p = aiData[n];
      const cur = aiSel[n];
      const sel = cur ? p.tiers.indexOf(cur) + 1 : 0;
      const set = (i) => () => this.setState({ ai: { ...picked, [p.key]: i } });
      return [mk({ title: L.none, sub: L.none_sub, price: delta(0 - (cur ? cur.add : 0)), on: sel === 0, pick: set(0) })].concat(
        p.tiers.map((t, i) => mk({ title: t.name, sub: fmt(L.official, { p: usd(t.official) }), price: delta(t.add - (cur ? cur.add : 0)), on: sel === i + 1, pick: set(i + 1) })));
    };
    const guardOf = (n) => {
      const t = aiSel[n], key = aiData[n].key, on = isGuarded(n);
      return {
        show: !!t, on, title: L.guard_title, sub: L.guard_sub,
        price: t ? fmt(L.delta_plus, { p: usd(t.guard) }) : '',
        ring: on ? '0 0 0 2px #0071e3 inset' : '0 0 0 1px #86868b inset',
        box: on ? 'none' : '0 0 0 1.5px #86868b inset', fill: on ? '#0071e3' : '#fff', mark: on ? '✓' : '',
        pick: () => this.setState({ guard: { ...guarded, [key]: !on } })
      };
    };
    const parts = { chip: chip.name, cpu: cores(variant), gpu: gfx(variant), mem: memName(mem), ssd: ssdName(ssd) };

    return {
      hasVariants: chip.variants.length > 1,
      products: catalog.map((p, i) => mk({
        title: p.name,
        sub: p.blurb,
        price: from(Math.min(...p.chips.map((c) => c.base))),
        on: prodIdx === i,
        pick: () => this.setState({ prod: i, chip: p.first, variant: 0, mem: 0, ssd: 0 })
      })),
      chips: prod.chips.map((c, i) => mk({
        title: c.name,
        sub: fmt(c.variants.length > 1 ? L.chip_sub_from : L.chip_sub, { cpu: cores(c.variants[0]), gpu: gfx(c.variants[0]) }),
        price: from(c.base),
        on: chipIdx === i,
        pick: () => this.setState({ prod: prodIdx, chip: i, variant: 0, mem: 0, ssd: 0 })
      })),
      variants: chip.variants.map((v, i) => mk({
        title: cap(fmt(L.variant, { cpu: cores(v), gpu: gfx(v) })),
        price: delta(v.add - variant.add),
        on: varIdx === i,
        pick: () => this.setState({ ...keep, variant: i, mem: ok(mem, i) ? memIdx : firstMem(chip, i) })
      })),
      mems: chip.mem.map((m, i) => {
        const off = !ok(m, varIdx);
        return mk({
          title: cap(memName(m)),
          sub: off ? fmt(L.needs, { gpu: gfx(chip.variants[m.only[0]]) }) : '',
          price: off ? '' : delta(m.add - mem.add),
          on: memIdx === i,
          off,
          pick: () => this.setState({ ...keep, mem: i })
        });
      }),
      ssds: chip.ssd.map((d, i) => mk({
        title: cap(ssdName(d)),
        price: delta(d.add - ssd.add),
        on: ssdIdx === i,
        pick: () => this.setState({ ...keep, ssd: i })
      })),
      // aiClaude / gClaude and so on: the tiers and the ban protection of each provider on sale
      ...Object.fromEntries(aiData.flatMap((p, n) => [[AI_PROPS[p.key][0], aiList(n)], [AI_PROPS[p.key][1], guardOf(n)]])),
      terms: termData.map((t, i) => mk({
        title: t.label,
        sub: t.tag ? fmt(L.term_sub, { months: months(t.months), tag: t.tag }) : months(t.months),
        price: fmt(L.per_month_eq, { p: usd(scale(machine, t.off)) }),
        on: termIdx === i,
        pick: () => this.setState({ term: i })
      })),
      pays: payData.map((p, i) => mk({ ...p, on: payIdx === i, pick: () => this.setState({ pay: p.key }) })),
      live, sample: !live,
      stockText, stockInk,
      notify: live && s.me ? fmt(L.notify_to, { email: s.me.email }) : L.notify_account,
      guestMode: live && s.me === false, memberMode: !(live && s.me === false),
      promoOn: !!promo && promoFits,
      promoApplied: fmt(L.promo_applied, { code: promo ? promo.code : '' }),
      promoRemove: L.promo_remove,
      promoNote, hasPromoNote: !!promoNote,
      promoBtn: s.promoBusy ? L.promo_checking : L.promo_apply,
      applyPromo: () => this.applyCode(val('promo')),
      removePromo: () => { const n = document.getElementById('promo'); if (n) n.value = ''; this.setState({ promo: null, promoErr: '' }); },
      submit, busy: !!s.busy, err: s.err, hasErr: !!s.err,
      agreed: () => { if (s.err === L.err_agree) this.setState({ err: '' }); },
      submitText: s.busy ? L.submitting : L.submit,
      submitDisabled: !!(s.busy || !payment || s.me === null),
      paymentNotice: !payment && live ? (s.methods === null && !s.configErr ? L.loading : L.err_pay_unavailable) : '',
      retryOptions: !!s.configErr, retry: () => this.loadOptions(), retryText: L.retry,
      sum: {
        product: prod.name,
        chip: cap(chip.name),
        cores: cap(fmt(L.chip_sub, parts)),
        mem: cap(parts.mem),
        ssd: cap(parts.ssd),
        short: cap(fmt(L.short, parts)),
        line: cap(fmt(L.line, parts)),
        hasAi: aiNames.length > 0,
        ai: aiNames.join(L.list_sep),
        aiMonthly: usd(aiMonthly),
        machine: usd(machine),
        monthly: usd(machine + aiMonthly),
        months: term.months,
        term: fmt(L.term_line, { label: term.label, months: months(term.months) }),
        hasSave: full > rent,
        save: usd(full - rent),
        hasDiscount: discount > 0,
        discount: usd(discount),
        promoLabel: byCode ? fmt(L.promo_row, { code: promo ? promo.code : '' }) : L.member_row,
        hasAiDiscount: aiDiscount > 0,
        aiDiscount: usd(aiDiscount),
        aiDiscountLabel: L.member_ai_row,
        total: usd(total),
        pay: payment ? payment.title : '',
        payLine: !payment ? '' : payment.key === 'usdt' ? fmt(L.pay_usdt_line, { usd: usd(total) })
          : payment.key === 'balance' ? fmt(L.pay_balance_line, { usd: usd(total) })
          : fen != null ? fmt(L.pay_cny, { method: payment.title, cny: cnyText(fen), rate }) : fmt(L.pay_via, { method: payment.title }),
        delivery: stockText
      }
    };
  }
}
