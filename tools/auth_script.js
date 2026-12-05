class Component extends DCLogic {
  state = { show: false, mode: null, busy: false, err: '', info: '', wait: 0, otp: false };
  didMount() {
    if (!this.props.live) return;
    MacyunRT.captchaWarm();                    // the bot check (if on) is ready before the first click
    // Coming from an order bought without an account: the form starts with the address the order was placed with.
    try {
      const e = sessionStorage.getItem('mb_email');
      if (e) ['login-email', 'reg-email'].forEach((id) => { const n = document.getElementById(id); if (n && !n.value) n.value = e; });
    } catch (e) {}
  }
  renderVals() {
    /*PRE:acct*/
    const kind = /*KIND*/;
    const s = this.state || {};
    const live = !!this.props.live;
    const mode = s.mode || this.props.mode || 'login';
    const val = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return n ? n.value.trim() : ''; };
    const checked = (id) => { const n = typeof document !== 'undefined' && document.getElementById(id); return !!(n && n.checked); };
    const err = (code) => L['err_' + code] || L.err_generic;
    const okMail = (e) => /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(e);
    const okPw = (p) => p.length >= 8 && /[A-Za-z]/.test(p) && /\d/.test(p);
    // After signing in, go back to the page that sent the visitor here (same site only), else to My Devices.
    const next = () => {
      const n = new URLSearchParams(location.search).get('next') || '';
      return /^\/(?!\/)[\w\-./?=&%]*$/.test(n) ? n : 'Account.dc.html';
    };
    // Accounts with two-step sign-in: the server answers otp_required after a correct password; the page then asks for
    // the code from the authenticator app (or a recovery code) and sends everything again.
    const fail = (r) => {
      if (r.data.error === 'otp_required') {
        this.setState({ busy: false, otp: true, info: '', err: '' });
        setTimeout(() => { const n = document.getElementById(mode === 'reset' ? 'reset-otp' : 'login-otp'); if (n) n.focus(); }, 30);
        return;
      }
      this.setState({ busy: false, info: '', err: err(r.data.error) });
    };
    const signedIn = () => {
      try { localStorage.setItem('mb_in', '1'); } catch (e) {}
      location.href = next();
    };
    const go = (path, body, checked) => {
      if (!live) { location.href = 'Account.dc.html'; return; }
      this.setState({ busy: true, err: '', info: '' });
      (checked ? MacyunRT.captcha() : Promise.resolve('')).then((captcha) => {
        MacyunRT.api('POST', path, checked ? { ...body, captcha } : body).then((r) => { if (r.ok) signedIn(); else fail(r); });
      });
    };
    const otpVal = (id) => (s.otp ? val(id) : '');
    // Verification codes: one request a minute, with a countdown on the button.
    const tick = () => {
      clearInterval(this.timer);
      this.timer = setInterval(() => {
        const w = (this.state.wait || 0) - 1;
        this.setState({ wait: Math.max(0, w) });
        if (w <= 0) clearInterval(this.timer);
      }, 1000);
    };
    const sendCode = () => {
      const email = val(kind === 'login' ? 'login-email' : 'reg-email');
      if (!okMail(email)) { this.setState({ err: L.err_bad_email, info: '' }); return; }
      if (!live) { this.setState({ wait: 60, err: '', info: fmt(L.code_sent_to, { email }) }); tick(); return; }
      this.setState({ wait: 60, err: '', info: '' });
      tick();
      MacyunRT.captcha().then((captcha) => MacyunRT.api('POST', '/api/auth/code', { email, purpose: kind === 'login' ? 'reset' : 'register', lang: L.lang, captcha })).then((r) => {
        if (r.ok) this.setState({ info: fmt(L.code_sent_to, { email }) });
        else { clearInterval(this.timer); this.setState({ wait: 0, err: err(r.data.error), info: '' }); }
      });
    };
    const common = {
      busy: !!s.busy, err: s.err, hasErr: !!s.err, info: s.info, hasInfo: !!s.info,
      otpOn: !!s.otp, otpNote: L.otp_note,
      codeWait: s.wait > 0, codeBtn: s.wait > 0 ? fmt(L.code_again, { n: s.wait }) : L.code_get, sendCode
    };
    if (kind === 'login') {
      const show = !!s.show;
      const resetting = mode === 'reset';
      return {
        ...common,
        signIn: !resetting, resetting,
        title: resetting ? L.reset_title : L.login_title, sub: resetting ? L.reset_sub : L.login_sub,
        pwType: show ? 'text' : 'password', btn: show ? L.hide : L.show, toggle: () => this.setState({ show: !show }),
        toReset: () => this.setState({ mode: 'reset', err: '', info: '', otp: false }),
        toLogin: () => this.setState({ mode: 'login', err: '', info: '', otp: false }),
        submitText: s.busy ? L.signing_in : L.sign_in,
        resetText: s.busy ? L.submitting : L.reset_go,
        submit: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          const email = val('login-email'), password = (document.getElementById('login-pw') || {}).value || '';
          if (!email || !password) { this.setState({ err: L.err_fill }); return; }
          const otp = otpVal('login-otp');
          if (s.otp && !otp) { this.setState({ err: L.err_otp_required }); return; }
          go('/api/auth/login', { email, password, remember: checked('login-keep'), otp }, true);
        },
        submitReset: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          const email = val('login-email'), code = val('reset-code'), password = (document.getElementById('reset-pw') || {}).value || '';
          if (!okMail(email)) { this.setState({ err: L.err_bad_email }); return; }
          if (!/^\d{6}$/.test(code)) { this.setState({ err: L.err_code_format }); return; }
          if (!okPw(password)) { this.setState({ err: L.err_weak_password }); return; }
          const otp = otpVal('reset-otp');
          if (s.otp && !otp) { this.setState({ err: L.err_otp_required }); return; }
          go('/api/auth/reset', { email, code, password, otp });
        }
      };
    }
    return {
      ...common,
      submitText: s.busy ? L.submitting : L.register,
      submit: (e) => {
        if (e && e.preventDefault) e.preventDefault();
        const email = val('reg-email'), code = val('reg-code');
        const pw = (document.getElementById('reg-pw') || {}).value || '', pw2 = (document.getElementById('reg-pw2') || {}).value || '';
        if (!okMail(email)) { this.setState({ err: L.err_bad_email }); return; }
        if (!/^\d{6}$/.test(code)) { this.setState({ err: L.err_code_format }); return; }
        if (!okPw(pw)) { this.setState({ err: L.err_weak_password }); return; }
        if (pw !== pw2) { this.setState({ err: L.err_pw_mismatch }); return; }
        if (!checked('reg-agree')) { this.setState({ err: L.err_agree_terms }); return; }
        go('/api/auth/register', { email, code, password: pw, lang: L.lang });
      }
    };
  }
}
