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
    const L = {"lang": "zh-Hant", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "我的設備", "tab2": "訂單紀錄", "tab3": "帳號設定", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "前往付款", "act_progress": "查看進度", "act_reorder": "重新下單", "show": "顯示", "hide": "隱藏", "copy": "複製", "copied": "已複製", "code_get": "取得驗證碼", "err_generic": "發生了一點問題，請稍後再試。", "err_network": "網路連線失敗，請檢查網路後再試。", "err_bad_request": "填寫的資料有誤，請檢查後再試。", "err_bad_email": "請輸入有效的電子郵件地址。", "err_bad_login": "電子郵件或密碼不正確。", "err_disabled": "這個帳號已被停用，請聯絡客服。", "err_too_many": "操作太頻繁了，請等幾分鐘再試。", "err_code_wrong": "驗證碼不正確。", "err_code_expired": "驗證碼已失效，請重新取得。", "err_code_format": "請輸入信件中的 6 位數驗證碼。", "err_email_taken": "這個電子郵件已經註冊過了，可以直接登入。", "err_weak_password": "密碼至少 8 個字元，並且要同時包含英文字母和數字。", "err_pw_mismatch": "兩次輸入的密碼不一致。", "err_bad_password": "目前的密碼不正確。", "err_agree": "請先勾選同意服務條款、退款規則和隱私權政策。", "err_agree_terms": "請先勾選同意服務條款和隱私權政策。", "err_fill": "請把資料填寫完整。", "err_login_required": "請先登入。", "err_pay_unavailable": "目前暫時無法付款，請稍後再試或聯絡客服。", "err_too_many_unpaid": "你有太多未付款的訂單，請先付款或取消其中幾筆。", "err_bad_pay_method": "這個付款方式暫時無法使用，請換一種。", "err_not_unpaid": "這筆訂單已經不是待付款狀態，請重新整理頁面。", "err_cannot_renew": "這台設備目前無法續約，請聯絡客服。", "err_not_found": "找不到相關資料，請重新整理頁面。", "submitting": "送出中…", "loading": "載入中…", "login_title": "登入", "login_sub": "管理你的設備和訂單。", "sign_in": "登入", "register": "註冊", "renew": "續約", "reset_title": "重設密碼", "reset_sub": "用電子郵件收到的驗證碼設定新密碼。", "signing_in": "登入中…", "reset_go": "重設密碼並登入", "code_again": "重新取得（{n} 秒）", "code_sent_to": "驗證碼已寄到 {email}，10 分鐘內有效。", "st_running": "運作中", "st_preorder": "預訂中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "獨立 IP 位址", "row_ssh_user": "SSH 使用者名稱", "row_ssh_password": "SSH 密碼", "row_ssh": "SSH 指令", "row_uu_code": "UU 遠程 裝置代碼", "row_uu_password": "UU 遠程 連線密碼", "row_sun_id": "向日葵 識別碼", "row_sun_code": "向日葵 驗證碼", "ai_active": "已開通", "ai_pending": "開通中", "pending_note": "已收到款項。這個配置暫時沒有現貨，我們會在 {time} 前為你開通。開通後這裡會顯示連線資訊，同時寄信通知你。", "expired_note": "租期已於 {date} 到期。在資料保留期間內續約，就能恢復使用。", "order_line": "訂單 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金邊機房", "renew_close": "收合", "renew_go": "前往付款 · {total}", "renew_note": "續約 {months}，從目前的到期日往後延，機器和資料都不變。", "renew_tag": "續約", "pw_saved": "密碼已更新，其他裝置上的登入都已登出。", "tab_tickets": "工單", "new_ticket": "新增工單", "cancel": "取消", "no_device": "與特定設備無關", "no_device_sub": "帳號、付款或其他問題", "cat_connect": "無法連線", "cat_network": "網路與速度", "cat_hardware": "硬體或系統故障", "cat_ai": "AI 訂閱", "cat_billing": "帳單與續約", "cat_other": "其他問題", "st_t_open": "處理中", "st_t_answered": "已回覆", "st_t_closed": "已關閉", "ticket_meta": "工單 {no} · 更新於 {time}", "who_me": "你", "who_staff": "MacYun 技術支援", "colon": "：", "view_thread": "查看對話", "hide_thread": "收合", "reply_label": "回覆", "reply_hint": "補充狀況，或回答技術支援的問題", "reply_send": "送出回覆", "close_ticket": "關閉工單", "closed_note": "這張工單已關閉。如果問題又出現，直接在下方回覆，工單就會重新開啟。", "ticket_send": "送出工單", "ticket_sent": "工單已送出。我們處理後會寄信通知你，你也可以隨時回到這裡查看。", "err_ticket_short": "請把問題描述得具體一點。", "err_ticket_cat": "請選擇問題類型。", "err_too_many_tickets": "你還有很多未關閉的工單，請先關閉已經解決的。", "sample_q1": "從今天早上開始，SSH 連線很慢，下載速度大概只有平常的一半。", "sample_a1": "找到原因了：機房上游線路今天早上有一段壅塞，現在已經恢復。麻煩你再測一次，如果還是很慢，直接回覆這張工單。", "sample_q2": "Claude Max 登入時顯示帳號需要驗證，可以幫忙處理嗎？", "sample_a2": "已經在你的機器上重新完成驗證，現在可以正常使用了。這張工單我們先關閉，有問題隨時回覆。", "tab_balance": "餘額", "tab_api": "API", "w_note_plain": "下單和續約時選「帳號餘額」，就會從這裡扣款。", "w_note_credit": "餘額不足時，可以先用信用額度開機。欠款需要在 {days} 天內儲值補齊。", "w_debt": "目前欠款 {amount}，請在 {date} 前儲值補齊。", "w_overdue": "欠款 {amount} 已超過補款期限（{date}）。補齊前不能開通新機器或續約，正在使用的機器不受影響。", "w_topup": "前往付款", "w_topup_go": "前往付款 · {amount}", "w_note_alipay": "支付寶依 1 美元 = {rate} 人民幣換算付款。", "w_note_usdt": "以 USDT 依美元金額等值付款，可以在收銀台選擇網路。", "w_custom": "其他金額", "w_paid": "儲值已到帳，餘額已更新。", "w_waiting": "正在確認付款。到帳後餘額會自動更新，你可以先離開這個頁面。", "w_dev": "模擬付款（開發模式）", "k_topup": "儲值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "調整", "t_order": "訂單 {no}", "more": "顯示更早的紀錄", "sample_adjust": "網路故障補償", "sample_key": "CI 建置伺服器", "api_apply": "送出申請", "api_rejected": "上次的申請沒有通過，補充說明後可以重新送出。", "api_review_note": "審核說明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "唯讀", "scope_read_sub": "查詢帳號、規格、訂單和設備，看不到機器密碼", "scope_trade": "交易", "scope_trade_sub": "還能下單、續約，並讀取連線資訊", "key_meta": "建立於 {created} · {used}", "key_used": "最近使用 {time}，來自 {ip}", "key_unused": "尚未使用", "key_ips": "IP 白名單：{ips}", "key_any_ip": "不限 IP", "key_create": "建立金鑰", "key_revoke": "撤銷", "key_revoke_confirm": "撤銷後，使用這組金鑰的程式會立即無法呼叫。確定要撤銷嗎？", "key_done": "我已保存", "keys_left": "還可以建立 {n} 組", "err_bad_amount": "請輸入 10 到 10,000 之間的整數金額（美元）。", "err_insufficient_funds": "餘額和可用額度不足以支付這筆訂單，請先儲值，或改用其他付款方式。", "err_account_overdue": "帳號欠款已逾期，儲值補齊後才能開通新機器或續約。", "err_use_case_short": "請把用途寫得具體一點，至少 20 個字。", "err_already_applied": "你已經送出申請了，請等候審核結果。", "err_api_closed": "目前暫不受理新的 API 申請。", "err_api_suspended": "你的 API 權限已停用，請聯絡客服。", "err_api_not_approved": "API 權限尚未開通。", "err_too_many_keys": "有效金鑰已達上限，請先撤銷不用的金鑰。", "err_key_name": "請幫金鑰取個名稱。", "err_bad_ip": "IP 白名單裡有無法辨識的位址，請檢查格式。", "autorenew_on": "開啟自動續約", "autorenew_off": "關閉自動續約", "autorenew_note": "自動續約已開啟：到期前 2 天從帳戶餘額續約 1 個月。餘額不足時我們會寄信提醒。", "self_title": "維護", "self_reboot": "重新啟動", "self_reset": "重設系統", "self_reset_close": "取消重設", "self_idle": "卡住或連不上時，可以在這裡自行重新啟動這台 Mac。", "self_reboot_running": "正在重新啟動，大約 2 分鐘後就能重新連線。", "self_reset_running": "正在重設，大約需要 10 分鐘。完成後連線密碼會更新，我們也會寄信通知你。", "self_done_reboot": "已於 {time} 重新啟動。", "self_done_reset": "已於 {time} 重設，連線密碼已更新。", "self_failed": "{time} 的操作沒有完成。我們已收到通知，會盡快處理。", "self_offline": "這台 Mac 目前聯繫不上，我們已收到通知。恢復後，離線的時間會自動補進你的租期。", "self_unavailable": "這台 Mac 暫不支援自助重新啟動與重設，需要時請提交工單。", "self_old": "管理程式正在更新，請幾分鐘後再試。", "reset_warn": "重設會刪除這台 Mac 上你的使用者帳號，以及其中所有的檔案與 App 設定，換成一個全新的帳號；登入密碼和遠端連線密碼都會更換。刪除後無法復原，請先備份需要的檔案。macOS 和預先安裝的軟體會保留。", "reset_erase": "確認重設並刪除所有資料", "reboot_confirm": "現在重新啟動這台 Mac？正在執行的程式會被關閉。", "comp_line": "{time}：離線約 {minutes} 分鐘，已補償 {hours} 小時租期。", "comp_manual": "{time}：已為你延長 {hours} 小時租期。", "receipt": "收據", "bill_saved": "開立資訊已儲存，之後開立的收據會使用新的資訊。", "err_captcha_failed": "人機驗證沒有通過，請再試一次。", "err_machine_offline": "這台 Mac 目前聯繫不上，暫時無法操作。我們已收到通知。", "err_job_running": "上一次重新啟動或重設還沒完成，請稍候。", "err_locked": "租期已結束，續約後才能操作。", "err_inactive": "這台裝置目前沒有在使用中。", "err_no_agent": "這台 Mac 不支援自助操作，請提交工單。", "err_agent_old": "管理程式正在更新，請幾分鐘後再試。", "err_webhook_https_only": "Webhook 網址需要以 https:// 開頭。", "err_webhook_bad_url": "這個網址無法用作 Webhook。", "err_webhook_private_address": "Webhook 網址必須是公開網路位址，不能是內網或本機位址。", "err_webhook_unresolvable": "這個網域無法解析，請檢查網址。", "err_webhook_limit": "最多只能新增 5 個網址，請先刪除一個。", "wh_all": "全部事件", "wh_all_sub": "日後新增的事件也會推送", "wh_add": "新增網址", "wh_test": "傳送測試", "wh_delete": "刪除", "wh_enable": "重新啟用", "wh_last_ok": "最近一次成功送達：{time}", "wh_never": "還沒有成功送達過", "wh_fail": "最近的錯誤：{error}", "wh_off": "已停用：{why}", "wh_left": "還可以新增 {n} 個網址", "wh_test_sent": "已傳送測試事件，幾秒內送達。", "wh_delete_confirm": "刪除這個網址？之後的事件不會再推送給它。", "wh_secret_title": "簽章金鑰", "wh_secret_note": "這是唯一一次顯示完整金鑰，請現在複製保存。用它驗證每個請求標頭中的 Macyun-Signature。", "ev_order_paid": "訂單付款成功", "ev_device_ready": "機器已開通", "ev_device_renewed": "續約完成", "ev_device_expiring": "即將到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "機器已收回", "ev_device_compensated": "故障補償", "ev_device_reset": "重設完成", "ev_order_refunded": "訂單退款", "otp_note": "這個帳號已開啟兩步驟驗證。請輸入驗證器 App 裡的 6 位數字；手機不在身邊時，也可以輸入一組復原碼。", "err_otp_required": "請輸入兩步驟驗證碼。", "err_bad_otp": "驗證碼不正確或已經用過。請輸入驗證器 App 裡新出現的 6 位數字，或一組還沒用過的復原碼。"};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/zh-tw/account/';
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
      if (!live) { location.href = '/zh-tw/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主要導覽\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-tw/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"選單\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-tw/mac-mini/\">Mac mini</a>\n<a href=\"/zh-tw/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-tw/hosting/\">主機代管</a>\n<a href=\"/zh-tw/cards/\">Claude 代開<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-tw/partners/\">代理合作</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-tw/account/\">我的設備</a>\n<a class=\"gn-login\" href=\"/zh-tw/login/\">登入</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"帳號選單\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-tw/account/?tab=overview\">帳號總覽</a>\n<a href=\"/zh-tw/account/?tab=devices\">我的設備</a>\n<a href=\"/zh-tw/account/?tab=orders\">訂單紀錄</a>\n<a href=\"/zh-tw/account/?tab=orders#cards\">會員與禮品卡訂單</a>\n<a href=\"/zh-tw/account/?tab=balance\">餘額</a>\n<a href=\"/zh-tw/account/?tab=tickets\">工單</a>\n<a href=\"/zh-tw/account/?tab=settings\">帳號設定</a>\n<button type=\"button\" class=\"gn-out\">登出</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"在 Telegram 上聯絡客服\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>客服</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">帳號</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">電子郵件</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">密碼</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 位數字或復原碼\">\n<label for=\"login-otp\">兩步驟驗證碼</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">在這台裝置上保持登入</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">忘記密碼？</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">輸入註冊時的電子郵件，我們會寄一組驗證碼給你，用它設定新密碼。</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">電子郵件</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 位數字\">\n<label for=\"reset-code\">電子郵件驗證碼</label>\n<span class=\"ff-size\" aria-hidden=\"true\">電子郵件驗證碼</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"至少 8 個字元，須包含英文字母和數字\">\n<label for=\"reset-pw\">新密碼</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 位數字或復原碼\">\n<label for=\"reset-otp\">兩步驟驗證碼</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">返回登入</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">還沒有帳號？<a href=\"/zh-tw/register/\">立即註冊 ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"導覽路徑\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-tw/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">登入</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-tw/mac-mini/\">Mac mini</a><a href=\"/zh-tw/mac-studio/\">Mac Studio</a><a href=\"/zh-tw/configure/mac-mini/\">自訂規格</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">代管</p><a href=\"/zh-tw/hosting/\">主機代管</a><a href=\"/zh-tw/hosting/apply/\">申請代管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">會員與禮品卡</p><a href=\"/zh-tw/cards/\">所有商品</a><a href=\"/zh-tw/account/?tab=orders#cards\">我的訂單</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">帳號</p><a href=\"/zh-tw/account/\">我的設備</a><a href=\"/zh-tw/login/\">登入</a><a href=\"/zh-tw/register/\">註冊</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支援</p><a href=\"/zh-tw/support/\">技術支援</a><a href=\"/zh-tw/support/\">連線教學</a><a href=\"/zh-tw/support/\">聯絡客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-tw/developers/\">API 文件</a><a href=\"/zh-tw/partners/\">代理合作</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">條款</p><a href=\"/zh-tw/legal/terms/\">服務條款</a><a href=\"/zh-tw/legal/privacy/\">隱私權政策</a><a href=\"/zh-tw/legal/refund/\">退款規則</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是獨立經營的商家，與 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌皆無關聯，也未經其認可或贊助。文中的產品名稱與商標屬於各自的所有人。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();