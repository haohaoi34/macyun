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
    const L = {"lang": "zh-Hans", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "我的设备", "tab2": "订单记录", "tab3": "账户设置", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "去付款", "act_progress": "查看进度", "act_reorder": "重新下单", "show": "显示", "hide": "隐藏", "copy": "复制", "copied": "已复制", "code_get": "获取验证码", "err_generic": "出了点问题，请稍后再试。", "err_network": "网络连接失败，请检查网络后再试。", "err_bad_request": "填写的信息有误，请检查后再试。", "err_bad_email": "请输入有效的邮箱地址。", "err_bad_login": "邮箱或密码不正确。", "err_disabled": "这个账户已被停用，请联系客服。", "err_too_many": "操作太频繁了，请稍等几分钟再试。", "err_code_wrong": "验证码不正确。", "err_code_expired": "验证码已失效，请重新获取。", "err_code_format": "请输入邮件里的 6 位验证码。", "err_email_taken": "这个邮箱已经注册过了，可以直接登录。", "err_weak_password": "密码至少 8 位，并且同时包含字母和数字。", "err_pw_mismatch": "两次输入的密码不一致。", "err_bad_password": "当前密码不正确。", "err_agree": "请先勾选同意服务条款、退款规则和隐私政策。", "err_agree_terms": "请先勾选同意服务条款和隐私政策。", "err_fill": "请把信息填写完整。", "err_login_required": "请先登录。", "err_pay_unavailable": "支付暂时不可用，请稍后再试或联系客服。", "err_too_many_unpaid": "你有太多未付款的订单，请先付款或取消其中一些。", "err_bad_pay_method": "这个支付方式暂时不可用，请换一种。", "err_not_unpaid": "这个订单已经不是待付款状态，请刷新页面。", "err_cannot_renew": "这台设备目前不能续费，请联系客服。", "err_not_found": "找不到相关记录，请刷新页面。", "submitting": "正在提交…", "loading": "正在载入…", "login_title": "登录", "login_sub": "管理你的设备和订单。", "sign_in": "登录", "register": "注册", "renew": "续费", "reset_title": "重设密码", "reset_sub": "用邮箱验证码设置一个新密码。", "signing_in": "正在登录…", "reset_go": "重设密码并登录", "code_again": "重新获取（{n} 秒）", "code_sent_to": "验证码已发送到 {email}，10 分钟内有效。", "st_running": "运行中", "st_preorder": "预定中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "独立 IP 地址", "row_ssh_user": "SSH 用户名", "row_ssh_password": "SSH 密码", "row_ssh": "SSH 命令", "row_uu_code": "UU 远程 设备代码", "row_uu_password": "UU 远程 连接密码", "row_sun_id": "向日葵 识别码", "row_sun_code": "向日葵 验证码", "ai_active": "已开通", "ai_pending": "开通中", "pending_note": "已收到付款。这台配置暂时没有现货，我们会在 {time} 前为你开通。开通后这里会显示连接信息，同时发邮件通知你。", "expired_note": "租期已于 {date} 到期。在数据保留期内续费，就能恢复使用。", "order_line": "订单 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金边机房", "renew_close": "收起", "renew_go": "去付款 · {total}", "renew_note": "续费 {months}，从当前到期日顺延，机器和数据不变。", "renew_tag": "续费", "pw_saved": "密码已修改，其他设备上的登录已退出。", "tab_tickets": "工单", "new_ticket": "新建工单", "cancel": "取消", "no_device": "不涉及具体设备", "no_device_sub": "账户、付款或其他问题", "cat_connect": "无法连接", "cat_network": "网络与速度", "cat_hardware": "硬件或系统故障", "cat_ai": "AI 订阅", "cat_billing": "账单与续费", "cat_other": "其他问题", "st_t_open": "处理中", "st_t_answered": "已回复", "st_t_closed": "已关闭", "ticket_meta": "工单 {no} · 更新于 {time}", "who_me": "你", "who_staff": "MacYun 技术支持", "colon": "：", "view_thread": "查看对话", "hide_thread": "收起", "reply_label": "回复", "reply_hint": "补充情况，或回答技术支持的问题", "reply_send": "发送回复", "close_ticket": "关闭工单", "closed_note": "这个工单已关闭。如果问题又出现了，直接在下面回复，工单会重新打开。", "ticket_send": "提交工单", "ticket_sent": "工单已提交。我们处理后会发邮件通知你，你也可以随时回到这里查看。", "err_ticket_short": "请把问题描述得具体一些。", "err_ticket_cat": "请选择问题类型。", "err_too_many_tickets": "你还有很多未关闭的工单，请先关闭已经解决的。", "sample_q1": "从今天上午开始，SSH 连接很慢，下载速度只有平时的一半左右。", "sample_a1": "查到原因了：机房上游线路今天上午有一段拥堵，现在已经恢复。麻烦你再测一下，如果还是慢，直接回复这个工单。", "sample_q2": "Claude Max 登录时提示账户需要验证，能帮忙处理一下吗？", "sample_a2": "已经在你的机器上重新完成验证，现在可以正常使用了。这个工单我们先关闭，有问题随时回复。", "tab_balance": "余额", "tab_api": "API", "w_note_plain": "下单和续费时选「账户余额」，就从这里扣款。", "w_note_credit": "余额不够时，可以先用欠费额度开机。欠费需要在 {days} 天内充值补齐。", "w_debt": "当前欠费 {amount}，请在 {date} 前充值补齐。", "w_overdue": "欠费 {amount} 已超过补款期限（{date}）。补齐之前不能开通新机器或续费，正在使用的机器不受影响。", "w_topup": "去付款", "w_topup_go": "去付款 · {amount}", "w_note_alipay": "支付宝按 1 美元 = {rate} 元换算成人民币付款。", "w_note_usdt": "用 USDT 按美元金额等值付款，可以在收银台选择网络。", "w_custom": "其他金额", "w_paid": "充值已到账，余额已经更新。", "w_waiting": "正在确认付款。到账后余额会自动更新，你可以先离开这个页面。", "w_dev": "模拟付款（开发模式）", "k_topup": "充值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "调整", "t_order": "订单 {no}", "more": "显示更早的记录", "sample_adjust": "网络故障补偿", "sample_key": "CI 构建服务器", "api_apply": "提交申请", "api_rejected": "上次的申请没有通过，补充说明后可以重新提交。", "api_review_note": "审核说明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "只读", "scope_read_sub": "查询账户、配置、订单和设备，看不到机器密码", "scope_trade": "交易", "scope_trade_sub": "还能下单、续费，并读取连接信息", "key_meta": "创建于 {created} · {used}", "key_used": "最近使用 {time}，来自 {ip}", "key_unused": "还没有使用过", "key_ips": "IP 白名单：{ips}", "key_any_ip": "不限 IP", "key_create": "创建密钥", "key_revoke": "吊销", "key_revoke_confirm": "吊销后，使用这个密钥的程序会立即无法调用。确定吊销吗？", "key_done": "我已保存", "keys_left": "还可以创建 {n} 个", "err_bad_amount": "请输入 10 到 10,000 之间的整数金额（美元）。", "err_insufficient_funds": "余额和可用额度不够支付这笔订单，请先充值，或换一种付款方式。", "err_account_overdue": "账户欠费已逾期，充值补齐后才能开通新机器或续费。", "err_use_case_short": "请把用途写得具体一些，至少 20 个字。", "err_already_applied": "你已经提交过申请了，请等待审核结果。", "err_api_closed": "暂时不接受新的 API 申请。", "err_api_suspended": "你的 API 权限已停用，请联系客服。", "err_api_not_approved": "API 权限还没有开通。", "err_too_many_keys": "有效密钥已经到上限，请先吊销不用的密钥。", "err_key_name": "请给密钥起个名字。", "err_bad_ip": "IP 白名单里有无法识别的地址，请检查格式。", "autorenew_on": "开启自动续费", "autorenew_off": "关闭自动续费", "autorenew_note": "自动续费已开启：到期前 2 天从账户余额续费 1 个月。余额不够时我们会发邮件提醒。", "self_title": "维护", "self_reboot": "重启", "self_reset": "重置系统", "self_reset_close": "取消重置", "self_idle": "卡住或连不上时，可以在这里自己重启这台 Mac。", "self_reboot_running": "正在重启，大约 2 分钟后就能重新连接。", "self_reset_running": "正在重置，大约需要 10 分钟。完成后连接密码会更新，我们也会发邮件通知你。", "self_done_reboot": "{time} 已重启。", "self_done_reset": "{time} 已重置，连接密码已更新。", "self_failed": "{time} 的操作没有完成。我们已经收到通知，会尽快处理。", "self_offline": "这台 Mac 现在联系不上，我们已经收到通知。恢复后，离线的时间会自动补到你的租期里。", "self_unavailable": "这台 Mac 暂时不支持自助重启和重置，需要时请提交工单。", "self_old": "管理程序正在更新，请几分钟后再试。", "reset_warn": "重置会删除这台 Mac 上你的用户账户，以及里面的全部文件和应用设置，换成一个全新的账户；登录密码和远程连接密码都会更换。删除后无法恢复，请先备份需要的文件。macOS 和预装的软件会保留。", "reset_erase": "确认重置并删除全部数据", "reboot_confirm": "现在重启这台 Mac？正在运行的程序会被关闭。", "comp_line": "{time}：离线约 {minutes} 分钟，已补偿 {hours} 小时租期。", "comp_manual": "{time}：已为你延长 {hours} 小时租期。", "receipt": "收据", "bill_saved": "开票信息已保存，之后开出的收据会使用新的信息。", "err_captcha_failed": "人机验证没有通过，请重试。", "err_machine_offline": "这台 Mac 现在联系不上，暂时不能操作。我们已经收到通知。", "err_job_running": "上一次重启或重置还没完成，请稍等。", "err_locked": "租期已结束，续费后才能操作。", "err_inactive": "这台设备没有在使用中。", "err_no_agent": "这台 Mac 不支持自助操作，请提交工单。", "err_agent_old": "管理程序正在更新，请几分钟后再试。", "err_webhook_https_only": "Webhook 地址需要以 https:// 开头。", "err_webhook_bad_url": "这个地址不能用作 Webhook。", "err_webhook_private_address": "Webhook 地址必须是公网地址，不能是内网或本机地址。", "err_webhook_unresolvable": "这个域名解析不到，请检查地址。", "err_webhook_limit": "最多只能添加 5 个地址，请先删除一个。", "wh_all": "全部事件", "wh_all_sub": "以后新增的事件也会推送", "wh_add": "添加地址", "wh_test": "发送测试", "wh_delete": "删除", "wh_enable": "重新启用", "wh_last_ok": "最近一次成功送达：{time}", "wh_never": "还没有成功送达过", "wh_fail": "最近的错误：{error}", "wh_off": "已停用：{why}", "wh_left": "还可以添加 {n} 个地址", "wh_test_sent": "已发送测试事件，几秒内到达。", "wh_delete_confirm": "删除这个地址？之后的事件不会再推送给它。", "wh_secret_title": "签名密钥", "wh_secret_note": "这是唯一一次显示完整密钥，请现在复制保存。用它校验每个请求头里的 Macyun-Signature。", "ev_order_paid": "订单付款成功", "ev_device_ready": "机器已开通", "ev_device_renewed": "续费到账", "ev_device_expiring": "即将到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "机器已收回", "ev_device_compensated": "故障补偿", "ev_device_reset": "重置完成", "ev_order_refunded": "订单退款", "otp_note": "这个账户开启了两步验证。输入验证器 App 里的 6 位数字；手机不在身边时，可以用一个恢复码。", "err_otp_required": "请输入两步验证码。", "err_bad_otp": "验证码不对或已经用过。请输入验证器 App 里新出现的 6 位数字，或一个没用过的恢复码。"};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/zh-cn/account/';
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
      if (!live) { location.href = '/zh-cn/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主导航\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-cn/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"菜单\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-cn/mac-mini/\">Mac mini</a>\n<a href=\"/zh-cn/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-cn/hosting/\">设备托管</a>\n<a href=\"/zh-cn/cards/\">Claude 代开<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-cn/partners/\">代理合作</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-cn/account/\">我的设备</a>\n<a class=\"gn-login\" href=\"/zh-cn/login/\">登录</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"账户菜单\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-cn/account/?tab=overview\">账户概览</a>\n<a href=\"/zh-cn/account/?tab=devices\">我的设备</a>\n<a href=\"/zh-cn/account/?tab=orders\">订单记录</a>\n<a href=\"/zh-cn/account/?tab=orders#cards\">会员与礼品卡订单</a>\n<a href=\"/zh-cn/account/?tab=balance\">余额</a>\n<a href=\"/zh-cn/account/?tab=tickets\">工单</a>\n<a href=\"/zh-cn/account/?tab=settings\">账户设置</a>\n<button type=\"button\" class=\"gn-out\">退出登录</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"在 Telegram 上联系客服\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>客服</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">账户</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">邮箱</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">密码</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 位数字或恢复码\">\n<label for=\"login-otp\">两步验证码</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">在这台设备上保持登录</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">忘记密码？</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">输入注册邮箱，我们会发一个验证码给你，用它设置新密码。</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">邮箱</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 位数字\">\n<label for=\"reset-code\">邮箱验证码</label>\n<span class=\"ff-size\" aria-hidden=\"true\">邮箱验证码</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"至少 8 位，包含字母和数字\">\n<label for=\"reset-pw\">新密码</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 位数字或恢复码\">\n<label for=\"reset-otp\">两步验证码</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">返回登录</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">还没有账户？<a href=\"/zh-cn/register/\">立即注册 ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"面包屑导航\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-cn/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">登录</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-cn/mac-mini/\">Mac mini</a><a href=\"/zh-cn/mac-studio/\">Mac Studio</a><a href=\"/zh-cn/configure/mac-mini/\">自选配置</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">托管</p><a href=\"/zh-cn/hosting/\">设备托管</a><a href=\"/zh-cn/hosting/apply/\">申请托管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">会员与礼品卡</p><a href=\"/zh-cn/cards/\">全部商品</a><a href=\"/zh-cn/account/?tab=orders#cards\">我的订单</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">账户</p><a href=\"/zh-cn/account/\">我的设备</a><a href=\"/zh-cn/login/\">登录</a><a href=\"/zh-cn/register/\">注册</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支持</p><a href=\"/zh-cn/support/\">技术支持</a><a href=\"/zh-cn/support/\">连接指南</a><a href=\"/zh-cn/support/\">联系客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-cn/developers/\">API 文档</a><a href=\"/zh-cn/partners/\">代理合作</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">条款</p><a href=\"/zh-cn/legal/terms/\">服务条款</a><a href=\"/zh-cn/legal/privacy/\">隐私政策</a><a href=\"/zh-cn/legal/refund/\">退款规则</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是独立运营的商家，与 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();