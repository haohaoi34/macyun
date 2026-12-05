class Component extends DCLogic {
  state = { show: false, mode: null, busy: false, sending: false, err: '', info: '', wait: 0, otp: false };
  didMount() {
    if (!this.props.live) return;
    MacyunRT.captchaWarm();  // the bot check (if on) is ready before the first click
    // Coming from an order bought without an account: the form starts with the address the order was placed with.
    try {
      const e = sessionStorage.getItem('mb_email');
      if (e) ['login-email', 'reg-email'].forEach((id) => { const n = document.getElementById(id); if (n && !n.value) n.value = e; });
    } catch (e) {}
    const next = new URLSearchParams(location.search).get('next');
    if (!next) return;
    document.getElementById('app').addEventListener('click', (event) => {
      const link = event.target.closest('main a[href$="/login/"],main a[href$="/register/"]');
      if (!link) return;
      const target = new URL(link.href);
      if (target.origin !== location.origin) return;
      target.searchParams.set('next', next);
      link.href = target.href;
    });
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : 'Account.dc.html';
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
    const otpVal = (id) => (s.otp ? val(id) : '');
    const go = (path, body, requireCaptcha) => {
      if (this.state.busy || this.state.sending) return;
      if (!live) { location.href = 'Account.dc.html'; return; }
      this.setState({ busy: true, err: '', info: '' });
      (requireCaptcha ? MacyunRT.captcha('login', '[data-auth-captcha]') : Promise.resolve('')).then((captcha) => {
        if (captcha === null) {
          fail({ data: { error: 'captcha_failed' } });
          return;
        }
        MacyunRT.api('POST', path, requireCaptcha ? { ...body, captcha } : body).then((r) => {
          if (!r.ok) { fail(r); return; }
          if (window.MacyunNav) window.MacyunNav.signedIn(r.data);
          location.href = next();
        });
      });
    };
    // Count down after a successful send or a server-provided retry delay.
    const tick = (seconds) => {
      clearInterval(this.timer);
      const until = Date.now() + seconds * 1000;
      this.timer = setInterval(() => {
        const w = Math.max(0, Math.ceil((until - Date.now()) / 1000));
        this.state.wait = w;
        const button = document.querySelector('[data-code-button]');
        if (button) {
          button.disabled = w > 0;
          button.textContent = w ? fmt(L.code_again, { n: w }) : L.code_get;
        }
        if (w <= 0) clearInterval(this.timer);
      }, 1000);
    };
    const sendCode = () => {
      if (this.state.busy || this.state.sending || this.state.wait > 0) return;
      const email = val(kind === 'login' ? 'login-email' : 'reg-email');
      if (!okMail(email)) { this.setState({ err: L.err_bad_email, info: '' }); return; }
      if (!live) {
        this.setState({ wait: 60, err: '', info: fmt(L.code_sent_to, { email }) });
        tick(60);
        return;
      }
      this.setState({ sending: true, err: '', info: '' });
      MacyunRT.captcha('code', '[data-auth-captcha]').then((captcha) => {
        if (captcha === null) return { ok: false, data: { error: 'captcha_failed' } };
        return MacyunRT.api('POST', '/api/auth/code', { email, purpose: kind === 'login' ? 'reset' : 'register', lang: L.lang, captcha });
      }).then((r) => {
        const wait = r.ok ? 60 : r.status === 429 ? r.retryAfter || 0 : 0;
        this.setState({
          sending: false, wait,
          err: r.ok ? '' : err(r.data.error || (r.status === 429 ? 'too_many' : '')),
          info: r.ok ? fmt(L.code_sent_to, { email }) : ''
        });
        if (wait > 0) tick(wait);
      });
    };
    const authPending = !!(s.busy || s.sending);
    const common = {
      busy: authPending, authPending, err: s.err, hasErr: !!s.err, info: s.info, hasInfo: !!s.info,
      otpOn: !!s.otp, otpNote: L.otp_note,
      codeWait: authPending || s.wait > 0,
      codeBtn: s.sending ? L.submitting : s.wait > 0 ? fmt(L.code_again, { n: s.wait }) : L.code_get, sendCode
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
          if (authPending) return;
          const email = val('login-email'), password = (document.getElementById('login-pw') || {}).value || '';
          if (!email || !password) { this.setState({ err: L.err_fill }); return; }
          const otp = otpVal('login-otp');
          if (s.otp && !otp) { this.setState({ err: L.err_otp_required }); return; }
          go('/api/auth/login', { email, password, remember: checked('login-keep'), otp }, true);
        },
        submitReset: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          if (authPending) return;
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
        if (authPending) return;
        const email = val('reg-email'), code = val('reg-code');
        const pw = (document.getElementById('reg-pw') || {}).value || '', pw2 = (document.getElementById('reg-pw2') || {}).value || '';
        if (!okMail(email)) { this.setState({ err: L.err_bad_email }); return; }
        if (!/^\d{6}$/.test(code)) { this.setState({ err: L.err_code_format }); return; }
        if (!okPw(pw)) { this.setState({ err: L.err_weak_password }); return; }
        if (pw !== pw2) { this.setState({ err: L.err_pw_mismatch }); return; }
        if (!checked('reg-agree')) { this.setState({ err: L.err_agree_terms }); return; }
        go('/api/auth/register', { email, code, password: pw, lang: L.lang, terms_accepted: true, terms_version: this.props.termsVersion });
      }
    };
  }
}
