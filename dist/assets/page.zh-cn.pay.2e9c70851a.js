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
        location.href = MacyunRT.guestToken(this.no) ? '/zh-cn/order-status/?no=' + encodeURIComponent(this.no)
          : '/zh-cn/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
        if (r.status === 401) { location.href = '/zh-cn/login/?next=' + encodeURIComponent(location.pathname + location.search); return; }
        this.setState({ busy: false, err: this.err(r.data.error) });
        if (this.nextCheck) this.load();
        return;
      }
      then(r.data);
    });
  }
  renderVals() {
    const L = {"lang": "zh-Hans", "money": "US${n}", "sep": ",", "dec": ".", "amount_paid": "实付金额", "title_pending": "等待付款", "sub_pending": "请在 30 分钟内完成付款。超过时间，订单会自动取消。", "amount_due": "应付金额", "foot_pending": "已经付过款？页面会在收到付款结果后自动更新。", "state_todo": "等待中", "step1": "提交订单", "step2": "完成付款", "step3": "开通", "step4": "交付使用", "eyebrow": "订单 {no}", "eyebrow_plain": "订单", "title_loading": "正在载入订单", "title_missing": "找不到这个订单", "not_found": "请确认链接是否完整，或在「我的设备」的订单记录里查看。", "title_delivered": "你的 Mac 已经开通", "sub_delivered": "连接信息已经显示在「我的设备」中，我们也发了邮件通知你。", "foot_delivered": "租期从今天开始计算。到期前可以在「我的设备」里续费。", "title_pre": "付款成功，已为你预定", "sub_pre": "这台配置暂时没有现货，我们会在 {time} 前为你开通，开通后马上发邮件通知你。", "foot_pre": "租期从开通当天开始计算，等待的时间不计入租期。", "title_cancelled": "订单已取消", "sub_cancelled": "这个订单没有付款，已经取消，不会产生任何费用。需要的话可以重新下单。", "title_refunded": "订单已退款", "sub_refunded": "款项会按原支付渠道退回，到账时间以支付渠道为准。", "state_cancelled": "已取消", "state_pre": "预定中，最晚 {time} 前开通", "state_auto": "已自动开通", "state_refunded": "已退款", "pay_before": "请在 {time} 前完成付款", "act_pay_now": "继续付款", "act_cancel": "取消订单", "dev_pay": "模拟付款（开发模式）", "cny_paid": "实付 {cny} · 1 美元 = {rate} 元", "cny_due": "应付 {cny} · 1 美元 = {rate} 元", "usdt_line": "用 USDT 按美元金额付款", "balance_line": "从账户余额扣款", "blurb_mini": "M4、M6、M5 Pro 芯片可选", "blurb_studio": "M5 Max、M5 Ultra 芯片可选", "chip": "{c} 芯片", "tier": "{name} · ${usd} 档", "tier_full": "{name} · ${usd} 档", "term1": "月付", "term3": "季付", "term6": "半年付", "term12": "年付", "off": "{z} 折", "pay_alipay": "支付宝", "pay_alipay_sub": "扫码或跳转 App 付款", "pay_wechat": "微信支付", "pay_wechat_sub": "微信扫码付款", "cpu": "{n} 核中央处理器", "gpu": "{n} 核图形处理器", "mem": "{n}GB 统一内存", "ssd": "{s} 固态硬盘", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n} 个月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "{p}/月起", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} 起", "variant": "{cpu}、{gpu}", "needs": "需搭配 {gpu}", "none": "不需要", "none_sub": "不加购", "official": "官方价 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "折合 {p}/月", "short": "{chip} · {mem} · {ssd}", "line": "{chip}，{cpu}、{gpu}，{mem}，{ssd}。托管在柬埔寨金边机房，配独享家庭宽带和独立 IP。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "账号保障", "guard_sub": "订阅期内账号被服务商停用，48 小时内免费换一个同档位的新账号。仅限在这台机器上写代码使用。", "guard_name": "{name}（含账号保障）", "stock_in": "现货 · 付款后自动开通", "stock_pre": "预定 · 72 小时内开通", "stock_unknown": "现货自动开通 · 预定 72 小时内", "cny": "¥{n}", "pay_cny": "通过{method}支付 {cny} · 1 美元 = {rate} 元", "pay_via": "通过{method}付款", "notify_to": "开通通知和账单会发到你的账户邮箱 {email}。", "notify_account": "开通通知和账单会发到你的账户邮箱。", "promo_apply": "使用", "promo_checking": "正在验证…", "promo_applied": "已使用折扣码 {code}", "promo_remove": "移除", "promo_row": "折扣码 {code}", "promo_invalid": "这个折扣码无效，请检查后重新输入。", "promo_expired": "这个折扣码已经过期。", "promo_not_started": "这个折扣码还没到使用时间。", "promo_used_up": "这个折扣码已经被领完了。", "promo_wrong_model": "这个折扣码不适用于当前机型。", "promo_min_months": "这个折扣码需要选择更长的租期才能使用。", "promo_new_only": "这个折扣码只能用于新租，不能用于续费。", "promo_already_used": "你已经用过这个折扣码了。", "submit": "提交订单并付款", "pay_usdt": "加密货币", "pay_usdt_sub": "用 USDT 付款，可选多条网络", "pay_balance": "账户余额", "pay_balance_sub": "可用 {n}", "pay_usdt_line": "用加密货币支付等值 {usd} 的 USDT", "pay_balance_line": "从账户余额扣除 {usd}", "member_row": "专属折扣", "member_ai_row": "AI 订阅专属折扣", "err_email_unavailable": "这个邮箱不能用来免注册购买。请换一个邮箱，或者登录后再下单。", "err_guest_unpaid": "这个邮箱下没付款的订单太多了。请先把它们付完，或者等它们超时自动取消后再下单。", "err_signed_in": "你已经登录了，请刷新页面后再下单。", "tab1": "我的设备", "tab2": "订单记录", "tab3": "账户设置", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "去付款", "act_progress": "查看进度", "act_reorder": "重新下单", "show": "显示", "hide": "隐藏", "copy": "复制", "copied": "已复制", "code_get": "获取验证码", "err_generic": "出了点问题，请稍后再试。", "err_network": "网络连接失败，请检查网络后再试。", "err_bad_request": "填写的信息有误，请检查后再试。", "err_bad_email": "请输入有效的邮箱地址。", "err_bad_login": "邮箱或密码不正确。", "err_disabled": "这个账户已被停用，请联系客服。", "err_too_many": "操作太频繁了，请稍等几分钟再试。", "err_code_wrong": "验证码不正确。", "err_code_expired": "验证码已失效，请重新获取。", "err_code_format": "请输入邮件里的 6 位验证码。", "err_email_taken": "这个邮箱已经注册过了，可以直接登录。", "err_weak_password": "密码至少 8 位，并且同时包含字母和数字。", "err_pw_mismatch": "两次输入的密码不一致。", "err_bad_password": "当前密码不正确。", "err_agree": "请先勾选同意服务条款、退款规则和隐私政策。", "err_agree_terms": "请先勾选同意服务条款和隐私政策。", "err_fill": "请把信息填写完整。", "err_login_required": "请先登录。", "err_pay_unavailable": "支付暂时不可用，请稍后再试或联系客服。", "err_too_many_unpaid": "你有太多未付款的订单，请先付款或取消其中一些。", "err_bad_pay_method": "这个支付方式暂时不可用，请换一种。", "err_not_unpaid": "这个订单已经不是待付款状态，请刷新页面。", "err_cannot_renew": "这台设备目前不能续费，请联系客服。", "err_not_found": "找不到相关记录，请刷新页面。", "submitting": "正在提交…", "loading": "正在载入…", "login_title": "登录", "login_sub": "管理你的设备和订单。", "sign_in": "登录", "register": "注册", "renew": "续费", "reset_title": "重设密码", "reset_sub": "用邮箱验证码设置一个新密码。", "signing_in": "正在登录…", "reset_go": "重设密码并登录", "code_again": "重新获取（{n} 秒）", "code_sent_to": "验证码已发送到 {email}，10 分钟内有效。", "st_running": "运行中", "st_preorder": "预定中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "独立 IP 地址", "row_ssh_user": "SSH 用户名", "row_ssh_password": "SSH 密码", "row_ssh": "SSH 命令", "row_uu_code": "UU 远程 设备代码", "row_uu_password": "UU 远程 连接密码", "row_sun_id": "向日葵 识别码", "row_sun_code": "向日葵 验证码", "ai_active": "已开通", "ai_pending": "开通中", "pending_note": "已收到付款。这台配置暂时没有现货，我们会在 {time} 前为你开通。开通后这里会显示连接信息，同时发邮件通知你。", "expired_note": "租期已于 {date} 到期。在数据保留期内续费，就能恢复使用。", "order_line": "订单 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金边机房", "renew_close": "收起", "renew_go": "去付款 · {total}", "renew_note": "续费 {months}，从当前到期日顺延，机器和数据不变。", "renew_tag": "续费", "pw_saved": "密码已修改，其他设备上的登录已退出。", "tab_tickets": "工单", "new_ticket": "新建工单", "cancel": "取消", "no_device": "不涉及具体设备", "no_device_sub": "账户、付款或其他问题", "cat_connect": "无法连接", "cat_network": "网络与速度", "cat_hardware": "硬件或系统故障", "cat_ai": "AI 订阅", "cat_billing": "账单与续费", "cat_other": "其他问题", "st_t_open": "处理中", "st_t_answered": "已回复", "st_t_closed": "已关闭", "ticket_meta": "工单 {no} · 更新于 {time}", "who_me": "你", "who_staff": "MacYun 技术支持", "colon": "：", "view_thread": "查看对话", "hide_thread": "收起", "reply_label": "回复", "reply_hint": "补充情况，或回答技术支持的问题", "reply_send": "发送回复", "close_ticket": "关闭工单", "closed_note": "这个工单已关闭。如果问题又出现了，直接在下面回复，工单会重新打开。", "ticket_send": "提交工单", "ticket_sent": "工单已提交。我们处理后会发邮件通知你，你也可以随时回到这里查看。", "err_ticket_short": "请把问题描述得具体一些。", "err_ticket_cat": "请选择问题类型。", "err_too_many_tickets": "你还有很多未关闭的工单，请先关闭已经解决的。", "sample_q1": "从今天上午开始，SSH 连接很慢，下载速度只有平时的一半左右。", "sample_a1": "查到原因了：机房上游线路今天上午有一段拥堵，现在已经恢复。麻烦你再测一下，如果还是慢，直接回复这个工单。", "sample_q2": "ChatGPT Pro 登录时提示账户需要验证，能帮忙处理一下吗？", "sample_a2": "已经在你的机器上重新完成验证，现在可以正常使用了。这个工单我们先关闭，有问题随时回复。", "tab_balance": "余额", "tab_api": "API", "w_note_plain": "下单和续费时选「账户余额」，就从这里扣款。", "w_note_credit": "余额不够时，可以先用欠费额度开机。欠费需要在 {days} 天内充值补齐。", "w_debt": "当前欠费 {amount}，请在 {date} 前充值补齐。", "w_overdue": "欠费 {amount} 已超过补款期限（{date}）。补齐之前不能开通新机器或续费，正在使用的机器不受影响。", "w_topup": "去付款", "w_topup_go": "去付款 · {amount}", "w_note_alipay": "支付宝按 1 美元 = {rate} 元换算成人民币付款。", "w_note_usdt": "用 USDT 按美元金额等值付款，可以在收银台选择网络。", "w_custom": "其他金额", "w_paid": "充值已到账，余额已经更新。", "w_waiting": "正在确认付款。到账后余额会自动更新，你可以先离开这个页面。", "w_dev": "模拟付款（开发模式）", "k_topup": "充值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "调整", "t_order": "订单 {no}", "more": "显示更早的记录", "sample_adjust": "网络故障补偿", "sample_key": "CI 构建服务器", "api_apply": "提交申请", "api_rejected": "上次的申请没有通过，补充说明后可以重新提交。", "api_review_note": "审核说明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "只读", "scope_read_sub": "查询账户、配置、订单和设备，看不到机器密码", "scope_trade": "交易", "scope_trade_sub": "还能下单、续费，并读取连接信息", "key_meta": "创建于 {created} · {used}", "key_used": "最近使用 {time}，来自 {ip}", "key_unused": "还没有使用过", "key_ips": "IP 白名单：{ips}", "key_any_ip": "不限 IP", "key_create": "创建密钥", "key_revoke": "吊销", "key_revoke_confirm": "吊销后，使用这个密钥的程序会立即无法调用。确定吊销吗？", "key_done": "我已保存", "keys_left": "还可以创建 {n} 个", "err_bad_amount": "请输入 10 到 10,000 之间的整数金额（美元）。", "err_insufficient_funds": "余额和可用额度不够支付这笔订单，请先充值，或换一种付款方式。", "err_account_overdue": "账户欠费已逾期，充值补齐后才能开通新机器或续费。", "err_use_case_short": "请把用途写得具体一些，至少 20 个字。", "err_already_applied": "你已经提交过申请了，请等待审核结果。", "err_api_closed": "暂时不接受新的 API 申请。", "err_api_suspended": "你的 API 权限已停用，请联系客服。", "err_api_not_approved": "API 权限还没有开通。", "err_too_many_keys": "有效密钥已经到上限，请先吊销不用的密钥。", "err_key_name": "请给密钥起个名字。", "err_bad_ip": "IP 白名单里有无法识别的地址，请检查格式。", "autorenew_on": "开启自动续费", "autorenew_off": "关闭自动续费", "autorenew_note": "自动续费已开启：到期前 2 天从账户余额续费 1 个月。余额不够时我们会发邮件提醒。", "self_title": "维护", "self_reboot": "重启", "self_reset": "重置系统", "self_reset_close": "取消重置", "self_idle": "卡住或连不上时，可以在这里自己重启这台 Mac。", "self_reboot_running": "正在重启，大约 2 分钟后就能重新连接。", "self_reset_running": "正在重置，大约需要 10 分钟。完成后连接密码会更新，我们也会发邮件通知你。", "self_done_reboot": "{time} 已重启。", "self_done_reset": "{time} 已重置，连接密码已更新。", "self_failed": "{time} 的操作没有完成。我们已经收到通知，会尽快处理。", "self_offline": "这台 Mac 现在联系不上，我们已经收到通知。恢复后，离线的时间会自动补到你的租期里。", "self_unavailable": "这台 Mac 暂时不支持自助重启和重置，需要时请提交工单。", "self_old": "管理程序正在更新，请几分钟后再试。", "reset_warn": "重置会删除这台 Mac 上你的用户账户，以及里面的全部文件和应用设置，换成一个全新的账户；登录密码和远程连接密码都会更换。删除后无法恢复，请先备份需要的文件。macOS 和预装的软件会保留。", "reset_erase": "确认重置并删除全部数据", "reboot_confirm": "现在重启这台 Mac？正在运行的程序会被关闭。", "comp_line": "{time}：离线约 {minutes} 分钟，已补偿 {hours} 小时租期。", "comp_manual": "{time}：已为你延长 {hours} 小时租期。", "receipt": "收据", "bill_saved": "开票信息已保存，之后开出的收据会使用新的信息。", "err_captcha_failed": "人机验证没有通过，请重试。", "err_machine_offline": "这台 Mac 现在联系不上，暂时不能操作。我们已经收到通知。", "err_job_running": "上一次重启或重置还没完成，请稍等。", "err_locked": "租期已结束，续费后才能操作。", "err_inactive": "这台设备没有在使用中。", "err_no_agent": "这台 Mac 不支持自助操作，请提交工单。", "err_agent_old": "管理程序正在更新，请几分钟后再试。", "err_webhook_https_only": "Webhook 地址需要以 https:// 开头。", "err_webhook_bad_url": "这个地址不能用作 Webhook。", "err_webhook_private_address": "Webhook 地址必须是公网地址，不能是内网或本机地址。", "err_webhook_unresolvable": "这个域名解析不到，请检查地址。", "err_webhook_limit": "最多只能添加 5 个地址，请先删除一个。", "wh_all": "全部事件", "wh_all_sub": "以后新增的事件也会推送", "wh_add": "添加地址", "wh_test": "发送测试", "wh_delete": "删除", "wh_enable": "重新启用", "wh_last_ok": "最近一次成功送达：{time}", "wh_never": "还没有成功送达过", "wh_fail": "最近的错误：{error}", "wh_off": "已停用：{why}", "wh_left": "还可以添加 {n} 个地址", "wh_test_sent": "已发送测试事件，几秒内到达。", "wh_delete_confirm": "删除这个地址？之后的事件不会再推送给它。", "wh_secret_title": "签名密钥", "wh_secret_note": "这是唯一一次显示完整密钥，请现在复制保存。用它校验每个请求头里的 Macyun-Signature。", "ev_order_paid": "订单付款成功", "ev_device_ready": "机器已开通", "ev_device_renewed": "续费到账", "ev_device_expiring": "即将到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "机器已收回", "ev_device_compensated": "故障补偿", "ev_device_reset": "重置完成", "ev_order_refunded": "订单退款", "otp_note": "这个账户开启了两步验证。输入验证器 App 里的 6 位数字；手机不在身边时，可以用一个恢复码。", "err_otp_required": "请输入两步验证码。", "err_bad_otp": "验证码不对或已经用过。请输入验证器 App 里新出现的 6 位数字，或一个没用过的恢复码。", "skip_content": "跳转到主要内容", "code_example": "代码示例", "script_unavailable": "此功能需要加载脚本。请刷新页面，或联系支持。", "retry": "重试", "status_unavailable": "暂时无法获取最新状态。", "checking_payment": "正在确认付款。若已付款，请稍后重试查询。", "confirm_payment": "确认本次应付金额：{amount}。", "price_changed": "当前报价已变更。请再次提交以查看并确认最新金额。", "billing_duplicate_unknown": "暂时无法确认操作结果。请重试当前操作，或先查看你的订单和余额。"};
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

