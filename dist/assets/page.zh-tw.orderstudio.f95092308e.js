(function () {
var DCLogic = MacyunRT.DCLogic;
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
    const L = {"lang": "zh-Hant", "money": "US${n}", "sep": ",", "dec": ".", "blurb_mini": "可選 M4、M6、M5 Pro 晶片", "blurb_studio": "可選 M5 Max、M5 Ultra 晶片", "chip": "{c} 晶片", "tier": "{name} · ${usd} 方案", "tier_full": "{name} · ${usd} 方案", "term1": "月繳", "term3": "季繳", "term6": "半年繳", "term12": "年繳", "off": "{z} 折", "pay_alipay": "支付寶", "pay_alipay_sub": "掃描 QR Code 或開啟 App 付款", "pay_wechat": "微信支付", "pay_wechat_sub": "用微信掃描 QR Code 付款", "cpu": "{n} 核心 CPU", "gpu": "{n} 核心 GPU", "mem": "{n}GB 統一記憶體", "ssd": "{s} SSD 儲存裝置", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n} 個月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "{p}/月起", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} 起", "variant": "{cpu}、{gpu}", "needs": "須搭配 {gpu}", "none": "不需要", "none_sub": "不加購", "official": "官方定價 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "平均 {p}/月", "short": "{chip} · {mem} · {ssd}", "line": "{chip}，{cpu}、{gpu}，{mem}，{ssd}。放在柬埔寨金邊機房，附獨享家用寬頻和獨立 IP。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "停權包賠", "guard_sub": "限本機寫程式使用。訂閱期間被停權，48 小時內免費補同方案新帳號。", "guard_name": "{name}（含停權包賠）", "stock_in": "現貨 · 付款後自動開通", "stock_pre": "預訂 · 72 小時內開通", "stock_unknown": "現貨立即開通 · 預訂 72 小時內", "cny": "人民幣 {n} 元", "pay_cny": "以{method}支付 {cny} · 1 美元 = {rate} 人民幣", "pay_via": "以{method}付款", "notify_to": "開通通知和帳單會寄到你的帳號信箱 {email}。", "notify_account": "開通通知和帳單會寄到你的帳號信箱。", "promo_apply": "使用", "promo_checking": "驗證中…", "promo_applied": "已使用折扣碼 {code}", "promo_remove": "移除", "promo_row": "折扣碼 {code}", "promo_invalid": "這組折扣碼無效，請確認後重新輸入。", "promo_expired": "這組折扣碼已過期。", "promo_not_started": "這組折扣碼還沒開始使用。", "promo_used_up": "這組折扣碼已經被用完了。", "promo_wrong_model": "這組折扣碼不適用目前的機型。", "promo_min_months": "這組折扣碼需要選擇更長的租期才能使用。", "promo_new_only": "這組折扣碼只限新租，不能用於續約。", "promo_already_used": "你已經用過這組折扣碼了。", "submit": "送出訂單並付款", "pay_usdt": "加密貨幣", "pay_usdt_sub": "以 USDT 付款，可選多條網路", "pay_balance": "帳號餘額", "pay_balance_sub": "可用 {n}", "pay_usdt_line": "以加密貨幣支付等值 {usd} 的 USDT", "pay_balance_line": "從帳號餘額扣除 {usd}", "member_row": "專屬折扣", "member_ai_row": "AI 訂閱專屬折扣", "err_email_unavailable": "這個信箱不能用來免註冊購買。請換一個信箱，或登入後再下單。", "err_guest_unpaid": "這個信箱有太多尚未付款的訂單。請先付款，或等它們逾時自動取消後再下單。", "err_signed_in": "你已經登入了，請重新整理頁面後再下單。", "tab1": "我的設備", "tab2": "訂單紀錄", "tab3": "帳號設定", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "前往付款", "act_progress": "查看進度", "act_reorder": "重新下單", "show": "顯示", "hide": "隱藏", "copy": "複製", "copied": "已複製", "code_get": "取得驗證碼", "err_generic": "發生了一點問題，請稍後再試。", "err_network": "網路連線失敗，請檢查網路後再試。", "err_bad_request": "填寫的資料有誤，請檢查後再試。", "err_bad_email": "請輸入有效的電子郵件地址。", "err_bad_login": "電子郵件或密碼不正確。", "err_disabled": "這個帳號已被停用，請聯絡客服。", "err_too_many": "操作太頻繁了，請等幾分鐘再試。", "err_code_wrong": "驗證碼不正確。", "err_code_expired": "驗證碼已失效，請重新取得。", "err_code_format": "請輸入信件中的 6 位數驗證碼。", "err_email_taken": "這個電子郵件已經註冊過了，可以直接登入。", "err_weak_password": "密碼至少 8 個字元，並且要同時包含英文字母和數字。", "err_pw_mismatch": "兩次輸入的密碼不一致。", "err_bad_password": "目前的密碼不正確。", "err_agree": "請先勾選同意服務條款、退款規則和隱私權政策。", "err_agree_terms": "請先勾選同意服務條款和隱私權政策。", "err_fill": "請把資料填寫完整。", "err_login_required": "請先登入。", "err_pay_unavailable": "目前暫時無法付款，請稍後再試或聯絡客服。", "err_too_many_unpaid": "你有太多未付款的訂單，請先付款或取消其中幾筆。", "err_bad_pay_method": "這個付款方式暫時無法使用，請換一種。", "err_not_unpaid": "這筆訂單已經不是待付款狀態，請重新整理頁面。", "err_cannot_renew": "這台設備目前無法續約，請聯絡客服。", "err_not_found": "找不到相關資料，請重新整理頁面。", "submitting": "送出中…", "loading": "載入中…", "login_title": "登入", "login_sub": "管理你的設備和訂單。", "sign_in": "登入", "register": "註冊", "renew": "續約", "reset_title": "重設密碼", "reset_sub": "用電子郵件收到的驗證碼設定新密碼。", "signing_in": "登入中…", "reset_go": "重設密碼並登入", "code_again": "重新取得（{n} 秒）", "code_sent_to": "驗證碼已寄到 {email}，10 分鐘內有效。", "st_running": "運作中", "st_preorder": "預訂中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "獨立 IP 位址", "row_ssh_user": "SSH 使用者名稱", "row_ssh_password": "SSH 密碼", "row_ssh": "SSH 指令", "row_uu_code": "UU 遠程 裝置代碼", "row_uu_password": "UU 遠程 連線密碼", "row_sun_id": "向日葵 識別碼", "row_sun_code": "向日葵 驗證碼", "ai_active": "已開通", "ai_pending": "開通中", "pending_note": "已收到款項。這個配置暫時沒有現貨，我們會在 {time} 前為你開通。開通後這裡會顯示連線資訊，同時寄信通知你。", "expired_note": "租期已於 {date} 到期。在資料保留期間內續約，就能恢復使用。", "order_line": "訂單 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金邊機房", "renew_close": "收合", "renew_go": "前往付款 · {total}", "renew_note": "續約 {months}，從目前的到期日往後延，機器和資料都不變。", "renew_tag": "續約", "pw_saved": "密碼已更新，其他裝置上的登入都已登出。", "tab_tickets": "工單", "new_ticket": "新增工單", "cancel": "取消", "no_device": "與特定設備無關", "no_device_sub": "帳號、付款或其他問題", "cat_connect": "無法連線", "cat_network": "網路與速度", "cat_hardware": "硬體或系統故障", "cat_ai": "AI 訂閱", "cat_billing": "帳單與續約", "cat_other": "其他問題", "st_t_open": "處理中", "st_t_answered": "已回覆", "st_t_closed": "已關閉", "ticket_meta": "工單 {no} · 更新於 {time}", "who_me": "你", "who_staff": "MacYun 技術支援", "colon": "：", "view_thread": "查看對話", "hide_thread": "收合", "reply_label": "回覆", "reply_hint": "補充狀況，或回答技術支援的問題", "reply_send": "送出回覆", "close_ticket": "關閉工單", "closed_note": "這張工單已關閉。如果問題又出現，直接在下方回覆，工單就會重新開啟。", "ticket_send": "送出工單", "ticket_sent": "工單已送出。我們處理後會寄信通知你，你也可以隨時回到這裡查看。", "err_ticket_short": "請把問題描述得具體一點。", "err_ticket_cat": "請選擇問題類型。", "err_too_many_tickets": "你還有很多未關閉的工單，請先關閉已經解決的。", "sample_q1": "從今天早上開始，SSH 連線很慢，下載速度大概只有平常的一半。", "sample_a1": "找到原因了：機房上游線路今天早上有一段壅塞，現在已經恢復。麻煩你再測一次，如果還是很慢，直接回覆這張工單。", "sample_q2": "ChatGPT Pro 登入時顯示帳號需要驗證，可以幫忙處理嗎？", "sample_a2": "已經在你的機器上重新完成驗證，現在可以正常使用了。這張工單我們先關閉，有問題隨時回覆。", "tab_balance": "餘額", "tab_api": "API", "w_note_plain": "下單和續約時選「帳號餘額」，就會從這裡扣款。", "w_note_credit": "餘額不足時，可以先用信用額度開機。欠款需要在 {days} 天內儲值補齊。", "w_debt": "目前欠款 {amount}，請在 {date} 前儲值補齊。", "w_overdue": "欠款 {amount} 已超過補款期限（{date}）。補齊前不能開通新機器或續約，正在使用的機器不受影響。", "w_topup": "前往付款", "w_topup_go": "前往付款 · {amount}", "w_note_alipay": "支付寶依 1 美元 = {rate} 人民幣換算付款。", "w_note_usdt": "以 USDT 依美元金額等值付款，可以在收銀台選擇網路。", "w_custom": "其他金額", "w_paid": "儲值已到帳，餘額已更新。", "w_waiting": "正在確認付款。到帳後餘額會自動更新，你可以先離開這個頁面。", "w_dev": "模擬付款（開發模式）", "k_topup": "儲值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "調整", "t_order": "訂單 {no}", "more": "顯示更早的紀錄", "sample_adjust": "網路故障補償", "sample_key": "CI 建置伺服器", "api_apply": "送出申請", "api_rejected": "上次的申請沒有通過，補充說明後可以重新送出。", "api_review_note": "審核說明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "唯讀", "scope_read_sub": "查詢帳號、規格、訂單和設備，看不到機器密碼", "scope_trade": "交易", "scope_trade_sub": "還能下單、續約，並讀取連線資訊", "key_meta": "建立於 {created} · {used}", "key_used": "最近使用 {time}，來自 {ip}", "key_unused": "尚未使用", "key_ips": "IP 白名單：{ips}", "key_any_ip": "不限 IP", "key_create": "建立金鑰", "key_revoke": "撤銷", "key_revoke_confirm": "撤銷後，使用這組金鑰的程式會立即無法呼叫。確定要撤銷嗎？", "key_done": "我已保存", "keys_left": "還可以建立 {n} 組", "err_bad_amount": "請輸入 10 到 10,000 之間的整數金額（美元）。", "err_insufficient_funds": "餘額和可用額度不足以支付這筆訂單，請先儲值，或改用其他付款方式。", "err_account_overdue": "帳號欠款已逾期，儲值補齊後才能開通新機器或續約。", "err_use_case_short": "請把用途寫得具體一點，至少 20 個字。", "err_already_applied": "你已經送出申請了，請等候審核結果。", "err_api_closed": "目前暫不受理新的 API 申請。", "err_api_suspended": "你的 API 權限已停用，請聯絡客服。", "err_api_not_approved": "API 權限尚未開通。", "err_too_many_keys": "有效金鑰已達上限，請先撤銷不用的金鑰。", "err_key_name": "請幫金鑰取個名稱。", "err_bad_ip": "IP 白名單裡有無法辨識的位址，請檢查格式。", "autorenew_on": "開啟自動續約", "autorenew_off": "關閉自動續約", "autorenew_note": "自動續約已開啟：到期前 2 天從帳戶餘額續約 1 個月。餘額不足時我們會寄信提醒。", "self_title": "維護", "self_reboot": "重新啟動", "self_reset": "重設系統", "self_reset_close": "取消重設", "self_idle": "卡住或連不上時，可以在這裡自行重新啟動這台 Mac。", "self_reboot_running": "正在重新啟動，大約 2 分鐘後就能重新連線。", "self_reset_running": "正在重設，大約需要 10 分鐘。完成後連線密碼會更新，我們也會寄信通知你。", "self_done_reboot": "已於 {time} 重新啟動。", "self_done_reset": "已於 {time} 重設，連線密碼已更新。", "self_failed": "{time} 的操作沒有完成。我們已收到通知，會盡快處理。", "self_offline": "這台 Mac 目前聯繫不上，我們已收到通知。恢復後，離線的時間會自動補進你的租期。", "self_unavailable": "這台 Mac 暫不支援自助重新啟動與重設，需要時請提交工單。", "self_old": "管理程式正在更新，請幾分鐘後再試。", "reset_warn": "重設會刪除這台 Mac 上你的使用者帳號，以及其中所有的檔案與 App 設定，換成一個全新的帳號；登入密碼和遠端連線密碼都會更換。刪除後無法復原，請先備份需要的檔案。macOS 和預先安裝的軟體會保留。", "reset_erase": "確認重設並刪除所有資料", "reboot_confirm": "現在重新啟動這台 Mac？正在執行的程式會被關閉。", "comp_line": "{time}：離線約 {minutes} 分鐘，已補償 {hours} 小時租期。", "comp_manual": "{time}：已為你延長 {hours} 小時租期。", "receipt": "收據", "bill_saved": "開立資訊已儲存，之後開立的收據會使用新的資訊。", "err_captcha_failed": "人機驗證沒有通過，請再試一次。", "err_machine_offline": "這台 Mac 目前聯繫不上，暫時無法操作。我們已收到通知。", "err_job_running": "上一次重新啟動或重設還沒完成，請稍候。", "err_locked": "租期已結束，續約後才能操作。", "err_inactive": "這台裝置目前沒有在使用中。", "err_no_agent": "這台 Mac 不支援自助操作，請提交工單。", "err_agent_old": "管理程式正在更新，請幾分鐘後再試。", "err_webhook_https_only": "Webhook 網址需要以 https:// 開頭。", "err_webhook_bad_url": "這個網址無法用作 Webhook。", "err_webhook_private_address": "Webhook 網址必須是公開網路位址，不能是內網或本機位址。", "err_webhook_unresolvable": "這個網域無法解析，請檢查網址。", "err_webhook_limit": "最多只能新增 5 個網址，請先刪除一個。", "wh_all": "全部事件", "wh_all_sub": "日後新增的事件也會推送", "wh_add": "新增網址", "wh_test": "傳送測試", "wh_delete": "刪除", "wh_enable": "重新啟用", "wh_last_ok": "最近一次成功送達：{time}", "wh_never": "還沒有成功送達過", "wh_fail": "最近的錯誤：{error}", "wh_off": "已停用：{why}", "wh_left": "還可以新增 {n} 個網址", "wh_test_sent": "已傳送測試事件，幾秒內送達。", "wh_delete_confirm": "刪除這個網址？之後的事件不會再推送給它。", "wh_secret_title": "簽章金鑰", "wh_secret_note": "這是唯一一次顯示完整金鑰，請現在複製保存。用它驗證每個請求標頭中的 Macyun-Signature。", "ev_order_paid": "訂單付款成功", "ev_device_ready": "機器已開通", "ev_device_renewed": "續約完成", "ev_device_expiring": "即將到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "機器已收回", "ev_device_compensated": "故障補償", "ev_device_reset": "重設完成", "ev_order_refunded": "訂單退款", "otp_note": "這個帳號已開啟兩步驟驗證。請輸入驗證器 App 裡的 6 位數字；手機不在身邊時，也可以輸入一組復原碼。", "err_otp_required": "請輸入兩步驟驗證碼。", "err_bad_otp": "驗證碼不正確或已經用過。請輸入驗證器 App 裡新出現的 6 位數字，或一組還沒用過的復原碼。", "skip_content": "跳至主要內容", "code_example": "程式碼範例", "script_unavailable": "此功能需要載入指令碼。請重新整理頁面，或聯絡支援。", "retry": "重試", "status_unavailable": "暫時無法取得最新狀態。", "checking_payment": "正在確認付款。若已付款，請稍後重試查詢。", "confirm_payment": "確認本次應付金額：{amount}。", "price_changed": "目前報價已變更。請再次提交以查看並確認最新金額。", "billing_duplicate_unknown": "暫時無法確認操作結果。請重試目前操作，或先查看你的訂單與餘額。"};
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
    const s = this.state || {};
    const size = (gb) => (gb >= 1024 ? fmt(L.size_tb, { n: gb / 1024 }) : fmt(L.size_gb, { n: gb }));
    const C = (c) => cap(fmt(L.chip, { c }));
    // Prices come from tools/prices.json, in US cents per month. A machine rents for its Apple US price / 10;
    // an option costs its Apple upgrade price / 10. AI subscriptions are added at the provider's own monthly price.
    const P = MacyunRT.prices({"mac": [{"model": "Mac mini", "first": 1, "chips": [{"chip": "M4", "base": 9990, "variants": [[10, 10, 0]], "memory": [[16, 0], [24, 4000]], "storage": [[256, 0], [512, 4000]]}, {"chip": "M6", "base": 11900, "variants": [[12, 12, 0]], "memory": [[16, 0], [24, 4000], [32, 8000]], "storage": [[256, 0], [512, 4000], [1024, 10000], [2048, 20000]]}, {"chip": "M5 Pro", "base": 19900, "variants": [[15, 16, 0], [18, 20, 2000]], "memory": [[24, 0], [48, 12000], [64, 20000]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}]}, {"model": "Mac Studio", "first": 0, "chips": [{"chip": "M5 Max", "base": 29900, "variants": [[18, 32, 0], [18, 40, 6000]], "memory": [[36, 0, [0]], [48, 0, [1]], [64, 8000, [1]], [128, 40000, [1]]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}, {"chip": "M5 Ultra", "base": 59900, "variants": [[30, 64, 0], [36, 80, 13000]], "memory": [[96, 0], [256, 80000], [512, 310000, [1]]], "storage": [[1024, 0], [2048, 10000], [4096, 30000], [8192, 70000], [16384, 150000]]}]}], "ai": {"gpt": [{"brand": "ChatGPT", "name": "Pro", "split": true, "official": 10000, "price": 10000, "guard": 5000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 20000, "price": 20000, "guard": 10000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 50000, "price": 50000, "guard": 25000}], "claude": [{"brand": "Claude", "name": "Pro", "split": false, "official": 2000, "price": 3000, "guard": 1000}, {"brand": "Claude", "name": "Max", "split": false, "official": 10000, "price": 15000, "guard": 5000}, {"brand": "Claude", "name": "Ultra", "split": false, "official": 20000, "price": 30000, "guard": 10000}], "gemini": [{"brand": "Google", "name": "AI Pro", "split": false, "official": 1999, "price": 1999, "guard": 1000}, {"brand": "Google", "name": "AI Ultra 5x", "split": false, "official": 9999, "price": 9999, "guard": 5000}, {"brand": "Google", "name": "AI Ultra 20x", "split": false, "official": 19999, "price": 19999, "guard": 10000}]}, "terms": [[1, 1], [3, 0.95], [6, 0.9], [12, 0.85]]}, this);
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
    const aiData = ['gpt', 'claude', 'gemini'].map((key) => ({ key, tiers: P.ai[key].map(tier) }));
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

    const startIdx = Math.max(0, catalog.findIndex((p) => p.name === (this.props.start ?? 'Mac Studio')));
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
      location.href = '/zh-tw/login/?next=' + encodeURIComponent(location.pathname);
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
                                                                                         contact: val('im'), note: val('memo'), lang: L.lang, email, captcha })).then((r) => {
        if (!r.ok) { failed(r); return; }
        MacyunRT.guestSave(r.data.no, r.data.token);
        location.href = r.data.pay_url || ('/zh-tw/order-status/?no=' + encodeURIComponent(r.data.no));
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
        location.href = r.data.pay_url || ('/zh-tw/orders/?no=' + encodeURIComponent(r.data.no));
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
      aiGpt: aiList(0),
      aiClaude: aiList(1),
      aiGemini: aiList(2),
      gGpt: guardOf(0),
      gClaude: guardOf(1),
      gGemini: guardOf(2),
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

MacyunRT.mount(Component, {"start": "Mac Studio", "stock": "in", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主要導覽\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-tw/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"選單\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-tw/mac-mini/\">Mac mini</a>\n<a href=\"/zh-tw/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-tw/hosting/\">主機代管</a>\n<a href=\"/zh-tw/cards/\">會員與點數卡<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-tw/support/\">技術支援</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-tw/account/\">我的設備</a>\n<a class=\"gn-login\" href=\"/zh-tw/login/\">登入</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"帳號選單\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-tw/account/?tab=overview\">帳號總覽</a>\n<a href=\"/zh-tw/account/?tab=devices\">我的設備</a>\n<a href=\"/zh-tw/account/?tab=orders\">訂單紀錄</a>\n<a href=\"/zh-tw/account/?tab=orders#cards\">會員與點數卡訂單</a>\n<a href=\"/zh-tw/account/?tab=balance\">餘額</a>\n<a href=\"/zh-tw/account/?tab=tickets\">工單</a>\n<a href=\"/zh-tw/account/?tab=settings\">帳號設定</a>\n<button type=\"button\" class=\"gn-out\">登出</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#configure/mac-studio/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header class=\"cfg-config-header cfg-shell cfg-price\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">自訂規格</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 56px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">租用 {{sum.product}}</h1>\n</header>\n\n<div class=\"cfg-topbar\">\n<div class=\"cfg-topbar-inner cfg-shell\">\n<p class=\"cfg-topbar-model\">{{sum.product}}</p>\n<div class=\"cfg-topbar-price\">\n<p>{{sum.monthly}}<span> /月</span></p>\n<p class=\"cfg-topbar-note\">目前規格的月費，含電費與網路</p>\n</div>\n</div>\n</div>\n\n<section class=\"cfg-layout cfg-shell\">\n<section class=\"cfg-gallery\" data-configurator-gallery data-gallery-model=\"{{sum.product}}\" aria-label=\"產品圖片\">\n<div class=\"cfg-gallery-media\"><div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"front\"><img src=\"/assets/gallery/mini-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/mini-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/mini-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 頂部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"setup\" hidden><img src=\"/assets/gallery/mini-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 搭配顯示器\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"front\"><img src=\"/assets/gallery/studio-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/studio-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/studio-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 頂部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"bottom\" hidden><img src=\"/assets/gallery/studio-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 底部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"chatgpt\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">ChatGPT</p><img src=\"/assets/gallery/ai-chatgpt.jpg\" width=\"1600\" height=\"1025\" alt=\"ChatGPT\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"claude\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Claude</p><img src=\"/assets/gallery/ai-claude.jpg\" width=\"1600\" height=\"1025\" alt=\"Claude\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"gemini\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Gemini</p><img src=\"/assets/gallery/ai-gemini.jpg\" width=\"1600\" height=\"1025\" alt=\"Gemini\" loading=\"lazy\" decoding=\"async\"></div></div>\n<div class=\"cfg-gallery-controls\">\n<button type=\"button\" data-gallery-toggle data-gallery-play=\"播放圖片\" data-gallery-pause=\"暫停輪播\" aria-label=\"暫停輪播\"></button>\n<button type=\"button\" data-gallery-step=\"-1\" aria-label=\"上一張圖片\" disabled><span aria-hidden=\"true\">‹</span></button>\n<div class=\"cfg-gallery-dots\" data-gallery-dots></div>\n<button type=\"button\" data-gallery-step=\"1\" aria-label=\"下一張圖片\"><span aria-hidden=\"true\">›</span></button>\n</div>\n<p class=\"cfg-gallery-status\" data-gallery-status aria-live=\"polite\"></p>\n</section>\n<div class=\"cfg-options\">\n<section aria-labelledby=\"g-prod\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-prod\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>機型</span> <span style=\"color: #86868b\">想租哪一款？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{products}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-chip\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-chip\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>晶片</span> <span style=\"color: #86868b\">選一款效能合用的</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{chips}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<sc-if value=\"{{hasVariants}}\" hint-placeholder-val=\"{{ false }}\">\n<section aria-labelledby=\"g-core\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-core\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>處理器</span> <span style=\"color: #86868b\">需要幾個核心？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{variants}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</sc-if>\n\n<section aria-labelledby=\"g-mem\" data-gallery-section=\"hardware\" data-gallery-view=\"top\">\n<h2 id=\"g-mem\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>記憶體</span> <span style=\"color: #86868b\">需要多大的統一記憶體？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{mems}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" disabled=\"{{o.off}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ssd\" data-gallery-section=\"hardware\" data-gallery-view=\"rear\">\n<h2 id=\"g-ssd\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>儲存空間</span> <span style=\"color: #86868b\">需要多大的 SSD 儲存裝置？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{ssds}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ai\" data-gallery-section=\"ai\" data-gallery-view=\"chatgpt\">\n<h2 id=\"g-ai\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>AI 訂閱</span> <span style=\"color: #86868b\">要不要一起開通？</span></h2>\n<p style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73\">可選。訂閱由我們直接在你的機器上開通，每家可選一個方案；選好方案後，還可以加購停權包賠。</p>\n<section aria-labelledby=\"g-ai-chatgpt\" data-gallery-section=\"ai\" data-gallery-view=\"chatgpt\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-chatgpt\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">ChatGPT <span style=\"font-weight: 400; color: #6e6e73\">OpenAI</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiGpt}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gGpt.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gGpt.on}}\" onClick=\"{{gGpt.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gGpt.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gGpt.box}}; background: {{gGpt.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gGpt.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gGpt.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gGpt.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gGpt.price}}</span>\n</button>\n</sc-if>\n</section>\n<section aria-labelledby=\"g-ai-claude\" data-gallery-section=\"ai\" data-gallery-view=\"claude\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-claude\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Claude <span style=\"font-weight: 400; color: #6e6e73\">Anthropic</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiClaude}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gClaude.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gClaude.on}}\" onClick=\"{{gClaude.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gClaude.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gClaude.box}}; background: {{gClaude.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gClaude.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gClaude.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gClaude.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gClaude.price}}</span>\n</button>\n</sc-if>\n</section>\n<section aria-labelledby=\"g-ai-gemini\" data-gallery-section=\"ai\" data-gallery-view=\"gemini\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-gemini\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Gemini <span style=\"font-weight: 400; color: #6e6e73\">Google</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiGemini}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gGemini.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gGemini.on}}\" onClick=\"{{gGemini.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gGemini.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gGemini.box}}; background: {{gGemini.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gGemini.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gGemini.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gGemini.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gGemini.price}}</span>\n</button>\n</sc-if>\n</section>\n<p style=\"margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73\">只想買會員，不租 Mac？<a href=\"/zh-tw/cards/\">單獨購買 ›</a></p>\n</section>\n\n<section aria-labelledby=\"g-term\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-term\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>租期</span> <span style=\"color: #86868b\">租得越久，月費越低</span></h2>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{terms}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 96px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n</section>\n\n<div class=\"cfg-shell cfg-benefits-wrap\"><ul class=\"cfg-benefits\" style=\"padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; font-size: 12px; line-height: 1.33; line-height: 1.4; color: #6e6e73\">\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">獨享實體機</span>放在金邊機房</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M3 11.5 12 4l9 7.5\"/><path d=\"M5.5 10v9.5h13V10\"/><path d=\"M9 15.2a4.3 4.3 0 0 1 6 0M10.6 17.2a2 2 0 0 1 2.8 0\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">獨享寬頻，獨立 IP</span>電費與網路全包</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">自動開通</span><span style=\"color: {{stockInk}}\">{{stockText}}</span></span></li>\n</ul></div>\n\n<section id=\"summary\" aria-labelledby=\"sum-h\" style=\"background: #f5f5f7; padding: 88px 0 104px\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<h2 id=\"sum-h\" style=\"font-size: clamp(32px, 4.2vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">你的 {{sum.product}}，選好了</h2>\n<p style=\"margin-top: 14px; max-width: 760px; font-size: 21px; line-height: 1.38; color: #6e6e73; text-wrap: pretty\">{{sum.line}}</p>\n<div style=\"margin-top: 52px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px\">\n<section aria-labelledby=\"g-contact\">\n<h3 id=\"g-contact\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>聯絡方式</span> <span style=\"color: #6e6e73\">有事要怎麼聯絡你？</span></h3>\n<div style=\"margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px\">\n<sc-if value=\"{{memberMode}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245\">{{notify}}</p></sc-if>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"gmail\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"gmail\">電子郵件</label>\n</div></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"im\" type=\"text\" placeholder=\"方便我們即時聯絡你\">\n<label for=\"im\">微信 ID 或 Telegram</label>\n</div>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"flex: 1 1 100%; margin-top: -4px; font-size: 14px; line-height: 1.43; color: #424245\">不用註冊也能買。付款後我們會寄信到這個信箱，用它註冊（已有帳號直接登入）就能在「我的設備」查看連線資訊。</p></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 100%\">\n<textarea id=\"memo\" rows=\"3\" placeholder=\"例如：希望預先安裝的軟體，或對系統版本的要求\"></textarea>\n<label for=\"memo\">備註 <span>（選填）</span></label>\n</div>\n</div>\n</section>\n<section aria-labelledby=\"g-pay\">\n<h3 id=\"g-pay\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>付款方式</span> <span style=\"color: #6e6e73\">選一種你常用的</span></h3>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{pays}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n<aside class=\"config-summary\" aria-labelledby=\"sum-card\" style=\"flex: 1 1 400px; min-width: 0; background: #fff; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h3 id=\"sum-card\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">訂單摘要</h3>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">機型</dt><dd style=\"text-align: right\">{{sum.product}} · {{sum.chip}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">處理器</dt><dd style=\"text-align: right\">{{sum.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">記憶體</dt><dd style=\"text-align: right\">{{sum.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">儲存空間</dt><dd style=\"text-align: right\">{{sum.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">機房與網路</dt><dd style=\"text-align: right\">柬埔寨金邊 · 獨享 1G 寬頻 · 獨立 IP</dd></div>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 訂閱</dt><dd style=\"text-align: right\">{{sum.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">租期</dt><dd style=\"text-align: right\">{{sum.term}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">開通</dt><dd style=\"text-align: right; color: {{stockInk}}\">{{sum.delivery}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed; border-top-color: #d2d2d7; margin-top: 8px\"><dt style=\"flex: none; color: #6e6e73\">機器月租 × 月數</dt><dd style=\"text-align: right\">{{sum.machine}} × {{sum.months}}</dd></div>\n<sc-if value=\"{{sum.hasSave}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">租期優惠</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.save}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 訂閱 × 月數</dt><dd style=\"text-align: right\">{{sum.aiMonthly}} × {{sum.months}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">應付總額</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{sum.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{sum.payLine}}</p>\n<div style=\"margin-top: 24px; padding-top: 20px; border-top: 1px solid #e8e8ed\">\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"promo\" type=\"text\" autocomplete=\"off\" autocapitalize=\"characters\" spellcheck=\"false\" style=\"text-transform: uppercase; letter-spacing: 0.02em\" placeholder=\" \">\n<label for=\"promo\">折扣碼 <span>（選填）</span></label>\n<span class=\"ff-size\" aria-hidden=\"true\">折扣碼 <span>（選填）</span></span>\n</div>\n<button type=\"button\" onClick=\"{{applyPromo}}\">{{promoBtn}}</button>\n</div>\n<sc-if value=\"{{promoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #1d7a36\">{{promoApplied}} <button type=\"button\" onClick=\"{{removePromo}}\" style=\"min-height: 32px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 12px\">{{promoRemove}}</button></p>\n</sc-if>\n<sc-if value=\"{{hasPromoNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #b3261e\">{{promoNote}}</p>\n</sc-if>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #6e6e73\">折扣碼只折抵機器租金，不折抵 AI 訂閱和停權包賠。</p>\n</div>\n<div style=\"margin-top: 24px; display: flex; align-items: flex-start; gap: 10px\">\n<input id=\"agree\" type=\"checkbox\" onClick=\"{{agreed}}\" style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"agree\" style=\"font-size: 12px; line-height: 1.67; color: #424245\">我已閱讀並同意<a href=\"/zh-tw/legal/terms/\">服務條款</a>、<a href=\"/zh-tw/legal/refund/\">退款規則</a>和<a href=\"/zh-tw/legal/privacy/\">隱私權政策</a>。</label>\n</div>\n<sc-if value=\"{{sample}}\" hint-placeholder-val=\"{{ true }}\">\n<a class=\"btn lg\" href=\"/zh-tw/orders/\" style=\"margin-top: 20px\">送出訂單並付款</a>\n</sc-if>\n<sc-if value=\"{{live}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" class=\"btn lg\" onClick=\"{{submit}}\" disabled=\"{{submitDisabled}}\" style=\"margin-top: 20px\">{{submitText}}</button>\n<sc-if value=\"{{paymentNotice}}\"><p role=\"status\" style=\"margin-top: 12px\">{{paymentNotice}}</p></sc-if>\n<sc-if value=\"{{retryOptions}}\"><button type=\"button\" class=\"btn2\" style=\"margin-top: 12px\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p>\n</sc-if>\n<p style=\"margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73\">有現貨的配置付款後自動開通，連線資訊會立即顯示在「我的設備」中；暫時沒有現貨的為預訂，72 小時內開通，開通後會寄信通知你。</p>\n<p style=\"margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; font-size: 12px; line-height: 1.5; color: #6e6e73\">已有帳號？<a href=\"/zh-tw/login/\">登入</a>後下單，還能用帳號餘額付款。沒有帳號也能直接購買，或先<a href=\"/zh-tw/register/\">註冊</a>。</p>\n</aside>\n</div>\n</div>\n</section>\n\n<div class=\"bb\" role=\"region\" aria-label=\"訂單摘要\">\n<div class=\"bb-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<p class=\"bb-cfg\">{{sum.short}}</p>\n<div class=\"bb-buy\">\n<p class=\"bb-price\">{{sum.monthly}}<span> /月</span></p>\n<a class=\"btn\" href=\"#summary\">繼續</a>\n</div>\n</div>\n</div>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<p style=\"padding-bottom: 16px\">可選規格與月租以本頁顯示為準。AI 訂閱由各家官方服務提供，使用時須遵守其使用條款。</p>\n<ol aria-label=\"導覽路徑\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-tw/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/zh-tw/mac-studio/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">Mac Studio</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">自訂規格</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-tw/mac-mini/\">Mac mini</a><a href=\"/zh-tw/mac-studio/\">Mac Studio</a><a href=\"/zh-tw/configure/mac-mini/\">自訂規格</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">代管</p><a href=\"/zh-tw/hosting/\">主機代管</a><a href=\"/zh-tw/hosting/apply/\">申請代管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">會員與點數卡</p><a href=\"/zh-tw/cards/\">所有商品</a><a href=\"/zh-tw/account/?tab=orders#cards\">我的訂單</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">帳號</p><a href=\"/zh-tw/account/\">我的設備</a><a href=\"/zh-tw/login/\">登入</a><a href=\"/zh-tw/register/\">註冊</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支援</p><a href=\"/zh-tw/support/\">技術支援</a><a href=\"/zh-tw/support/\">連線教學</a><a href=\"/zh-tw/support/\">聯絡客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-tw/developers/\">API 文件</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">條款</p><a href=\"/zh-tw/legal/terms/\">服務條款</a><a href=\"/zh-tw/legal/privacy/\">隱私權政策</a><a href=\"/zh-tw/legal/refund/\">退款規則</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是獨立經營的設備租用與代管服務，與 Apple、OpenAI、Anthropic、Google 皆無關聯，也未經其認可或贊助。文中的產品名稱與商標屬於各自的所有人。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#configure/mac-studio/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();