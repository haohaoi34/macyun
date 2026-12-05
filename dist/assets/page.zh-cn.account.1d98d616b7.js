(function () {
var DCLogic = MacyunRT.DCLogic;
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
    location.href = '/zh-cn/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
    const L = {"lang": "zh-Hans", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "我的设备", "tab2": "订单记录", "tab3": "账户设置", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "去付款", "act_progress": "查看进度", "act_reorder": "重新下单", "show": "显示", "hide": "隐藏", "copy": "复制", "copied": "已复制", "code_get": "获取验证码", "err_generic": "出了点问题，请稍后再试。", "err_network": "网络连接失败，请检查网络后再试。", "err_bad_request": "填写的信息有误，请检查后再试。", "err_bad_email": "请输入有效的邮箱地址。", "err_bad_login": "邮箱或密码不正确。", "err_disabled": "这个账户已被停用，请联系客服。", "err_too_many": "操作太频繁了，请稍等几分钟再试。", "err_code_wrong": "验证码不正确。", "err_code_expired": "验证码已失效，请重新获取。", "err_code_format": "请输入邮件里的 6 位验证码。", "err_email_taken": "这个邮箱已经注册过了，可以直接登录。", "err_weak_password": "密码至少 8 位，并且同时包含字母和数字。", "err_pw_mismatch": "两次输入的密码不一致。", "err_bad_password": "当前密码不正确。", "err_agree": "请先勾选同意服务条款、退款规则和隐私政策。", "err_agree_terms": "请先勾选同意服务条款和隐私政策。", "err_fill": "请把信息填写完整。", "err_login_required": "请先登录。", "err_pay_unavailable": "支付暂时不可用，请稍后再试或联系客服。", "err_too_many_unpaid": "你有太多未付款的订单，请先付款或取消其中一些。", "err_bad_pay_method": "这个支付方式暂时不可用，请换一种。", "err_not_unpaid": "这个订单已经不是待付款状态，请刷新页面。", "err_cannot_renew": "这台设备目前不能续费，请联系客服。", "err_not_found": "找不到相关记录，请刷新页面。", "submitting": "正在提交…", "loading": "正在载入…", "login_title": "登录", "login_sub": "管理你的设备和订单。", "sign_in": "登录", "register": "注册", "renew": "续费", "reset_title": "重设密码", "reset_sub": "用邮箱验证码设置一个新密码。", "signing_in": "正在登录…", "reset_go": "重设密码并登录", "code_again": "重新获取（{n} 秒）", "code_sent_to": "验证码已发送到 {email}，10 分钟内有效。", "st_running": "运行中", "st_preorder": "预定中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "独立 IP 地址", "row_ssh_user": "SSH 用户名", "row_ssh_password": "SSH 密码", "row_ssh": "SSH 命令", "row_uu_code": "UU 远程 设备代码", "row_uu_password": "UU 远程 连接密码", "row_sun_id": "向日葵 识别码", "row_sun_code": "向日葵 验证码", "ai_active": "已开通", "ai_pending": "开通中", "pending_note": "已收到付款。这台配置暂时没有现货，我们会在 {time} 前为你开通。开通后这里会显示连接信息，同时发邮件通知你。", "expired_note": "租期已于 {date} 到期。在数据保留期内续费，就能恢复使用。", "order_line": "订单 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金边机房", "renew_close": "收起", "renew_go": "去付款 · {total}", "renew_note": "续费 {months}，从当前到期日顺延，机器和数据不变。", "renew_tag": "续费", "pw_saved": "密码已修改，其他设备上的登录已退出。", "tab_tickets": "工单", "new_ticket": "新建工单", "cancel": "取消", "no_device": "不涉及具体设备", "no_device_sub": "账户、付款或其他问题", "cat_connect": "无法连接", "cat_network": "网络与速度", "cat_hardware": "硬件或系统故障", "cat_ai": "AI 订阅", "cat_billing": "账单与续费", "cat_other": "其他问题", "st_t_open": "处理中", "st_t_answered": "已回复", "st_t_closed": "已关闭", "ticket_meta": "工单 {no} · 更新于 {time}", "who_me": "你", "who_staff": "MacYun 技术支持", "colon": "：", "view_thread": "查看对话", "hide_thread": "收起", "reply_label": "回复", "reply_hint": "补充情况，或回答技术支持的问题", "reply_send": "发送回复", "close_ticket": "关闭工单", "closed_note": "这个工单已关闭。如果问题又出现了，直接在下面回复，工单会重新打开。", "ticket_send": "提交工单", "ticket_sent": "工单已提交。我们处理后会发邮件通知你，你也可以随时回到这里查看。", "err_ticket_short": "请把问题描述得具体一些。", "err_ticket_cat": "请选择问题类型。", "err_too_many_tickets": "你还有很多未关闭的工单，请先关闭已经解决的。", "sample_q1": "从今天上午开始，SSH 连接很慢，下载速度只有平时的一半左右。", "sample_a1": "查到原因了：机房上游线路今天上午有一段拥堵，现在已经恢复。麻烦你再测一下，如果还是慢，直接回复这个工单。", "sample_q2": "ChatGPT Pro 登录时提示账户需要验证，能帮忙处理一下吗？", "sample_a2": "已经在你的机器上重新完成验证，现在可以正常使用了。这个工单我们先关闭，有问题随时回复。", "tab_balance": "余额", "tab_api": "API", "w_note_plain": "下单和续费时选「账户余额」，就从这里扣款。", "w_note_credit": "余额不够时，可以先用欠费额度开机。欠费需要在 {days} 天内充值补齐。", "w_debt": "当前欠费 {amount}，请在 {date} 前充值补齐。", "w_overdue": "欠费 {amount} 已超过补款期限（{date}）。补齐之前不能开通新机器或续费，正在使用的机器不受影响。", "w_topup": "去付款", "w_topup_go": "去付款 · {amount}", "w_note_alipay": "支付宝按 1 美元 = {rate} 元换算成人民币付款。", "w_note_usdt": "用 USDT 按美元金额等值付款，可以在收银台选择网络。", "w_custom": "其他金额", "w_paid": "充值已到账，余额已经更新。", "w_waiting": "正在确认付款。到账后余额会自动更新，你可以先离开这个页面。", "w_dev": "模拟付款（开发模式）", "k_topup": "充值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "调整", "t_order": "订单 {no}", "more": "显示更早的记录", "sample_adjust": "网络故障补偿", "sample_key": "CI 构建服务器", "api_apply": "提交申请", "api_rejected": "上次的申请没有通过，补充说明后可以重新提交。", "api_review_note": "审核说明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "只读", "scope_read_sub": "查询账户、配置、订单和设备，看不到机器密码", "scope_trade": "交易", "scope_trade_sub": "还能下单、续费，并读取连接信息", "key_meta": "创建于 {created} · {used}", "key_used": "最近使用 {time}，来自 {ip}", "key_unused": "还没有使用过", "key_ips": "IP 白名单：{ips}", "key_any_ip": "不限 IP", "key_create": "创建密钥", "key_revoke": "吊销", "key_revoke_confirm": "吊销后，使用这个密钥的程序会立即无法调用。确定吊销吗？", "key_done": "我已保存", "keys_left": "还可以创建 {n} 个", "err_bad_amount": "请输入 10 到 10,000 之间的整数金额（美元）。", "err_insufficient_funds": "余额和可用额度不够支付这笔订单，请先充值，或换一种付款方式。", "err_account_overdue": "账户欠费已逾期，充值补齐后才能开通新机器或续费。", "err_use_case_short": "请把用途写得具体一些，至少 20 个字。", "err_already_applied": "你已经提交过申请了，请等待审核结果。", "err_api_closed": "暂时不接受新的 API 申请。", "err_api_suspended": "你的 API 权限已停用，请联系客服。", "err_api_not_approved": "API 权限还没有开通。", "err_too_many_keys": "有效密钥已经到上限，请先吊销不用的密钥。", "err_key_name": "请给密钥起个名字。", "err_bad_ip": "IP 白名单里有无法识别的地址，请检查格式。", "autorenew_on": "开启自动续费", "autorenew_off": "关闭自动续费", "autorenew_note": "自动续费已开启：到期前 2 天从账户余额续费 1 个月。余额不够时我们会发邮件提醒。", "self_title": "维护", "self_reboot": "重启", "self_reset": "重置系统", "self_reset_close": "取消重置", "self_idle": "卡住或连不上时，可以在这里自己重启这台 Mac。", "self_reboot_running": "正在重启，大约 2 分钟后就能重新连接。", "self_reset_running": "正在重置，大约需要 10 分钟。完成后连接密码会更新，我们也会发邮件通知你。", "self_done_reboot": "{time} 已重启。", "self_done_reset": "{time} 已重置，连接密码已更新。", "self_failed": "{time} 的操作没有完成。我们已经收到通知，会尽快处理。", "self_offline": "这台 Mac 现在联系不上，我们已经收到通知。恢复后，离线的时间会自动补到你的租期里。", "self_unavailable": "这台 Mac 暂时不支持自助重启和重置，需要时请提交工单。", "self_old": "管理程序正在更新，请几分钟后再试。", "reset_warn": "重置会删除这台 Mac 上你的用户账户，以及里面的全部文件和应用设置，换成一个全新的账户；登录密码和远程连接密码都会更换。删除后无法恢复，请先备份需要的文件。macOS 和预装的软件会保留。", "reset_erase": "确认重置并删除全部数据", "reboot_confirm": "现在重启这台 Mac？正在运行的程序会被关闭。", "comp_line": "{time}：离线约 {minutes} 分钟，已补偿 {hours} 小时租期。", "comp_manual": "{time}：已为你延长 {hours} 小时租期。", "receipt": "收据", "bill_saved": "开票信息已保存，之后开出的收据会使用新的信息。", "err_captcha_failed": "人机验证没有通过，请重试。", "err_machine_offline": "这台 Mac 现在联系不上，暂时不能操作。我们已经收到通知。", "err_job_running": "上一次重启或重置还没完成，请稍等。", "err_locked": "租期已结束，续费后才能操作。", "err_inactive": "这台设备没有在使用中。", "err_no_agent": "这台 Mac 不支持自助操作，请提交工单。", "err_agent_old": "管理程序正在更新，请几分钟后再试。", "err_webhook_https_only": "Webhook 地址需要以 https:// 开头。", "err_webhook_bad_url": "这个地址不能用作 Webhook。", "err_webhook_private_address": "Webhook 地址必须是公网地址，不能是内网或本机地址。", "err_webhook_unresolvable": "这个域名解析不到，请检查地址。", "err_webhook_limit": "最多只能添加 5 个地址，请先删除一个。", "wh_all": "全部事件", "wh_all_sub": "以后新增的事件也会推送", "wh_add": "添加地址", "wh_test": "发送测试", "wh_delete": "删除", "wh_enable": "重新启用", "wh_last_ok": "最近一次成功送达：{time}", "wh_never": "还没有成功送达过", "wh_fail": "最近的错误：{error}", "wh_off": "已停用：{why}", "wh_left": "还可以添加 {n} 个地址", "wh_test_sent": "已发送测试事件，几秒内到达。", "wh_delete_confirm": "删除这个地址？之后的事件不会再推送给它。", "wh_secret_title": "签名密钥", "wh_secret_note": "这是唯一一次显示完整密钥，请现在复制保存。用它校验每个请求头里的 Macyun-Signature。", "ev_order_paid": "订单付款成功", "ev_device_ready": "机器已开通", "ev_device_renewed": "续费到账", "ev_device_expiring": "即将到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "机器已收回", "ev_device_compensated": "故障补偿", "ev_device_reset": "重置完成", "ev_order_refunded": "订单退款", "otp_note": "这个账户开启了两步验证。输入验证器 App 里的 6 位数字；手机不在身边时，可以用一个恢复码。", "err_otp_required": "请输入两步验证码。", "err_bad_otp": "验证码不对或已经用过。请输入验证器 App 里新出现的 6 位数字，或一个没用过的恢复码。", "blurb_mini": "M4、M6、M5 Pro 芯片可选", "blurb_studio": "M5 Max、M5 Ultra 芯片可选", "chip": "{c} 芯片", "tier": "{name} · ${usd} 档", "tier_full": "{name} · ${usd} 档", "term1": "月付", "term3": "季付", "term6": "半年付", "term12": "年付", "off": "{z} 折", "pay_alipay": "支付宝", "pay_alipay_sub": "扫码或跳转 App 付款", "pay_wechat": "微信支付", "pay_wechat_sub": "微信扫码付款", "cpu": "{n} 核中央处理器", "gpu": "{n} 核图形处理器", "mem": "{n}GB 统一内存", "ssd": "{s} 固态硬盘", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n} 个月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "{p}/月起", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} 起", "variant": "{cpu}、{gpu}", "needs": "需搭配 {gpu}", "none": "不需要", "none_sub": "不加购", "official": "官方价 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "折合 {p}/月", "short": "{chip} · {mem} · {ssd}", "line": "{chip}，{cpu}、{gpu}，{mem}，{ssd}。托管在柬埔寨金边机房，配独享家庭宽带和独立 IP。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "账号保障", "guard_sub": "订阅期内账号被服务商停用，48 小时内免费换一个同档位的新账号。仅限在这台机器上写代码使用。", "guard_name": "{name}（含账号保障）", "stock_in": "现货 · 付款后自动开通", "stock_pre": "预定 · 72 小时内开通", "stock_unknown": "现货自动开通 · 预定 72 小时内", "cny": "¥{n}", "pay_cny": "通过{method}支付 {cny} · 1 美元 = {rate} 元", "pay_via": "通过{method}付款", "notify_to": "开通通知和账单会发到你的账户邮箱 {email}。", "notify_account": "开通通知和账单会发到你的账户邮箱。", "promo_apply": "使用", "promo_checking": "正在验证…", "promo_applied": "已使用折扣码 {code}", "promo_remove": "移除", "promo_row": "折扣码 {code}", "promo_invalid": "这个折扣码无效，请检查后重新输入。", "promo_expired": "这个折扣码已经过期。", "promo_not_started": "这个折扣码还没到使用时间。", "promo_used_up": "这个折扣码已经被领完了。", "promo_wrong_model": "这个折扣码不适用于当前机型。", "promo_min_months": "这个折扣码需要选择更长的租期才能使用。", "promo_new_only": "这个折扣码只能用于新租，不能用于续费。", "promo_already_used": "你已经用过这个折扣码了。", "submit": "提交订单并付款", "pay_usdt": "加密货币", "pay_usdt_sub": "用 USDT 付款，可选多条网络", "pay_balance": "账户余额", "pay_balance_sub": "可用 {n}", "pay_usdt_line": "用加密货币支付等值 {usd} 的 USDT", "pay_balance_line": "从账户余额扣除 {usd}", "member_row": "专属折扣", "member_ai_row": "AI 订阅专属折扣", "err_email_unavailable": "这个邮箱不能用来免注册购买。请换一个邮箱，或者登录后再下单。", "err_guest_unpaid": "这个邮箱下没付款的订单太多了。请先把它们付完，或者等它们超时自动取消后再下单。", "err_signed_in": "你已经登录了，请刷新页面后再下单。", "load_failed": "暂时无法载入商品，请刷新页面再试。", "empty": "暂无上架商品", "st_in": "现货", "st_pre": "预定", "st_out": "售罄", "cta_buy": "选购 ›", "cta_view": "查看 ›", "sample_steam": "Steam 钱包充值卡（美区）", "sample_steam_eu": "Steam 钱包充值卡（欧元区）", "sample_apple": "Apple 礼品卡（美区）", "sample_play": "Google Play 礼品卡（美区）", "sample_region": "仅限美国区账户", "sample_region_eu": "仅限欧元区账户", "sample_intro": "Claude Pro 个人会员，按月购买。", "sample_how1": "付款后，在订单页查看兑换码。", "sample_how2": "按订单页上的说明完成开通。", "sample_how3": "遇到问题，带上订单号联系客服。", "eyebrow": "会员与礼品卡", "eyebrow_no": "订单 {no}", "p_title_loading": "正在载入商品。", "p_title_missing": "找不到这个商品。", "p_not_found": "它可能已经下架，或者链接不完整。", "back_all": "看看全部商品 ›", "balance_signin": "登录后可用", "left_n": "现货，仅剩 {n} 份", "st_in_long": "现货，付款后立即发货", "st_pre_long": "预定，最晚 {h} 小时内发货", "ship_now": "付款后立即发货", "ship_pre": "预定，最晚 {h} 小时内发货", "qty_hint": "每单最多 {n} 份。", "submit_login": "登录后购买", "err_not_for_sale": "这个商品暂时不卖了，请刷新页面看看其他规格。", "err_bad_quantity": "数量不对，请重新选择。", "err_over_limit": "这个商品有每日购买限额，你的额度已经用完，请明天再买。", "err_out_of_stock": "这个规格刚刚卖完了，请换一个规格。", "err_not_delivered": "这个订单还没有发货。", "step_ship": "发货", "step_view": "查看兑换码", "state_wait": "预定中，最晚 {time} 前发货", "state_ready": "可以查看了", "state_shown": "已查看", "title_sent": "你的订单已经发货。", "sub_sent": "兑换码已经准备好，可以在下面查看。", "sub_shown": "兑换码在下面，请尽快使用。", "title_wait": "付款成功，已为你预定。", "sub_wait": "{item} 暂时没有现货，最晚 {time} 前发货。到货后我们会发邮件提醒你回来查看。", "foot_wait": "发货前可以随时联系客服申请全额退款。", "sub_card_refunded": "款项已经退回，退款去向见我们发给你的邮件。", "copy_all": "全部复制", "download": "下载为文本文件", "codes_note": "如果兑换码无法使用，请联系客服并提供订单号。", "reveal": "显示兑换码", "card_view_codes": "查看兑换码", "badge_new": "新品", "badge_hot": "热卖", "badge_sale": "特惠", "badge_pick": "推荐", "sample_pro": "个人会员，按月购买", "sample_max5": "5 小时和每周用量都是 Pro 的 5 倍", "sample_max20": "每周用量是 Pro 的 10 倍", "sample_m1": "1 个月", "sample_m3": "3 个月", "sample_m6": "6 个月", "sample_m12": "12 个月", "hl_label": "商品亮点", "sample_hl1": "有现货，付款后立即发货", "sample_hl2": "按月购买，用多久买多久", "sample_hl3": "支持支付宝和 USDT", "sample_body": "Claude Pro 个人会员，适合每天都会用到 Claude 的个人。付款后在订单页查看兑换码，按订单页上的步骤兑换到你自己的账户。", "sample_note1": "仅限个人账户使用，兑换前请确认登录的是要开通的账户。", "sample_note2": "兑换码显示后视为已交付，不支持无理由退款。", "skip_content": "跳转到主要内容", "code_example": "代码示例", "script_unavailable": "此功能需要加载脚本。请刷新页面，或联系支持。", "retry": "重试", "status_unavailable": "暂时无法获取最新状态。", "checking_payment": "正在确认付款。若已付款，请稍后重试查询。", "confirm_payment": "确认本次应付金额：{amount}。", "price_changed": "当前报价已变更。请再次提交以查看并确认最新金额。", "billing_duplicate_unknown": "暂时无法确认操作结果。请重试当前操作，或先查看你的订单和余额。"};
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
    const live = !!this.props.live;
    const P = MacyunRT.prices({"mac": [{"model": "Mac mini", "first": 1, "chips": [{"chip": "M4", "base": 9990, "variants": [[10, 10, 0]], "memory": [[16, 0], [24, 4000]], "storage": [[256, 0], [512, 4000]]}, {"chip": "M6", "base": 11900, "variants": [[12, 12, 0]], "memory": [[16, 0], [24, 4000], [32, 8000]], "storage": [[256, 0], [512, 4000], [1024, 10000], [2048, 20000]]}, {"chip": "M5 Pro", "base": 19900, "variants": [[15, 16, 0], [18, 20, 2000]], "memory": [[24, 0], [48, 12000], [64, 20000]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}]}, {"model": "Mac Studio", "first": 0, "chips": [{"chip": "M5 Max", "base": 29900, "variants": [[18, 32, 0], [18, 40, 6000]], "memory": [[36, 0, [0]], [48, 0, [1]], [64, 8000, [1]], [128, 40000, [1]]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}, {"chip": "M5 Ultra", "base": 59900, "variants": [[30, 64, 0], [36, 80, 13000]], "memory": [[96, 0], [256, 80000], [512, 310000, [1]]], "storage": [[1024, 0], [2048, 10000], [4096, 30000], [8192, 70000], [16384, 150000]]}]}], "ai": {"gpt": [{"brand": "ChatGPT", "name": "Pro", "split": true, "official": 10000, "price": 10000, "guard": 5000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 20000, "price": 20000, "guard": 10000}, {"brand": "ChatGPT", "name": "Pro", "split": true, "official": 50000, "price": 50000, "guard": 25000}], "claude": [{"brand": "Claude", "name": "Pro", "split": false, "official": 2000, "price": 3000, "guard": 1000}, {"brand": "Claude", "name": "Max", "split": false, "official": 10000, "price": 15000, "guard": 5000}, {"brand": "Claude", "name": "Ultra", "split": false, "official": 20000, "price": 30000, "guard": 10000}], "gemini": [{"brand": "Google", "name": "AI Pro", "split": false, "official": 1999, "price": 1999, "guard": 1000}, {"brand": "Google", "name": "AI Ultra 5x", "split": false, "official": 9999, "price": 9999, "guard": 5000}, {"brand": "Google", "name": "AI Ultra 20x", "split": false, "official": 19999, "price": 19999, "guard": 10000}]}, "terms": [[1, 1], [3, 0.95], [6, 0.9], [12, 0.85]]}, this);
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
        orderHref: '/zh-cn/orders/?no=' + encodeURIComponent(d.order_no || ''),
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
          if (!live) { location.href = '/zh-cn/orders/'; return; }
          if (s.rbusy || !pays[payIdx]) return;
          const pk = pays[payIdx].key;
          const path = '/api/devices/' + d.id + '/renew';
          this.setState({ rbusy: true, rerr: '' });
          MacyunRT.checkout(path, path + '/quote', { months, pay_method: pk, lang: L.lang }, { months }, me.id, approve(pk)).then((r) => {
            if (r.status === 401) { this.signIn(); return; }
            if (!r.ok) { this.setState({ rbusy: false, rerr: r.cancelled ? '' : checkoutError(r) }); return; }
            location.href = r.data.pay_url || ('/zh-cn/orders/?no=' + encodeURIComponent(r.data.no));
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
                         { no: 'CD20261203004417', status: 'preorder', product: 'Claude Max', label: L.sample_m1, qty: 1, total: 10900 }];
    const cardRows = ((live ? s.cardOrders : sampleCards) || []).map((o) => {
      const view = '/zh-cn/cards/order/?no=' + encodeURIComponent(o.no);
      const act = { unpaid: L.act_pay, preorder: L.act_progress, delivered: L.card_view_codes }[o.status] || L.act_view;
      return { no: o.no, item: o.product + ' · ' + o.label, qty: o.qty, amount: usd(o.total), ...(opill[o.status] || opill.unpaid), action: act, href: view,
               hasReceipt: !!receipts['c:' + o.no], receiptHref: receipts['c:' + o.no] ? receiptHref(receipts['c:' + o.no]) : '', receiptText: L.receipt };
    });
    const orderRows = (orders || []).map((o) => {
      const view = '/zh-cn/orders/?no=' + encodeURIComponent(o.no);
      const act = {
        unpaid: [L.act_pay, view], preorder: [L.act_progress, view], delivered: [L.act_view, view], refunded: [L.act_view, view],
        cancelled: [L.act_reorder, o.model === 'Mac Studio' ? '/zh-cn/configure/mac-studio/' : '/zh-cn/configure/mac-mini/']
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
        if (!live) { location.href = '/zh-cn/login/'; return; }
        MacyunRT.api('POST', '/api/auth/logout').then(() => {
          if (window.MacyunNav) window.MacyunNav.signedOut();
          location.href = '/zh-cn/login/';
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

MacyunRT.mount(Component, {"live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主导航\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-cn/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"菜单\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-cn/mac-mini/\">Mac mini</a>\n<a href=\"/zh-cn/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-cn/hosting/\">设备托管</a>\n<a href=\"/zh-cn/cards/\">Claude 代开<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-cn/support/\">技术支持</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-cn/account/\">我的设备</a>\n<a class=\"gn-login\" href=\"/zh-cn/login/\">登录</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"账户菜单\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-cn/account/?tab=overview\">账户概览</a>\n<a href=\"/zh-cn/account/?tab=devices\">我的设备</a>\n<a href=\"/zh-cn/account/?tab=orders\">订单记录</a>\n<a href=\"/zh-cn/account/?tab=orders#cards\">会员与礼品卡订单</a>\n<a href=\"/zh-cn/account/?tab=balance\">余额</a>\n<a href=\"/zh-cn/account/?tab=tickets\">工单</a>\n<a href=\"/zh-cn/account/?tab=settings\">账户设置</a>\n<button type=\"button\" class=\"gn-out\">退出登录</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#account/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">账户</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">我的设备</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{email}} · <button type=\"button\" onClick=\"{{logout}}\" style=\"padding: 0; background: none; border: 0; color: #0066cc; font-size: inherit\">退出登录</button></p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 32px; padding-bottom: 104px\">\n<sc-if value=\"{{loading}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; color: #6e6e73\">{{loadingText}}</p></sc-if>\n<sc-if value=\"{{loadFailed}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{loadError}}</p><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n<sc-if value=\"{{showTabs}}\" hint-placeholder-val=\"{{ true }}\">\n<div class=\"acct-tabs\" style=\"display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7\">\n<sc-for list=\"{{tabs}}\" as=\"t\" hint-placeholder-count=\"6\">\n<button id=\"account-tab-{{t.index}}\" type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}\">{{t.name}}</button>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<sc-if value=\"{{showMac}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{noDevices}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">你还没有租用设备</h2>\n<p style=\"margin-top: 8px; font-size: 17px; line-height: 1.47; color: #424245\">选好配置并付款，有现货的机器会立即开通，连接信息就显示在这里。</p>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; gap: 12px\"><a class=\"btn\" href=\"/zh-cn/configure/mac-mini/\">选配 Mac mini</a><a class=\"btn2\" href=\"/zh-cn/configure/mac-studio/\">选配 Mac Studio</a></div>\n</div>\n</sc-if>\n<sc-for list=\"{{devices}}\" as=\"d\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px\">\n<div style=\"display: flex; align-items: center; gap: 18px\">\n<div aria-hidden=\"true\" style=\"flex: none; width: 64px; height: 64px; border-radius: 16px; background: #fff; display: flex; align-items: center; justify-content: center\"><svg aria-hidden=\"true\" width=\"30\" height=\"30\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg></div>\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">{{d.name}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.spec}}</p>\n</div>\n</div>\n<span style=\"display: inline-flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{d.pillBg}}; color: {{d.pillInk}}; font-size: 13px; font-weight: 600\"><span aria-hidden=\"true\" style=\"width: 8px; height: 8px; border-radius: 50%; box-sizing: border-box; {{d.pillDot}}\"></span>{{d.pillText}}</span>\n</div>\n<sc-if value=\"{{d.active}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 24px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">连接信息 <span style=\"font-weight: 400; color: #6e6e73\">· SSH、UU 远程、向日葵</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.rows}}\" as=\"r\" hint-placeholder-count=\"8\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt style=\"color: #6e6e73\">{{r.label}}</dt><dd style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; overflow-wrap: anywhere\">{{r.value}}</span><sc-if value=\"{{r.secret}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{r.toggle}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.toggleText}}</button></sc-if><button type=\"button\" onClick=\"{{r.copy}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.copyText}}</button></dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">AI 订阅 <span style=\"font-weight: 400; color: #6e6e73\">· 由我们在这台机器上开通</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.ai}}\" as=\"a\" hint-placeholder-count=\"2\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt>{{a.name}}</dt><dd style=\"color: {{a.ink}}; font-weight: 600\">{{a.status}}</dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasSelf}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 16px 24px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px\">\n<div style=\"min-width: 0; max-width: 640px\">\n<h3 style=\"font-size: 14px; font-weight: 600; line-height: 1.43\">{{d.selfTitle}}</h3>\n<p role=\"status\" style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{d.selfInk}}\">{{d.selfText}}</p>\n</div>\n<sc-if value=\"{{d.selfButtons}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px\">\n<button type=\"button\" onClick=\"{{d.reboot}}\" disabled=\"{{d.selfBusy}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.rebootText}}</button>\n<sc-if value=\"{{d.canReset}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.toggleReset}}\" disabled=\"{{d.selfBusy}}\" aria-expanded=\"{{d.resetOpen}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e\">{{d.resetText}}</button></sc-if>\n</div>\n</sc-if>\n</div>\n<sc-if value=\"{{d.resetOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{d.resetGo}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 14px\">\n<p role=\"alert\" style=\"max-width: 680px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.resetWarn}}</p>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"reset-pw\">当前密码</label>\n</div>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{d.selfBusy}}\" style=\"background: #b3261e\">{{d.resetGoText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{d.hasSelfErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.selfErr}}</p></sc-if>\n<sc-for list=\"{{d.comps}}\" as=\"c\" hint-placeholder-count=\"1\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{c.text}}</p>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 20px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{d.note}}</p>\n</sc-if>\n<div style=\"margin-top: 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 28px\">\n<p style=\"font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.dates}}</p>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px\">\n<a href=\"/zh-cn/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">连接指南 ›</a>\n<sc-if value=\"{{d.canReport}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.report}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">报修 ›</button></sc-if>\n<sc-if value=\"{{d.pending}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{d.orderHref}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">查看进度 ›</a></sc-if>\n<sc-if value=\"{{d.canAuto}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{d.toggleAuto}}\" aria-pressed=\"{{d.autoOn}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.autoText}}</button></sc-if>\n<sc-if value=\"{{d.canRenew}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" class=\"btn\" onClick=\"{{d.toggleRenew}}\">{{d.renewBtn}}</button></sc-if>\n</div>\n</div>\n<sc-if value=\"{{d.autoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{d.autoNote}}</p>\n</sc-if>\n<sc-if value=\"{{d.renewOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 20px; background: #fff; border-radius: 12px; padding: 24px\">\n<h3 style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">续费 {{d.name}}</h3>\n<div style=\"margin-top: 14px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.terms}}\" as=\"t\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{t.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{t.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{t.sub}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.pays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"button\" class=\"btn\" onClick=\"{{d.renewGo}}\" disabled=\"{{d.renewBusy}}\">{{d.renewGoText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{d.renewNote}}</span>\n</div>\n<sc-if value=\"{{d.hasRenewErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; color: #b3261e\">{{d.renewErr}}</p></sc-if>\n</div>\n</sc-if>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showOrders}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 16px; overflow-x: auto\">\n<sc-if value=\"{{noOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 24px 0; font-size: 17px; color: #6e6e73\">还没有订单。</p></sc-if>\n<div role=\"table\" aria-label=\"订单记录\" style=\"min-width: 900px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">订单号</span><span role=\"columnheader\">配置</span><span role=\"columnheader\">租期</span><span role=\"columnheader\">金额</span><span role=\"columnheader\">支付方式</span><span role=\"columnheader\">状态</span><span role=\"columnheader\">操作</span>\n</div>\n<sc-for list=\"{{orders}}\" as=\"o\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.spec}}</span><span role=\"cell\">{{o.term}}</span><span role=\"cell\">{{o.amount}}</span><span role=\"cell\">{{o.pay}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n<section id=\"cards\" aria-labelledby=\"cards-h\" style=\"margin-top: 48px\">\n<h2 id=\"cards-h\" style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">会员与礼品卡订单</h2>\n<sc-if value=\"{{noCardOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 16px 0 8px; font-size: 17px; color: #6e6e73\">还没有订单。<a href=\"/zh-cn/cards/\">去选购 ›</a></p></sc-if>\n<sc-if value=\"{{hasCardOrders}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 8px; overflow-x: auto\">\n<div role=\"table\" aria-labelledby=\"cards-h\" style=\"min-width: 760px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">订单号</span><span role=\"columnheader\">商品</span><span role=\"columnheader\">数量</span><span role=\"columnheader\">金额</span><span role=\"columnheader\">状态</span><span role=\"columnheader\">操作</span>\n</div>\n<sc-for list=\"{{cardOrders}}\" as=\"o\" hint-placeholder-count=\"2\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.item}}</span><span role=\"cell\">{{o.qty}}</span><span role=\"cell\">{{o.amount}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n</sc-if>\n</section>\n</sc-if>\n<sc-if value=\"{{showWallet}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{hasWInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: {{wInfoInk}}\">{{wInfo}}</p></sc-if>\n<sc-if value=\"{{retryTopup}}\"><button class=\"btn2\" type=\"button\" onClick=\"{{checkTopup}}\" style=\"margin-top: 12px\">{{retryText}}</button></sc-if>\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-end; gap: 24px 64px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">账户余额</p><p style=\"margin-top: 4px; font-size: 48px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: {{wBalInk}}\">{{wBalance}}</p></div>\n<sc-if value=\"{{wHasCredit}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; gap: 24px 48px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">欠费额度</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wCredit}}</p></div>\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">可用</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wAvail}}</p></div>\n</div>\n</sc-if>\n</div>\n<p style=\"margin-top: 16px; max-width: 680px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{wNote}}</p>\n<sc-if value=\"{{wHasDebt}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; max-width: 680px; font-size: 17px; line-height: 1.47; font-weight: 600; color: {{wDebtInk}}\">{{wDebt}}</p></sc-if>\n</div>\n<form onSubmit=\"{{topupGo}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">充值</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">充值到账后，下单和续费时选「账户余额」就能直接扣款，不用每次付款。余额以美元计。</p>\n</div>\n<div role=\"group\" aria-labelledby=\"w-amt-h\">\n<p id=\"w-amt-h\" style=\"font-size: 14px; font-weight: 600\">充值金额</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{amounts}}\" as=\"m\" hint-placeholder-count=\"5\">\n<button type=\"button\" aria-pressed=\"{{m.on}}\" onClick=\"{{m.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{m.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 56px\"><span style=\"font-size: 17px; font-weight: 600\">{{m.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{wCustom}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 320px\">\n<input id=\"w-amount\" type=\"text\" inputmode=\"numeric\" maxlength=\"5\" placeholder=\"10 – 10000\">\n<label for=\"w-amount\">其他金额（美元）</label>\n</div>\n</sc-if>\n<div role=\"group\" aria-labelledby=\"w-pay-h\">\n<p id=\"w-pay-h\" style=\"font-size: 14px; font-weight: 600\">付款方式</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tpays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{p.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{topupBusy}}\">{{topupText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{topupNote}}</span>\n</div>\n<sc-if value=\"{{hasTopupErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{topupErr}}</p></sc-if>\n<sc-if value=\"{{showDevTopup}}\" hint-placeholder-val=\"{{ false }}\"><div><button type=\"button\" class=\"btn2\" onClick=\"{{devTopup}}\">{{devTopupText}}</button></div></sc-if>\n</form>\n<div>\n<h2 style=\"margin-top: 20px; font-size: 24px; font-weight: 600; line-height: 1.17\">余额明细</h2>\n<sc-if value=\"{{noTxns}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 20px 0; font-size: 17px; color: #6e6e73\">还没有余额变动。</p></sc-if>\n<div style=\"margin-top: 12px; overflow-x: auto\">\n<div role=\"table\" aria-label=\"余额明细\" style=\"min-width: 640px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">时间</span><span role=\"columnheader\">明细</span><span role=\"columnheader\" style=\"text-align: right\">金额</span><span role=\"columnheader\" style=\"text-align: right\">余额</span>\n</div>\n<sc-for list=\"{{txns}}\" as=\"x\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; align-items: center; min-height: 60px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{x.at}}</span><span role=\"cell\"><span style=\"font-weight: 600\">{{x.kind}}</span> <span style=\"color: #6e6e73\">{{x.detail}}</span><sc-if value=\"{{x.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"> · <a href=\"{{x.receiptHref}}\" target=\"_blank\" rel=\"noopener\">{{x.receiptText}}</a></sc-if></span><span role=\"cell\" style=\"text-align: right; font-weight: 600; color: {{x.ink}}\">{{x.amount}}</span><span role=\"cell\" style=\"text-align: right\">{{x.after}}</span>\n</div>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{moreTxns}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{loadMore}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{moreText}}</button></sc-if>\n</div>\n</div>\n</sc-if>\n<sc-if value=\"{{showTickets}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px\">\n<p style=\"max-width: 640px; font-size: 17px; line-height: 1.47; color: #424245\">遇到连接、网络或硬件问题，在这里告诉我们。我们按提交顺序处理，有回复时会发邮件通知你。</p>\n<button type=\"button\" class=\"{{composeClass}}\" onClick=\"{{toggleCompose}}\">{{composeText}}</button>\n</div>\n<sc-if value=\"{{composeOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{sendTicket}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">新建工单</h2>\n<div role=\"group\" aria-labelledby=\"t-dev-h\">\n<p id=\"t-dev-h\" style=\"font-size: 14px; font-weight: 600\">涉及的设备</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tdevices}}\" as=\"x\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{x.on}}\" onClick=\"{{x.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{x.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{x.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{x.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div role=\"group\" aria-labelledby=\"t-cat-h\">\n<p id=\"t-cat-h\" style=\"font-size: 14px; font-weight: 600\">问题类型</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tcats}}\" as=\"c\" hint-placeholder-count=\"6\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{c.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"t-body\" rows=\"5\" placeholder=\"例如：从什么时候开始的、做过哪些操作、看到了什么提示\"></textarea>\n<label for=\"t-body\">问题描述</label>\n</div>\n<sc-if value=\"{{hasTicketErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{ticketErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{ticketBusy}}\">{{sendTicketText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{hasTicketInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{ticketInfo}}</p></sc-if>\n<sc-if value=\"{{noTickets}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">你还没有提交过工单。</p></sc-if>\n<sc-for list=\"{{tickets}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 20px\">\n<div style=\"min-width: 0\">\n<h2 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.title}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n</div>\n<span style=\"display: inline-flex; align-items: center; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 13px; font-weight: 600\">{{k.statusText}}</span>\n</div>\n<sc-if value=\"{{k.showPreview}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"margin-top: 14px; font-size: 17px; line-height: 1.47; color: #424245; overflow-wrap: anywhere\">{{k.preview}}</p></sc-if>\n<sc-if value=\"{{k.open}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 10px\">\n<sc-for list=\"{{k.messages}}\" as=\"m\" hint-placeholder-count=\"2\">\n<div style=\"background: {{m.bg}}; border-radius: 12px; padding: 14px 18px\">\n<p style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{m.who}} · {{m.at}}</p>\n<p style=\"margin-top: 6px; font-size: 17px; line-height: 1.47; white-space: pre-wrap; overflow-wrap: anywhere\">{{m.body}}</p>\n</div>\n</sc-for>\n</div>\n<sc-if value=\"{{k.isClosed}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.closedNote}}</p></sc-if>\n<form onSubmit=\"{{k.send}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 12px\">\n<div class=\"ff\">\n<textarea id=\"{{k.replyId}}\" rows=\"3\" placeholder=\"{{k.replyHint}}\"></textarea>\n<label for=\"{{k.replyId}}\">{{k.replyLabel}}</label>\n</div>\n<sc-if value=\"{{k.hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{k.err}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{k.busy}}\">{{k.sendText}}</button>\n<sc-if value=\"{{k.canClose}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{k.close}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.closeText}}</button></sc-if>\n</div>\n</form>\n</sc-if>\n<button type=\"button\" onClick=\"{{k.toggle}}\" aria-expanded=\"{{k.open}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.toggleText}}</button>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showApi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{apiIntro}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">用 API 开通机器</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">适合需要批量或自动开通 Mac 的团队：你的程序可以查询配置和库存、从账户余额下单开通、续费，并读取连接信息。API 权限需要单独申请，审核通过后就能创建密钥。</p>\n<a href=\"/zh-cn/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">阅读 API 文档 ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiRejected}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #b64400\">{{apiRejectedText}}</p></sc-if>\n<sc-if value=\"{{apiForm}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{applyApi}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">申请 API 权限</h2>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px\">\n<div class=\"ff\">\n<input id=\"a-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"a-company\">公司或团队（选填）</label>\n</div>\n<div class=\"ff\">\n<input id=\"a-site\" type=\"text\" maxlength=\"255\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"a-site\">网站（选填）</label>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"a-use\" rows=\"4\" placeholder=\"例如：CI 流水线每天自动开通 3 台 Mac mini 编译 iOS 应用，用完续费或到期释放\"></textarea>\n<label for=\"a-use\">用途</label>\n</div>\n<div role=\"group\" aria-labelledby=\"a-vol-h\">\n<p id=\"a-vol-h\" style=\"font-size: 14px; font-weight: 600\">预计每月开通</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{volumes}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{v.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"a-contact\" type=\"text\" maxlength=\"120\" placeholder=\"微信号或 Telegram\">\n<label for=\"a-contact\">联系方式（选填）</label>\n</div>\n<sc-if value=\"{{hasApplyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{applyErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{applyBusy}}\">{{applyBtn}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{apiPending}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">申请已提交</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">我们会尽快审核，结果会发到你的邮箱。审核期间可以先读一读 API 文档。</p>\n<a href=\"/zh-cn/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">阅读 API 文档 ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiClosed}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">暂不接受新的 API 申请</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">如果你需要批量开通，请提交工单告诉我们。</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiSuspended}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">API 权限已停用</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">你的密钥目前都无法使用。如有疑问，请提交工单联系我们。</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiOn}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<p style=\"max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">程序在请求头里带上密钥就能调用。只读密钥只能查询；交易密钥可以下单、续费，并能读取机器的连接信息，请只交给你信任的程序。</p>\n<a href=\"/zh-cn/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">API 文档 ›</a>\n</div>\n<sc-if value=\"{{hasNewKey}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">新密钥已创建</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">这是唯一一次显示完整密钥，请现在复制，保存到安全的地方。</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newKey}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copyKey}}\">{{copyKeyText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneKey}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{noKeys}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">还没有密钥。</p></sc-if>\n<sc-for list=\"{{keys}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.name}} <span style=\"display: inline-flex; align-items: center; min-height: 26px; margin-left: 8px; padding: 0 12px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 12px; font-weight: 600; vertical-align: middle\">{{k.scope}}</span></h3>\n<p style=\"margin-top: 6px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px; color: #424245\">{{k.hint}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.ips}}</p>\n</div>\n<button type=\"button\" onClick=\"{{k.revoke}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{k.revokeText}}</button>\n</article>\n</sc-for>\n<form onSubmit=\"{{makeKey}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">创建密钥</h3>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-name\" type=\"text\" maxlength=\"60\" placeholder=\"例如：CI 构建服务器\">\n<label for=\"k-name\">名称</label>\n</div>\n<div role=\"group\" aria-labelledby=\"k-scope-h\">\n<p id=\"k-scope-h\" style=\"font-size: 14px; font-weight: 600\">权限</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{scopes}}\" as=\"c\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{c.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{c.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<textarea id=\"k-ips\" rows=\"2\" placeholder=\"203.0.113.10\"></textarea>\n<label for=\"k-ips\">IP 白名单（选填）</label>\n</div>\n<p style=\"margin-top: -12px; font-size: 12px; line-height: 1.5; color: #6e6e73\">每行一个 IP 地址或网段，例如 203.0.113.10 或 203.0.113.0/24。留空表示不限。</p>\n<sc-if value=\"{{needPw}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"k-pw\">当前密码</label>\n</div>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.5; color: #6e6e73\">交易密钥可以花你的余额，创建时需要再确认一次登录密码。</p>\n</sc-if>\n<sc-if value=\"{{hasKeyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{keyErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{keyBusy}}\">{{keyBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{keysLeft}}</span></div>\n</form>\n<div style=\"margin-top: 36px; display: flex; flex-direction: column; gap: 20px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Webhook</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">不用反复查询：机器开通、续费、即将到期、故障补偿等事件发生时，我们把 JSON 推送到你服务器的地址，每个请求都带签名。格式和校验方法见 API 文档。</p>\n</div>\n<sc-if value=\"{{hasNewSecret}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{whSecretTitle}}</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{whSecretNote}}</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newSecret}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copySecret}}\">{{copySecretText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneSecret}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{hasWhInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{whInfo}}</p></sc-if>\n<sc-for list=\"{{hooks}}\" as=\"h\" hint-placeholder-count=\"1\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<p style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere\">{{h.url}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{h.events}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{h.ink}}\">{{h.state}}</p>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; gap: 4px 24px\">\n<sc-if value=\"{{h.canEnable}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{h.enable}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.enableText}}</button></sc-if>\n<button type=\"button\" onClick=\"{{h.test}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.testText}}</button>\n<button type=\"button\" onClick=\"{{h.remove}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{h.removeText}}</button>\n</div>\n</div>\n</article>\n</sc-for>\n<sc-if value=\"{{canAddHook}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{addHook}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">添加地址</h3>\n<div class=\"ff\" style=\"max-width: 560px\">\n<input id=\"w-url\" type=\"text\" maxlength=\"500\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"w-url\">Webhook 地址</label>\n</div>\n<div role=\"group\" aria-labelledby=\"w-ev-h\">\n<p id=\"w-ev-h\" style=\"font-size: 14px; font-weight: 600\">推送的事件</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{whEvents}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace\">{{v.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{v.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"w-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"w-pw\">当前密码</label>\n</div>\n<sc-if value=\"{{hasHookErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{hookErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{hookBusy}}\">{{hookBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{hooksLeft}}</span></div>\n</form>\n</sc-if>\n</div>\n</sc-if>\n</div>\n</sc-if>\n<sc-if value=\"{{showSettings}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{savePw}}\" style=\"margin-top: 32px; max-width: 460px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-direction: column; gap: 8px\"><span style=\"font-size: 14px; font-weight: 600\">登录邮箱</span><span style=\"font-size: 17px; line-height: 1.47\">{{email}}</span></div>\n<div class=\"ff\">\n<input id=\"acc-old\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"acc-old\">当前密码</label>\n</div>\n<div class=\"ff\">\n<input id=\"acc-new\" type=\"password\" autocomplete=\"new-password\" placeholder=\"至少 8 位，包含字母和数字\">\n<label for=\"acc-new\">新密码</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{pwBusy}}\" style=\"align-self: flex-start\">修改密码</button>\n<sc-if value=\"{{hasPwMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{pwInk}}\">{{pwMsg}}</p></sc-if>\n</form>\n<form onSubmit=\"{{saveBill}}\" style=\"margin-top: 56px; max-width: 560px; display: flex; flex-direction: column; gap: 18px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">开票信息</h2>\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #6e6e73\">会印在之后开出的收据上，已经开出的收据不会改变。收据在「订单」里打开，可以打印或保存为 PDF。</p>\n</div>\n<div class=\"ff\">\n<input id=\"bill-name\" type=\"text\" maxlength=\"120\" autocomplete=\"name\" placeholder=\" \">\n<label for=\"bill-name\">姓名（选填）</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"bill-company\">公司名称（选填）</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-tax\" type=\"text\" maxlength=\"64\" placeholder=\" \">\n<label for=\"bill-tax\">税号（选填）</label>\n</div>\n<div class=\"ff\">\n<textarea id=\"bill-addr\" rows=\"3\" placeholder=\" \"></textarea>\n<label for=\"bill-addr\">地址（选填）</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{billBusy}}\" style=\"align-self: flex-start\">保存开票信息</button>\n<sc-if value=\"{{hasBillMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{billInk}}\">{{billMsg}}</p></sc-if>\n</form>\n</sc-if>\n</sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"面包屑导航\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-cn/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">我的设备</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-cn/mac-mini/\">Mac mini</a><a href=\"/zh-cn/mac-studio/\">Mac Studio</a><a href=\"/zh-cn/configure/mac-mini/\">自选配置</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">托管</p><a href=\"/zh-cn/hosting/\">设备托管</a><a href=\"/zh-cn/hosting/apply/\">申请托管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">会员与礼品卡</p><a href=\"/zh-cn/cards/\">全部商品</a><a href=\"/zh-cn/account/?tab=orders#cards\">我的订单</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">账户</p><a href=\"/zh-cn/account/\">我的设备</a><a href=\"/zh-cn/login/\">登录</a><a href=\"/zh-cn/register/\">注册</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支持</p><a href=\"/zh-cn/support/\">技术支持</a><a href=\"/zh-cn/support/\">连接指南</a><a href=\"/zh-cn/support/\">联系客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-cn/developers/\">API 文档</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">条款</p><a href=\"/zh-cn/legal/terms/\">服务条款</a><a href=\"/zh-cn/legal/privacy/\">隐私政策</a><a href=\"/zh-cn/legal/refund/\">退款规则</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是独立运营的商家，与 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#account/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();