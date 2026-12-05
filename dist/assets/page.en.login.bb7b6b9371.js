(function () {
var DCLogic = MacyunRT.DCLogic;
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
    const L = {"lang": "en", "money": "${n}", "sep": ",", "dec": ".", "tab1": "My Devices", "tab2": "Order History", "tab3": "Account Settings", "st_delivered": "Delivered", "st_unpaid": "Unpaid", "st_cancelled": "Cancelled", "pay_none": "Not paid", "act_pay": "Pay now", "act_progress": "View progress", "act_reorder": "Order again", "show": "Show", "hide": "Hide", "copy": "Copy", "copied": "Copied", "code_get": "Send code", "err_generic": "Something went wrong. Please try again later.", "err_network": "Couldn't connect. Check your connection and try again.", "err_bad_request": "Some details are missing or invalid. Check them and try again.", "err_bad_email": "Enter a valid email address.", "err_bad_login": "Incorrect email or password.", "err_disabled": "This account has been disabled. Please contact support.", "err_too_many": "Too many attempts. Please wait a few minutes and try again.", "err_code_wrong": "That code isn't right.", "err_code_expired": "This code has expired. Request a new one.", "err_code_format": "Enter the 6-digit code from the email.", "err_email_taken": "This email is already registered. You can sign in instead.", "err_weak_password": "Use at least 8 characters, with both letters and numbers.", "err_pw_mismatch": "The passwords don't match.", "err_bad_password": "Your current password is incorrect.", "err_agree": "Please accept the Terms of Service, Refund Policy and Privacy Policy first.", "err_agree_terms": "Please accept the Terms of Service and Privacy Policy first.", "err_fill": "Please fill in all the fields.", "err_login_required": "Please sign in first.", "err_pay_unavailable": "Payment isn't available right now. Please try again later or contact support.", "err_too_many_unpaid": "You have too many unpaid orders. Pay for or cancel some of them first.", "err_bad_pay_method": "This payment method isn't available right now. Please choose another.", "err_not_unpaid": "This order is no longer awaiting payment. Refresh the page.", "err_cannot_renew": "This Mac can't be renewed right now. Please contact support.", "err_not_found": "We couldn't find that. Refresh the page and try again.", "submitting": "Submitting…", "loading": "Loading…", "login_title": "Sign in", "login_sub": "Manage your devices and orders.", "sign_in": "Sign In", "register": "Create Account", "renew": "Renew", "reset_title": "Reset your password", "reset_sub": "Use a code sent to your email to set a new password.", "signing_in": "Signing in…", "reset_go": "Reset Password and Sign In", "code_again": "Resend ({n}s)", "code_sent_to": "We sent a code to {email}. It's valid for 10 minutes.", "st_running": "Running", "st_preorder": "Pre-ordered", "st_expired": "Expired", "st_refunded": "Refunded", "act_view": "View", "row_ip": "Dedicated IP address", "row_ssh_user": "SSH username", "row_ssh_password": "SSH password", "row_ssh": "SSH command", "row_uu_code": "UU Remote device code", "row_uu_password": "UU Remote password", "row_sun_id": "Sunlogin ID", "row_sun_code": "Sunlogin access code", "ai_active": "Active", "ai_pending": "Being activated", "pending_note": "Payment received. This configuration isn't in stock right now, so we'll have it set up by {time}. Its connection details will appear here, and we'll email you.", "expired_note": "Your rental ended on {date}. Renew within the data retention period to pick up where you left off.", "order_line": "Order {no}", "dates": "Delivered {start} · Expires {end}", "dc_tw": "Phnom Penh data center", "renew_close": "Close", "renew_go": "Pay {total}", "renew_note": "Adds {months} from the current end date. Your Mac and data stay as they are.", "renew_tag": "Renewal", "pw_saved": "Password changed. You've been signed out on your other devices.", "tab_tickets": "Tickets", "new_ticket": "New ticket", "cancel": "Cancel", "no_device": "Not about a specific device", "no_device_sub": "Account, payment or anything else", "cat_connect": "Can’t connect", "cat_network": "Network and speed", "cat_hardware": "Hardware or system fault", "cat_ai": "AI subscription", "cat_billing": "Billing and renewals", "cat_other": "Something else", "st_t_open": "In progress", "st_t_answered": "Answered", "st_t_closed": "Closed", "ticket_meta": "Ticket {no} · updated {time}", "who_me": "You", "who_staff": "MacYun Support", "colon": ": ", "view_thread": "View conversation", "hide_thread": "Hide", "reply_label": "Reply", "reply_hint": "Add details, or answer Support’s questions", "reply_send": "Send reply", "close_ticket": "Close ticket", "closed_note": "This ticket is closed. If the problem comes back, just reply below and the ticket reopens.", "ticket_send": "Send ticket", "ticket_sent": "Your ticket is in. We’ll email you when we reply, and you can check back here anytime.", "err_ticket_short": "Please describe the problem in a little more detail.", "err_ticket_cat": "Choose what the problem is about.", "err_too_many_tickets": "You have a lot of open tickets. Close the ones that are solved first.", "sample_q1": "Since this morning, SSH has been slow and downloads run at about half the usual speed.", "sample_a1": "Found it: an upstream link at the data center was congested this morning and is back to normal now. Could you test again? If it’s still slow, just reply to this ticket.", "sample_q2": "Claude Max says my account needs to be verified when I sign in. Can you take care of it?", "sample_a2": "We’ve redone the verification on your machine and it works again. We’re closing this ticket for now. Reply anytime if anything comes up.", "tab_balance": "Balance", "tab_api": "API", "w_note_plain": "Choose Account balance when you order or renew, and it’s paid from here.", "w_note_credit": "If your balance runs short, you can start machines on your credit line. Any debt has to be paid off within {days} days.", "w_debt": "You owe {amount}. Please add funds by {date}.", "w_overdue": "The {amount} you owe was due on {date}. Until it’s paid, you can’t start new machines or renew. Machines you’re using now keep running.", "w_topup": "Continue to payment", "w_topup_go": "Pay {amount}", "w_note_alipay": "Alipay charges in Chinese yuan at US$1 = ¥{rate}.", "w_note_usdt": "Pay the US dollar amount in USDT. You can choose the network at checkout.", "w_custom": "Other", "w_paid": "Your top-up has arrived and your balance is up to date.", "w_waiting": "Confirming your payment. Your balance updates by itself once it arrives, so you can leave this page.", "w_dev": "Simulate payment (development)", "k_topup": "Top-up", "k_charge": "Charge", "k_refund": "Refund", "k_adjust": "Adjustment", "t_order": "Order {no}", "more": "Show earlier entries", "sample_adjust": "Credit for a network outage", "sample_key": "CI build server", "api_apply": "Submit application", "api_rejected": "Your last application wasn’t approved. You can apply again with more detail.", "api_review_note": "Our note: {note}", "vol_0": "1–5 machines", "vol_1": "6–20 machines", "vol_2": "21–100 machines", "vol_3": "Over 100", "scope_read": "Read-only", "scope_read_sub": "Look up the account, configurations, orders and devices. No machine passwords.", "scope_trade": "Trade", "scope_trade_sub": "Also order, renew and read connection details", "key_meta": "Created {created} · {used}", "key_used": "last used {time} from {ip}", "key_unused": "not used yet", "key_ips": "IP allowlist: {ips}", "key_any_ip": "Any IP address", "key_create": "Create key", "key_revoke": "Revoke", "key_revoke_confirm": "Programs using this key will stop working immediately. Revoke it?", "key_done": "I’ve saved it", "keys_left": "{n} more allowed", "err_bad_amount": "Enter a whole-dollar amount from 10 to 10,000.", "err_insufficient_funds": "Your balance and available credit don’t cover this order. Add funds or choose another payment method.", "err_account_overdue": "Your balance is past due. Add funds to start or renew machines again.", "err_use_case_short": "Please tell us a little more about how you’ll use it (at least 20 characters).", "err_already_applied": "You’ve already applied. We’ll email you the result.", "err_api_closed": "We’re not taking new API applications right now.", "err_api_suspended": "API access for your account is suspended. Please contact support.", "err_api_not_approved": "API access isn’t approved yet.", "err_too_many_keys": "You’ve reached the maximum number of keys. Revoke one you no longer use.", "err_key_name": "Give the key a name.", "err_bad_ip": "The IP allowlist has an address we can’t read. Please check the format.", "autorenew_on": "Turn on auto-renew", "autorenew_off": "Turn off auto-renew", "autorenew_note": "Auto-renew is on: 2 days before the end date we renew for 1 month from your balance. If your balance is short, we’ll email you.", "self_title": "Maintenance", "self_reboot": "Restart", "self_reset": "Reset", "self_reset_close": "Cancel reset", "self_idle": "If the Mac hangs or you can’t connect, restart it yourself here.", "self_reboot_running": "Restarting. You can connect again in about 2 minutes.", "self_reset_running": "Resetting. This takes about 10 minutes. The connection passwords will change, and we’ll email you when it’s done.", "self_done_reboot": "Restarted {time}.", "self_done_reset": "Reset {time}. The connection passwords are new.", "self_failed": "What you started at {time} didn’t finish. We’ve been notified and will sort it out.", "self_offline": "This Mac can’t be reached right now, and we’ve been notified. Once it’s back, the downtime is added to your rental automatically.", "self_unavailable": "Self-service restart and reset aren’t available on this Mac yet. Open a ticket if you need either.", "self_old": "The management agent is updating. Try again in a few minutes.", "reset_warn": "Resetting deletes your user account on this Mac with every file and app setting in it, and replaces it with a brand-new account. The sign-in and remote-access passwords change too. This can’t be undone, so back up anything you need first. macOS and the preinstalled apps stay.", "reset_erase": "Reset and delete everything", "reboot_confirm": "Restart this Mac now? Anything running will be closed.", "comp_line": "{time}: offline for about {minutes} minutes; {hours} hours added to your rental.", "comp_manual": "{time}: {hours} hours added to your rental.", "receipt": "Receipt", "bill_saved": "Saved. New receipts will show these details.", "err_captcha_failed": "The security check didn’t go through. Please try again.", "err_machine_offline": "This Mac can’t be reached right now, so it can’t take the command. We’ve been notified.", "err_job_running": "The last restart or reset hasn’t finished yet. Please wait a moment.", "err_locked": "This rental has ended. Renew it first.", "err_inactive": "This device isn’t running.", "err_no_agent": "This Mac doesn’t support self-service. Please open a ticket.", "err_agent_old": "The management agent is updating. Try again in a few minutes.", "err_webhook_https_only": "Webhook URLs must start with https://.", "err_webhook_bad_url": "This URL can’t be used as a webhook.", "err_webhook_private_address": "Webhook URLs must point to a public address, not a private or local one.", "err_webhook_unresolvable": "This host name doesn’t resolve. Check the URL.", "err_webhook_limit": "You can have up to 5 endpoints. Delete one first.", "wh_all": "All events", "wh_all_sub": "Including events we add later", "wh_add": "Add endpoint", "wh_test": "Send test", "wh_delete": "Delete", "wh_enable": "Turn back on", "wh_last_ok": "Last delivered {time}", "wh_never": "Nothing delivered yet", "wh_fail": "Last error: {error}", "wh_off": "Turned off: {why}", "wh_left": "{n} more allowed", "wh_test_sent": "Test event sent. It arrives within a few seconds.", "wh_delete_confirm": "Delete this endpoint? It won’t get any more events.", "wh_secret_title": "Signing secret", "wh_secret_note": "This is the only time it’s shown in full, so copy it now. Use it to check the Macyun-Signature header on every request.", "ev_order_paid": "An order is paid", "ev_device_ready": "A machine is ready", "ev_device_renewed": "A rental is renewed", "ev_device_expiring": "Ending soon (7, 3 and 1 days before)", "ev_device_expired": "A rental has ended", "ev_device_released": "A machine is taken back", "ev_device_compensated": "Outage compensated", "ev_device_reset": "Reset finished", "ev_order_refunded": "An order is refunded", "otp_note": "This account uses two-step verification. Enter the 6-digit code from your authenticator app, or one of your recovery codes if you don't have your phone.", "err_otp_required": "Enter your two-step verification code.", "err_bad_otp": "That code is wrong or has already been used. Enter the newest 6-digit code from your authenticator app, or a recovery code you haven't used yet."};
    const fmt = (s, o) => String(s).replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));
    const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
    const num = (n) => {
      const c = Math.round(n * 100), a = Math.abs(c);
      const w = String(Math.floor(a / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, L.sep);
      return (c < 0 ? '-' : '') + (a % 100 ? w + L.dec + String(a % 100).padStart(2, '0') : w);
    };
    const money = (n) => fmt(L.money, { n: num(n) });
    const pl = (s, n) => {
      const f = {};
      String(s).split('|').forEach((x) => { const i = x.indexOf('='); f[x.slice(0, i)] = x.slice(i + 1); });
      let c = 'other';
      try { c = new Intl.PluralRules(L.lang).select(n); } catch (e) {}
      return fmt(f[c] || f.other, { n });
    };
    const kind = 'login';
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/en/account/';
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
      if (!live) { location.href = '/en/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Main\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/en/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menu\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/en/mac-mini/\">Mac mini</a>\n<a href=\"/en/mac-studio/\">Mac Studio</a>\n<a href=\"/en/hosting/\">Colocation</a>\n<a href=\"/en/cards/\">Claude Activation<span class=\"gn-new\">New</span></a>\n<a href=\"/en/partners/\">Partners</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/en/account/\">My Devices</a>\n<a class=\"gn-login\" href=\"/en/login/\">Sign In</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Account menu\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/en/account/?tab=overview\">Account Overview</a>\n<a href=\"/en/account/?tab=devices\">My Devices</a>\n<a href=\"/en/account/?tab=orders\">Order history</a>\n<a href=\"/en/account/?tab=orders#cards\">Plan and gift card orders</a>\n<a href=\"/en/account/?tab=balance\">Balance</a>\n<a href=\"/en/account/?tab=tickets\">Tickets</a>\n<a href=\"/en/account/?tab=settings\">Account Settings</a>\n<button type=\"button\" class=\"gn-out\">Sign out</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>English <span class=\"vh\">Choose language</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Contact support on Telegram\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Support</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Account</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Email</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Password</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 digits or a recovery code\">\n<label for=\"login-otp\">Two-step verification code</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Keep me signed in on this device</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">Forgot password?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Enter the email address you signed up with. We'll send you a code to set a new password.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Email</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 digits\">\n<label for=\"reset-code\">Email verification code</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Email verification code</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"At least 8 characters, with letters and numbers\">\n<label for=\"reset-pw\">New password</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 digits or a recovery code\">\n<label for=\"reset-otp\">Two-step verification code</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Back to sign in</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">New to MacYun? <a href=\"/en/register/\">Create an account ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Breadcrumb\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/en/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Sign In</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Rent</p><a href=\"/en/mac-mini/\">Mac mini</a><a href=\"/en/mac-studio/\">Mac Studio</a><a href=\"/en/configure/mac-mini/\">Configure</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/en/hosting/\">Colocation</a><a href=\"/en/hosting/apply/\">Request colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Plans & Gift Cards</p><a href=\"/en/cards/\">All products</a><a href=\"/en/account/?tab=orders#cards\">My orders</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Account</p><a href=\"/en/account/\">My Devices</a><a href=\"/en/login/\">Sign In</a><a href=\"/en/register/\">Create Account</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Support</p><a href=\"/en/support/\">Support</a><a href=\"/en/support/\">Connection Guides</a><a href=\"/en/support/\">Contact Us</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/en/developers/\">API Docs</a><a href=\"/en/partners/\">Partners</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Legal</p><a href=\"/en/legal/terms/\">Terms of Service</a><a href=\"/en/legal/privacy/\">Privacy Policy</a><a href=\"/en/legal/refund/\">Refund Policy</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun is an independent business. It is not affiliated with, endorsed by or sponsored by Apple, OpenAI, Anthropic, Google or any other brand named on this site. Product names and trademarks belong to their respective owners.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>English <span class=\"vh\">Choose language</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();