(function () {
var DCLogic = MacyunRT.DCLogic;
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
        location.href = MacyunRT.guestToken(this.no) ? '/zh-tw/order-status/?no=' + encodeURIComponent(this.no)
          : '/zh-tw/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
        if (r.status === 401) { location.href = '/zh-tw/login/?next=' + encodeURIComponent(location.pathname + location.search); return; }
        this.setState({ busy: false, err: this.err(r.data.error) });
        if (this.nextCheck) this.load();
        return;
      }
      then(r.data);
    });
  }
  renderVals() {
    const L = {"lang": "zh-Hant", "money": "US${n}", "sep": ",", "dec": ".", "amount_paid": "實付金額", "title_pending": "等待付款", "sub_pending": "請在 30 分鐘內完成付款。逾時訂單會自動取消。", "amount_due": "應付金額", "foot_pending": "已經付款了？收到付款結果後，頁面會自動更新。", "state_todo": "等待中", "step1": "送出訂單", "step2": "完成付款", "step3": "開通", "step4": "交付使用", "eyebrow": "訂單 {no}", "eyebrow_plain": "訂單", "title_loading": "正在載入訂單", "title_missing": "找不到這筆訂單", "not_found": "請確認連結是否完整，或到「我的設備」的訂單紀錄查看。", "title_delivered": "你的 Mac 已經開通", "sub_delivered": "連線資訊已經顯示在「我的設備」中，我們也寄了信通知你。", "foot_delivered": "租期從今天開始計算。到期前可以在「我的設備」續約。", "title_pre": "付款成功，已為你預訂", "sub_pre": "這個配置暫時沒有現貨，我們會在 {time} 前為你開通，開通後立刻寄信通知你。", "foot_pre": "租期從開通當天開始計算，等待的時間不計入租期。", "title_cancelled": "訂單已取消", "sub_cancelled": "這筆訂單沒有付款，已經取消，不會產生任何費用。需要的話可以重新下單。", "title_refunded": "訂單已退款", "sub_refunded": "款項會依原付款方式退回，入帳時間以付款服務為準。", "state_cancelled": "已取消", "state_pre": "預訂中，最晚 {time} 前開通", "state_auto": "已自動開通", "state_refunded": "已退款", "pay_before": "請在 {time} 前完成付款", "act_pay_now": "繼續付款", "act_cancel": "取消訂單", "dev_pay": "模擬付款（開發模式）", "cny_paid": "實付 {cny} · 1 美元 = {rate} 人民幣", "cny_due": "應付 {cny} · 1 美元 = {rate} 人民幣", "usdt_line": "以 USDT 依美元金額付款", "balance_line": "從帳號餘額扣款", "blurb_mini": "可選 M4、M6、M5 Pro 晶片", "blurb_studio": "可選 M5 Max、M5 Ultra 晶片", "chip": "{c} 晶片", "tier": "{name} · ${usd} 方案", "tier_full": "{name} · ${usd} 方案", "term1": "月繳", "term3": "季繳", "term6": "半年繳", "term12": "年繳", "off": "{z} 折", "pay_alipay": "支付寶", "pay_alipay_sub": "掃描 QR Code 或開啟 App 付款", "pay_wechat": "微信支付", "pay_wechat_sub": "用微信掃描 QR Code 付款", "cpu": "{n} 核心 CPU", "gpu": "{n} 核心 GPU", "mem": "{n}GB 統一記憶體", "ssd": "{s} SSD 儲存裝置", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n} 個月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "{p}/月起", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} 起", "variant": "{cpu}、{gpu}", "needs": "須搭配 {gpu}", "none": "不需要", "none_sub": "不加購", "official": "官方定價 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "平均 {p}/月", "short": "{chip} · {mem} · {ssd}", "line": "{chip}，{cpu}、{gpu}，{mem}，{ssd}。放在柬埔寨金邊機房，附獨享家用寬頻和獨立 IP。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "帳號保障", "guard_sub": "訂閱期間帳號被服務商停用，48 小時內免費換一個同方案的新帳號。僅限在這台機器上寫程式使用。", "guard_name": "{name}（含帳號保障）", "stock_in": "現貨 · 付款後自動開通", "stock_pre": "預訂 · 72 小時內開通", "stock_unknown": "現貨立即開通 · 預訂 72 小時內", "cny": "人民幣 {n} 元", "pay_cny": "以{method}支付 {cny} · 1 美元 = {rate} 人民幣", "pay_via": "以{method}付款", "notify_to": "開通通知和帳單會寄到你的帳號信箱 {email}。", "notify_account": "開通通知和帳單會寄到你的帳號信箱。", "promo_apply": "使用", "promo_checking": "驗證中…", "promo_applied": "已使用折扣碼 {code}", "promo_remove": "移除", "promo_row": "折扣碼 {code}", "promo_invalid": "這組折扣碼無效，請確認後重新輸入。", "promo_expired": "這組折扣碼已過期。", "promo_not_started": "這組折扣碼還沒開始使用。", "promo_used_up": "這組折扣碼已經被用完了。", "promo_wrong_model": "這組折扣碼不適用目前的機型。", "promo_min_months": "這組折扣碼需要選擇更長的租期才能使用。", "promo_new_only": "這組折扣碼只限新租，不能用於續約。", "promo_already_used": "你已經用過這組折扣碼了。", "submit": "送出訂單並付款", "pay_usdt": "加密貨幣", "pay_usdt_sub": "以 USDT 付款，可選多條網路", "pay_balance": "帳號餘額", "pay_balance_sub": "可用 {n}", "pay_usdt_line": "以加密貨幣支付等值 {usd} 的 USDT", "pay_balance_line": "從帳號餘額扣除 {usd}", "member_row": "專屬折扣", "member_ai_row": "AI 訂閱專屬折扣", "err_email_unavailable": "這個信箱不能用來免註冊購買。請換一個信箱，或登入後再下單。", "err_guest_unpaid": "這個信箱有太多尚未付款的訂單。請先付款，或等它們逾時自動取消後再下單。", "err_signed_in": "你已經登入了，請重新整理頁面後再下單。", "tab1": "我的設備", "tab2": "訂單紀錄", "tab3": "帳號設定", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "前往付款", "act_progress": "查看進度", "act_reorder": "重新下單", "show": "顯示", "hide": "隱藏", "copy": "複製", "copied": "已複製", "code_get": "取得驗證碼", "err_generic": "發生了一點問題，請稍後再試。", "err_network": "網路連線失敗，請檢查網路後再試。", "err_bad_request": "填寫的資料有誤，請檢查後再試。", "err_bad_email": "請輸入有效的電子郵件地址。", "err_bad_login": "電子郵件或密碼不正確。", "err_disabled": "這個帳號已被停用，請聯絡客服。", "err_too_many": "操作太頻繁了，請等幾分鐘再試。", "err_code_wrong": "驗證碼不正確。", "err_code_expired": "驗證碼已失效，請重新取得。", "err_code_format": "請輸入信件中的 6 位數驗證碼。", "err_email_taken": "這個電子郵件已經註冊過了，可以直接登入。", "err_weak_password": "密碼至少 8 個字元，並且要同時包含英文字母和數字。", "err_pw_mismatch": "兩次輸入的密碼不一致。", "err_bad_password": "目前的密碼不正確。", "err_agree": "請先勾選同意服務條款、退款規則和隱私權政策。", "err_agree_terms": "請先勾選同意服務條款和隱私權政策。", "err_fill": "請把資料填寫完整。", "err_login_required": "請先登入。", "err_pay_unavailable": "目前暫時無法付款，請稍後再試或聯絡客服。", "err_too_many_unpaid": "你有太多未付款的訂單，請先付款或取消其中幾筆。", "err_bad_pay_method": "這個付款方式暫時無法使用，請換一種。", "err_not_unpaid": "這筆訂單已經不是待付款狀態，請重新整理頁面。", "err_cannot_renew": "這台設備目前無法續約，請聯絡客服。", "err_not_found": "找不到相關資料，請重新整理頁面。", "submitting": "送出中…", "loading": "載入中…", "login_title": "登入", "login_sub": "管理你的設備和訂單。", "sign_in": "登入", "register": "註冊", "renew": "續約", "reset_title": "重設密碼", "reset_sub": "用電子郵件收到的驗證碼設定新密碼。", "signing_in": "登入中…", "reset_go": "重設密碼並登入", "code_again": "重新取得（{n} 秒）", "code_sent_to": "驗證碼已寄到 {email}，10 分鐘內有效。", "st_running": "運作中", "st_preorder": "預訂中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "獨立 IP 位址", "row_ssh_user": "SSH 使用者名稱", "row_ssh_password": "SSH 密碼", "row_ssh": "SSH 指令", "row_uu_code": "UU 遠程 裝置代碼", "row_uu_password": "UU 遠程 連線密碼", "row_sun_id": "向日葵 識別碼", "row_sun_code": "向日葵 驗證碼", "ai_active": "已開通", "ai_pending": "開通中", "pending_note": "已收到款項。這個配置暫時沒有現貨，我們會在 {time} 前為你開通。開通後這裡會顯示連線資訊，同時寄信通知你。", "expired_note": "租期已於 {date} 到期。在資料保留期間內續約，就能恢復使用。", "order_line": "訂單 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金邊機房", "renew_close": "收合", "renew_go": "前往付款 · {total}", "renew_note": "續約 {months}，從目前的到期日往後延，機器和資料都不變。", "renew_tag": "續約", "pw_saved": "密碼已更新，其他裝置上的登入都已登出。", "tab_tickets": "工單", "new_ticket": "新增工單", "cancel": "取消", "no_device": "與特定設備無關", "no_device_sub": "帳號、付款或其他問題", "cat_connect": "無法連線", "cat_network": "網路與速度", "cat_hardware": "硬體或系統故障", "cat_ai": "AI 訂閱", "cat_billing": "帳單與續約", "cat_other": "其他問題", "st_t_open": "處理中", "st_t_answered": "已回覆", "st_t_closed": "已關閉", "ticket_meta": "工單 {no} · 更新於 {time}", "who_me": "你", "who_staff": "MacYun 技術支援", "colon": "：", "view_thread": "查看對話", "hide_thread": "收合", "reply_label": "回覆", "reply_hint": "補充狀況，或回答技術支援的問題", "reply_send": "送出回覆", "close_ticket": "關閉工單", "closed_note": "這張工單已關閉。如果問題又出現，直接在下方回覆，工單就會重新開啟。", "ticket_send": "送出工單", "ticket_sent": "工單已送出。我們處理後會寄信通知你，你也可以隨時回到這裡查看。", "err_ticket_short": "請把問題描述得具體一點。", "err_ticket_cat": "請選擇問題類型。", "err_too_many_tickets": "你還有很多未關閉的工單，請先關閉已經解決的。", "sample_q1": "從今天早上開始，SSH 連線很慢，下載速度大概只有平常的一半。", "sample_a1": "找到原因了：機房上游線路今天早上有一段壅塞，現在已經恢復。麻煩你再測一次，如果還是很慢，直接回覆這張工單。", "sample_q2": "ChatGPT Pro 登入時顯示帳號需要驗證，可以幫忙處理嗎？", "sample_a2": "已經在你的機器上重新完成驗證，現在可以正常使用了。這張工單我們先關閉，有問題隨時回覆。", "tab_balance": "餘額", "tab_api": "API", "w_note_plain": "下單和續約時選「帳號餘額」，就會從這裡扣款。", "w_note_credit": "餘額不足時，可以先用信用額度開機。欠款需要在 {days} 天內儲值補齊。", "w_debt": "目前欠款 {amount}，請在 {date} 前儲值補齊。", "w_overdue": "欠款 {amount} 已超過補款期限（{date}）。補齊前不能開通新機器或續約，正在使用的機器不受影響。", "w_topup": "前往付款", "w_topup_go": "前往付款 · {amount}", "w_note_alipay": "支付寶依 1 美元 = {rate} 人民幣換算付款。", "w_note_usdt": "以 USDT 依美元金額等值付款，可以在收銀台選擇網路。", "w_custom": "其他金額", "w_paid": "儲值已到帳，餘額已更新。", "w_waiting": "正在確認付款。到帳後餘額會自動更新，你可以先離開這個頁面。", "w_dev": "模擬付款（開發模式）", "k_topup": "儲值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "調整", "t_order": "訂單 {no}", "more": "顯示更早的紀錄", "sample_adjust": "網路故障補償", "sample_key": "CI 建置伺服器", "api_apply": "送出申請", "api_rejected": "上次的申請沒有通過，補充說明後可以重新送出。", "api_review_note": "審核說明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "唯讀", "scope_read_sub": "查詢帳號、規格、訂單和設備，看不到機器密碼", "scope_trade": "交易", "scope_trade_sub": "還能下單、續約，並讀取連線資訊", "key_meta": "建立於 {created} · {used}", "key_used": "最近使用 {time}，來自 {ip}", "key_unused": "尚未使用", "key_ips": "IP 白名單：{ips}", "key_any_ip": "不限 IP", "key_create": "建立金鑰", "key_revoke": "撤銷", "key_revoke_confirm": "撤銷後，使用這組金鑰的程式會立即無法呼叫。確定要撤銷嗎？", "key_done": "我已保存", "keys_left": "還可以建立 {n} 組", "err_bad_amount": "請輸入 10 到 10,000 之間的整數金額（美元）。", "err_insufficient_funds": "餘額和可用額度不足以支付這筆訂單，請先儲值，或改用其他付款方式。", "err_account_overdue": "帳號欠款已逾期，儲值補齊後才能開通新機器或續約。", "err_use_case_short": "請把用途寫得具體一點，至少 20 個字。", "err_already_applied": "你已經送出申請了，請等候審核結果。", "err_api_closed": "目前暫不受理新的 API 申請。", "err_api_suspended": "你的 API 權限已停用，請聯絡客服。", "err_api_not_approved": "API 權限尚未開通。", "err_too_many_keys": "有效金鑰已達上限，請先撤銷不用的金鑰。", "err_key_name": "請幫金鑰取個名稱。", "err_bad_ip": "IP 白名單裡有無法辨識的位址，請檢查格式。", "autorenew_on": "開啟自動續約", "autorenew_off": "關閉自動續約", "autorenew_note": "自動續約已開啟：到期前 2 天從帳戶餘額續約 1 個月。餘額不足時我們會寄信提醒。", "self_title": "維護", "self_reboot": "重新啟動", "self_reset": "重設系統", "self_reset_close": "取消重設", "self_idle": "卡住或連不上時，可以在這裡自行重新啟動這台 Mac。", "self_reboot_running": "正在重新啟動，大約 2 分鐘後就能重新連線。", "self_reset_running": "正在重設，大約需要 10 分鐘。完成後連線密碼會更新，我們也會寄信通知你。", "self_done_reboot": "已於 {time} 重新啟動。", "self_done_reset": "已於 {time} 重設，連線密碼已更新。", "self_failed": "{time} 的操作沒有完成。我們已收到通知，會盡快處理。", "self_offline": "這台 Mac 目前聯繫不上，我們已收到通知。恢復後，離線的時間會自動補進你的租期。", "self_unavailable": "這台 Mac 暫不支援自助重新啟動與重設，需要時請提交工單。", "self_old": "管理程式正在更新，請幾分鐘後再試。", "reset_warn": "重設會刪除這台 Mac 上你的使用者帳號，以及其中所有的檔案與 App 設定，換成一個全新的帳號；登入密碼和遠端連線密碼都會更換。刪除後無法復原，請先備份需要的檔案。macOS 和預先安裝的軟體會保留。", "reset_erase": "確認重設並刪除所有資料", "reboot_confirm": "現在重新啟動這台 Mac？正在執行的程式會被關閉。", "comp_line": "{time}：離線約 {minutes} 分鐘，已補償 {hours} 小時租期。", "comp_manual": "{time}：已為你延長 {hours} 小時租期。", "receipt": "收據", "bill_saved": "開立資訊已儲存，之後開立的收據會使用新的資訊。", "err_captcha_failed": "人機驗證沒有通過，請再試一次。", "err_machine_offline": "這台 Mac 目前聯繫不上，暫時無法操作。我們已收到通知。", "err_job_running": "上一次重新啟動或重設還沒完成，請稍候。", "err_locked": "租期已結束，續約後才能操作。", "err_inactive": "這台裝置目前沒有在使用中。", "err_no_agent": "這台 Mac 不支援自助操作，請提交工單。", "err_agent_old": "管理程式正在更新，請幾分鐘後再試。", "err_webhook_https_only": "Webhook 網址需要以 https:// 開頭。", "err_webhook_bad_url": "這個網址無法用作 Webhook。", "err_webhook_private_address": "Webhook 網址必須是公開網路位址，不能是內網或本機位址。", "err_webhook_unresolvable": "這個網域無法解析，請檢查網址。", "err_webhook_limit": "最多只能新增 5 個網址，請先刪除一個。", "wh_all": "全部事件", "wh_all_sub": "日後新增的事件也會推送", "wh_add": "新增網址", "wh_test": "傳送測試", "wh_delete": "刪除", "wh_enable": "重新啟用", "wh_last_ok": "最近一次成功送達：{time}", "wh_never": "還沒有成功送達過", "wh_fail": "最近的錯誤：{error}", "wh_off": "已停用：{why}", "wh_left": "還可以新增 {n} 個網址", "wh_test_sent": "已傳送測試事件，幾秒內送達。", "wh_delete_confirm": "刪除這個網址？之後的事件不會再推送給它。", "wh_secret_title": "簽章金鑰", "wh_secret_note": "這是唯一一次顯示完整金鑰，請現在複製保存。用它驗證每個請求標頭中的 Macyun-Signature。", "ev_order_paid": "訂單付款成功", "ev_device_ready": "機器已開通", "ev_device_renewed": "續約完成", "ev_device_expiring": "即將到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "機器已收回", "ev_device_compensated": "故障補償", "ev_device_reset": "重設完成", "ev_order_refunded": "訂單退款", "otp_note": "這個帳號已開啟兩步驟驗證。請輸入驗證器 App 裡的 6 位數字；手機不在身邊時，也可以輸入一組復原碼。", "err_otp_required": "請輸入兩步驟驗證碼。", "err_bad_otp": "驗證碼不正確或已經用過。請輸入驗證器 App 裡新出現的 6 位數字，或一組還沒用過的復原碼。", "skip_content": "跳至主要內容", "code_example": "程式碼範例", "script_unavailable": "此功能需要載入指令碼。請重新整理頁面，或聯絡支援。", "retry": "重試", "status_unavailable": "暫時無法取得最新狀態。", "checking_payment": "正在確認付款。若已付款，請稍後重試查詢。", "confirm_payment": "確認本次應付金額：{amount}。", "price_changed": "目前報價已變更。請再次提交以查看並確認最新金額。", "billing_duplicate_unknown": "暫時無法確認操作結果。請重試目前操作，或先查看你的訂單與餘額。"};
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
    this.err = (code) => L['err_' + code] || L.err_generic;   // for the methods above, which run outside this function
    const s = this.state || {};
    const live = !!this.props.live;
    const P = MacyunRT.prices({"mac": [{"model": "Mac mini", "first": 1, "chips": [{"chip": "M4", "base": 9990, "variants": [[10, 10, 0]], "memory": [[16, 0], [24, 4000]], "storage": [[256, 0], [512, 4000]]}, {"chip": "M6", "base": 11900, "variants": [[12, 12, 0]], "memory": [[16, 0], [24, 4000], [32, 8000]], "storage": [[256, 0], [512, 4000], [1024, 10000], [2048, 20000]]}, {"chip": "M5 Pro", "base": 19900, "variants": [[15, 16, 0], [18, 20, 2000]], "memory": [[24, 0], [48, 12000], [64, 20000]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}]}, {"model": "Mac Studio", "first": 0, "chips": [{"chip": "M5 Max", "base": 29900, "variants": [[18, 32, 0], [18, 40, 6000]], "memory": [[36, 0, [0]], [48, 0, [1]], [64, 8000, [1]], [128, 40000, [1]]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}, {"chip": "M5 Ultra", "base": 59900, "variants": [[30, 64, 0], [36, 80, 13000]], "memory": [[96, 0], [256, 80000], [512, 310000, [1]]], "storage": [[1024, 0], [2048, 10000], [4096, 30000], [8192, 70000], [16384, 150000]]}]}], "ai": {"gpt": [{"brand": "ChatGPT", "name": "Pro", "split": true, "official": 10000, "price": 10000, "guard": 5000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 20000, "price": 20000, "guard": 10000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 50000, "price": 50000, "guard": 25000}], "claude": [{"brand": "Claude", "name": "Pro", "split": false, "official": 2000, "price": 3000, "guard": 1000}, {"brand": "Claude", "name": "Max", "split": false, "official": 10000, "price": 15000, "guard": 5000}, {"brand": "Claude", "name": "Ultra", "split": false, "official": 20000, "price": 30000, "guard": 10000}], "gemini": [{"brand": "Google", "name": "AI Pro", "split": false, "official": 1999, "price": 1999, "guard": 1000}, {"brand": "Google", "name": "AI Ultra 5x", "split": false, "official": 9999, "price": 9999, "guard": 5000}, {"brand": "Google", "name": "AI Ultra 20x", "split": false, "official": 19999, "price": 19999, "guard": 10000}]}, "terms": [[1, 1], [3, 0.95], [6, 0.9], [12, 0.85]]}, this);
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

MacyunRT.mount(Component, {"status": "delivered", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主要導覽\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-tw/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"選單\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-tw/mac-mini/\">Mac mini</a>\n<a href=\"/zh-tw/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-tw/hosting/\">主機代管</a>\n<a href=\"/zh-tw/cards/\">Claude 代開<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-tw/support/\">技術支援</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-tw/account/\">我的設備</a>\n<a class=\"gn-login\" href=\"/zh-tw/login/\">登入</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"帳號選單\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-tw/account/?tab=overview\">帳號總覽</a>\n<a href=\"/zh-tw/account/?tab=devices\">我的設備</a>\n<a href=\"/zh-tw/account/?tab=orders\">訂單紀錄</a>\n<a href=\"/zh-tw/account/?tab=orders#cards\">會員與禮品卡訂單</a>\n<a href=\"/zh-tw/account/?tab=balance\">餘額</a>\n<a href=\"/zh-tw/account/?tab=tickets\">工單</a>\n<a href=\"/zh-tw/account/?tab=settings\">帳號設定</a>\n<button type=\"button\" class=\"gn-out\">登出</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#orders/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">{{eyebrow}}</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 48px; padding-bottom: 104px\">\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.2\">訂單進度</h2>\n<ol style=\"margin-top: 20px; list-style: none\">\n<sc-for list=\"{{steps}}\" as=\"st\" hint-placeholder-count=\"4\">\n<li style=\"display: flex; gap: 18px; padding: 18px 0; border-top: 1px solid #d2d2d7\">\n<span aria-hidden=\"true\" style=\"flex: none; width: 28px; height: 28px; border-radius: 50%; box-sizing: border-box; border: 2px solid {{st.bar}}; background: {{st.fill}}; color: #fff; font-size: 14px; font-weight: 600; display: flex; align-items: center; justify-content: center\">{{st.mark}}</span>\n<div>\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: {{st.ink}}\">{{st.name}}</p>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{st.state}}</p>\n</div>\n</li>\n</sc-for>\n</ol>\n<div style=\"margin-top: 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 28px\">\n<sc-if value=\"{{showDevices}}\" hint-placeholder-val=\"{{ true }}\"><a class=\"btn\" href=\"/zh-tw/account/\">查看我的設備</a></sc-if>\n<sc-if value=\"{{showPay}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" class=\"btn\" onClick=\"{{payNow}}\" disabled=\"{{busy}}\">{{payText}}</button></sc-if>\n<sc-if value=\"{{showDev}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" class=\"btn2\" onClick=\"{{devPay}}\" disabled=\"{{busy}}\">{{devText}}</button></sc-if>\n<sc-if value=\"{{showCancel}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{cancel}}\" disabled=\"{{busy}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{cancelText}}</button></sc-if>\n<sc-if value=\"{{showReorder}}\" hint-placeholder-val=\"{{ false }}\"><a class=\"btn\" href=\"/zh-tw/configure/mac-mini/\">重新下單</a></sc-if>\n<a href=\"/zh-tw/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">聯絡客服 ›</a>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<p style=\"margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{foot}}</p>\n</div>\n<aside aria-labelledby=\"od\" style=\"flex: 1 1 400px; min-width: 0; background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 id=\"od\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">訂單明細</h2>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">機型</dt><dd style=\"text-align: right\">{{d.product}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">處理器</dt><dd style=\"text-align: right\">{{d.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">記憶體</dt><dd style=\"text-align: right\">{{d.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">儲存空間</dt><dd style=\"text-align: right\">{{d.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">機房與網路</dt><dd style=\"text-align: right\">柬埔寨金邊 · 獨享 1G 寬頻 · 獨立 IP</dd></div>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">AI 訂閱</dt><dd style=\"text-align: right\">{{d.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">租期</dt><dd style=\"text-align: right\">{{d.term}}</dd></div>\n<sc-if value=\"{{d.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">{{d.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{d.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{d.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">{{d.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{d.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">付款方式</dt><dd style=\"text-align: right\">{{d.pay}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">{{amountLabel}}</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{d.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{d.cny}}</p>\n</aside>\n</div>\n</sc-if>\n<sc-if value=\"{{waiting}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #6e6e73\">{{wait}}</p>\n</sc-if>\n<sc-if value=\"{{statusUnavailable}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{statusText}}</p></sc-if>\n<sc-if value=\"{{retryStatus}}\"><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\" style=\"margin-top: 16px\">{{retryText}}</button></sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"導覽路徑\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-tw/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/zh-tw/account/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">我的設備</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">訂單明細</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-tw/mac-mini/\">Mac mini</a><a href=\"/zh-tw/mac-studio/\">Mac Studio</a><a href=\"/zh-tw/configure/mac-mini/\">自訂規格</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">代管</p><a href=\"/zh-tw/hosting/\">主機代管</a><a href=\"/zh-tw/hosting/apply/\">申請代管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">會員與禮品卡</p><a href=\"/zh-tw/cards/\">所有商品</a><a href=\"/zh-tw/account/?tab=orders#cards\">我的訂單</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">帳號</p><a href=\"/zh-tw/account/\">我的設備</a><a href=\"/zh-tw/login/\">登入</a><a href=\"/zh-tw/register/\">註冊</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支援</p><a href=\"/zh-tw/support/\">技術支援</a><a href=\"/zh-tw/support/\">連線教學</a><a href=\"/zh-tw/support/\">聯絡客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-tw/developers/\">API 文件</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">條款</p><a href=\"/zh-tw/legal/terms/\">服務條款</a><a href=\"/zh-tw/legal/privacy/\">隱私權政策</a><a href=\"/zh-tw/legal/refund/\">退款規則</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是獨立經營的商家，與 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌皆無關聯，也未經其認可或贊助。文中的產品名稱與商標屬於各自的所有人。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#orders/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>繁體中文 <span class=\"vh\">選擇語言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();