MacyunRT.mount(Component, {"status": "delivered", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主导航\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-cn/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"菜单\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-cn/mac-mini/\">Mac mini</a>\n<a href=\"/zh-cn/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-cn/hosting/\">设备托管</a>\n<a href=\"/zh-cn/cards/\">Claude 代开<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-cn/support/\">技术支持</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-cn/account/\">我的设备</a>\n<a class=\"gn-login\" href=\"/zh-cn/login/\">登录</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"账户菜单\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-cn/account/?tab=overview\">账户概览</a>\n<a href=\"/zh-cn/account/?tab=devices\">我的设备</a>\n<a href=\"/zh-cn/account/?tab=orders\">订单记录</a>\n<a href=\"/zh-cn/account/?tab=orders#cards\">会员与礼品卡订单</a>\n<a href=\"/zh-cn/account/?tab=balance\">余额</a>\n<a href=\"/zh-cn/account/?tab=tickets\">工单</a>\n<a href=\"/zh-cn/account/?tab=settings\">账户设置</a>\n<button type=\"button\" class=\"gn-out\">退出登录</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#orders/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">{{eyebrow}}</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 48px; padding-bottom: 104px\">\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.2\">订单进度</h2>\n<ol style=\"margin-top: 20px; list-style: none\">\n<sc-for list=\"{{steps}}\" as=\"st\" hint-placeholder-count=\"4\">\n<li style=\"display: flex; gap: 18px; padding: 18px 0; border-top: 1px solid #d2d2d7\">\n<span aria-hidden=\"true\" style=\"flex: none; width: 28px; height: 28px; border-radius: 50%; box-sizing: border-box; border: 2px solid {{st.bar}}; background: {{st.fill}}; color: #fff; font-size: 14px; font-weight: 600; display: flex; align-items: center; justify-content: center\">{{st.mark}}</span>\n<div>\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: {{st.ink}}\">{{st.name}}</p>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{st.state}}</p>\n</div>\n</li>\n</sc-for>\n</ol>\n<div style=\"margin-top: 32px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 28px\">\n<sc-if value=\"{{showDevices}}\" hint-placeholder-val=\"{{ true }}\"><a class=\"btn\" href=\"/zh-cn/account/\">查看我的设备</a></sc-if>\n<sc-if value=\"{{showPay}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" class=\"btn\" onClick=\"{{payNow}}\" disabled=\"{{busy}}\">{{payText}}</button></sc-if>\n<sc-if value=\"{{showDev}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" class=\"btn2\" onClick=\"{{devPay}}\" disabled=\"{{busy}}\">{{devText}}</button></sc-if>\n<sc-if value=\"{{showCancel}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{cancel}}\" disabled=\"{{busy}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{cancelText}}</button></sc-if>\n<sc-if value=\"{{showReorder}}\" hint-placeholder-val=\"{{ false }}\"><a class=\"btn\" href=\"/zh-cn/configure/mac-mini/\">重新下单</a></sc-if>\n<a href=\"/zh-cn/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">联系客服 ›</a>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<p style=\"margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{foot}}</p>\n</div>\n<aside aria-labelledby=\"od\" style=\"flex: 1 1 400px; min-width: 0; background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 id=\"od\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">订单详情</h2>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">机型</dt><dd style=\"text-align: right\">{{d.product}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">处理器</dt><dd style=\"text-align: right\">{{d.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">内存</dt><dd style=\"text-align: right\">{{d.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">存储</dt><dd style=\"text-align: right\">{{d.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">机房与网络</dt><dd style=\"text-align: right\">柬埔寨金边 · 独享千兆宽带 · 独立 IP</dd></div>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">AI 订阅</dt><dd style=\"text-align: right\">{{d.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">租期</dt><dd style=\"text-align: right\">{{d.term}}</dd></div>\n<sc-if value=\"{{d.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">{{d.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{d.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{d.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">{{d.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{d.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #d2d2d7\"><dt style=\"flex: none; color: #6e6e73\">支付方式</dt><dd style=\"text-align: right\">{{d.pay}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">{{amountLabel}}</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{d.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{d.cny}}</p>\n</aside>\n</div>\n</sc-if>\n<sc-if value=\"{{waiting}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #6e6e73\">{{wait}}</p>\n</sc-if>\n<sc-if value=\"{{statusUnavailable}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{statusText}}</p></sc-if>\n<sc-if value=\"{{retryStatus}}\"><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\" style=\"margin-top: 16px\">{{retryText}}</button></sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"面包屑导航\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-cn/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/zh-cn/account/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">我的设备</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">订单详情</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-cn/mac-mini/\">Mac mini</a><a href=\"/zh-cn/mac-studio/\">Mac Studio</a><a href=\"/zh-cn/configure/mac-mini/\">自选配置</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">托管</p><a href=\"/zh-cn/hosting/\">设备托管</a><a href=\"/zh-cn/hosting/apply/\">申请托管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">会员与礼品卡</p><a href=\"/zh-cn/cards/\">全部商品</a><a href=\"/zh-cn/account/?tab=orders#cards\">我的订单</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">账户</p><a href=\"/zh-cn/account/\">我的设备</a><a href=\"/zh-cn/login/\">登录</a><a href=\"/zh-cn/register/\">注册</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支持</p><a href=\"/zh-cn/support/\">技术支持</a><a href=\"/zh-cn/support/\">连接指南</a><a href=\"/zh-cn/support/\">联系客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-cn/developers/\">API 文档</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">条款</p><a href=\"/zh-cn/legal/terms/\">服务条款</a><a href=\"/zh-cn/legal/privacy/\">隐私政策</a><a href=\"/zh-cn/legal/refund/\">退款规则</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是独立运营的商家，与 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#orders/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();