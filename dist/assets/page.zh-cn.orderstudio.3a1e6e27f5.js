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
    const L = {"lang": "zh-Hans", "money": "US${n}", "sep": ",", "dec": ".", "blurb_mini": "M4、M6、M5 Pro 芯片可选", "blurb_studio": "M5 Max、M5 Ultra 芯片可选", "chip": "{c} 芯片", "tier": "{name} · ${usd} 档", "tier_full": "{name} · ${usd} 档", "term1": "月付", "term3": "季付", "term6": "半年付", "term12": "年付", "off": "{z} 折", "pay_alipay": "支付宝", "pay_alipay_sub": "扫码或跳转 App 付款", "pay_wechat": "微信支付", "pay_wechat_sub": "微信扫码付款", "cpu": "{n} 核中央处理器", "gpu": "{n} 核图形处理器", "mem": "{n}GB 统一内存", "ssd": "{s} 固态硬盘", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n} 个月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "{p}/月起", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} 起", "variant": "{cpu}、{gpu}", "needs": "需搭配 {gpu}", "none": "不需要", "none_sub": "不加购", "official": "官方价 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "折合 {p}/月", "short": "{chip} · {mem} · {ssd}", "line": "{chip}，{cpu}、{gpu}，{mem}，{ssd}。托管在柬埔寨金边机房，配独享家庭宽带和独立 IP。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "封号包赔", "guard_sub": "限本机写代码使用。订阅期内被封，48 小时内免费补同档位新号。", "guard_name": "{name}（含封号包赔）", "stock_in": "现货 · 付款后自动开通", "stock_pre": "预定 · 72 小时内开通", "stock_unknown": "现货自动开通 · 预定 72 小时内", "cny": "¥{n}", "pay_cny": "通过{method}支付 {cny} · 1 美元 = {rate} 元", "pay_via": "通过{method}付款", "notify_to": "开通通知和账单会发到你的账户邮箱 {email}。", "notify_account": "开通通知和账单会发到你的账户邮箱。", "promo_apply": "使用", "promo_checking": "正在验证…", "promo_applied": "已使用折扣码 {code}", "promo_remove": "移除", "promo_row": "折扣码 {code}", "promo_invalid": "这个折扣码无效，请检查后重新输入。", "promo_expired": "这个折扣码已经过期。", "promo_not_started": "这个折扣码还没到使用时间。", "promo_used_up": "这个折扣码已经被领完了。", "promo_wrong_model": "这个折扣码不适用于当前机型。", "promo_min_months": "这个折扣码需要选择更长的租期才能使用。", "promo_new_only": "这个折扣码只能用于新租，不能用于续费。", "promo_already_used": "你已经用过这个折扣码了。", "submit": "提交订单并付款", "pay_usdt": "加密货币", "pay_usdt_sub": "用 USDT 付款，可选多条网络", "pay_balance": "账户余额", "pay_balance_sub": "可用 {n}", "pay_usdt_line": "用加密货币支付等值 {usd} 的 USDT", "pay_balance_line": "从账户余额扣除 {usd}", "member_row": "专属折扣", "member_ai_row": "AI 订阅专属折扣", "err_email_unavailable": "这个邮箱不能用来免注册购买。请换一个邮箱，或者登录后再下单。", "err_guest_unpaid": "这个邮箱下没付款的订单太多了。请先把它们付完，或者等它们超时自动取消后再下单。", "err_signed_in": "你已经登录了，请刷新页面后再下单。", "tab1": "我的设备", "tab2": "订单记录", "tab3": "账户设置", "st_delivered": "已交付", "st_unpaid": "待付款", "st_cancelled": "已取消", "pay_none": "未付款", "act_pay": "去付款", "act_progress": "查看进度", "act_reorder": "重新下单", "show": "显示", "hide": "隐藏", "copy": "复制", "copied": "已复制", "code_get": "获取验证码", "err_generic": "出了点问题，请稍后再试。", "err_network": "网络连接失败，请检查网络后再试。", "err_bad_request": "填写的信息有误，请检查后再试。", "err_bad_email": "请输入有效的邮箱地址。", "err_bad_login": "邮箱或密码不正确。", "err_disabled": "这个账户已被停用，请联系客服。", "err_too_many": "操作太频繁了，请稍等几分钟再试。", "err_code_wrong": "验证码不正确。", "err_code_expired": "验证码已失效，请重新获取。", "err_code_format": "请输入邮件里的 6 位验证码。", "err_email_taken": "这个邮箱已经注册过了，可以直接登录。", "err_weak_password": "密码至少 8 位，并且同时包含字母和数字。", "err_pw_mismatch": "两次输入的密码不一致。", "err_bad_password": "当前密码不正确。", "err_agree": "请先勾选同意服务条款、退款规则和隐私政策。", "err_agree_terms": "请先勾选同意服务条款和隐私政策。", "err_fill": "请把信息填写完整。", "err_login_required": "请先登录。", "err_pay_unavailable": "支付暂时不可用，请稍后再试或联系客服。", "err_too_many_unpaid": "你有太多未付款的订单，请先付款或取消其中一些。", "err_bad_pay_method": "这个支付方式暂时不可用，请换一种。", "err_not_unpaid": "这个订单已经不是待付款状态，请刷新页面。", "err_cannot_renew": "这台设备目前不能续费，请联系客服。", "err_not_found": "找不到相关记录，请刷新页面。", "submitting": "正在提交…", "loading": "正在载入…", "login_title": "登录", "login_sub": "管理你的设备和订单。", "sign_in": "登录", "register": "注册", "renew": "续费", "reset_title": "重设密码", "reset_sub": "用邮箱验证码设置一个新密码。", "signing_in": "正在登录…", "reset_go": "重设密码并登录", "code_again": "重新获取（{n} 秒）", "code_sent_to": "验证码已发送到 {email}，10 分钟内有效。", "st_running": "运行中", "st_preorder": "预定中", "st_expired": "已到期", "st_refunded": "已退款", "act_view": "查看", "row_ip": "独立 IP 地址", "row_ssh_user": "SSH 用户名", "row_ssh_password": "SSH 密码", "row_ssh": "SSH 命令", "row_uu_code": "UU 远程 设备代码", "row_uu_password": "UU 远程 连接密码", "row_sun_id": "向日葵 识别码", "row_sun_code": "向日葵 验证码", "ai_active": "已开通", "ai_pending": "开通中", "pending_note": "已收到付款。这台配置暂时没有现货，我们会在 {time} 前为你开通。开通后这里会显示连接信息，同时发邮件通知你。", "expired_note": "租期已于 {date} 到期。在数据保留期内续费，就能恢复使用。", "order_line": "订单 {no}", "dates": "{start}交付 · {end}到期", "dc_tw": "金边机房", "renew_close": "收起", "renew_go": "去付款 · {total}", "renew_note": "续费 {months}，从当前到期日顺延，机器和数据不变。", "renew_tag": "续费", "pw_saved": "密码已修改，其他设备上的登录已退出。", "tab_tickets": "工单", "new_ticket": "新建工单", "cancel": "取消", "no_device": "不涉及具体设备", "no_device_sub": "账户、付款或其他问题", "cat_connect": "无法连接", "cat_network": "网络与速度", "cat_hardware": "硬件或系统故障", "cat_ai": "AI 订阅", "cat_billing": "账单与续费", "cat_other": "其他问题", "st_t_open": "处理中", "st_t_answered": "已回复", "st_t_closed": "已关闭", "ticket_meta": "工单 {no} · 更新于 {time}", "who_me": "你", "who_staff": "MacYun 技术支持", "colon": "：", "view_thread": "查看对话", "hide_thread": "收起", "reply_label": "回复", "reply_hint": "补充情况，或回答技术支持的问题", "reply_send": "发送回复", "close_ticket": "关闭工单", "closed_note": "这个工单已关闭。如果问题又出现了，直接在下面回复，工单会重新打开。", "ticket_send": "提交工单", "ticket_sent": "工单已提交。我们处理后会发邮件通知你，你也可以随时回到这里查看。", "err_ticket_short": "请把问题描述得具体一些。", "err_ticket_cat": "请选择问题类型。", "err_too_many_tickets": "你还有很多未关闭的工单，请先关闭已经解决的。", "sample_q1": "从今天上午开始，SSH 连接很慢，下载速度只有平时的一半左右。", "sample_a1": "查到原因了：机房上游线路今天上午有一段拥堵，现在已经恢复。麻烦你再测一下，如果还是慢，直接回复这个工单。", "sample_q2": "ChatGPT Pro 登录时提示账户需要验证，能帮忙处理一下吗？", "sample_a2": "已经在你的机器上重新完成验证，现在可以正常使用了。这个工单我们先关闭，有问题随时回复。", "tab_balance": "余额", "tab_api": "API", "w_note_plain": "下单和续费时选「账户余额」，就从这里扣款。", "w_note_credit": "余额不够时，可以先用欠费额度开机。欠费需要在 {days} 天内充值补齐。", "w_debt": "当前欠费 {amount}，请在 {date} 前充值补齐。", "w_overdue": "欠费 {amount} 已超过补款期限（{date}）。补齐之前不能开通新机器或续费，正在使用的机器不受影响。", "w_topup": "去付款", "w_topup_go": "去付款 · {amount}", "w_note_alipay": "支付宝按 1 美元 = {rate} 元换算成人民币付款。", "w_note_usdt": "用 USDT 按美元金额等值付款，可以在收银台选择网络。", "w_custom": "其他金额", "w_paid": "充值已到账，余额已经更新。", "w_waiting": "正在确认付款。到账后余额会自动更新，你可以先离开这个页面。", "w_dev": "模拟付款（开发模式）", "k_topup": "充值", "k_charge": "扣款", "k_refund": "退款", "k_adjust": "调整", "t_order": "订单 {no}", "more": "显示更早的记录", "sample_adjust": "网络故障补偿", "sample_key": "CI 构建服务器", "api_apply": "提交申请", "api_rejected": "上次的申请没有通过，补充说明后可以重新提交。", "api_review_note": "审核说明：{note}", "vol_0": "1–5 台", "vol_1": "6–20 台", "vol_2": "21–100 台", "vol_3": "100 台以上", "scope_read": "只读", "scope_read_sub": "查询账户、配置、订单和设备，看不到机器密码", "scope_trade": "交易", "scope_trade_sub": "还能下单、续费，并读取连接信息", "key_meta": "创建于 {created} · {used}", "key_used": "最近使用 {time}，来自 {ip}", "key_unused": "还没有使用过", "key_ips": "IP 白名单：{ips}", "key_any_ip": "不限 IP", "key_create": "创建密钥", "key_revoke": "吊销", "key_revoke_confirm": "吊销后，使用这个密钥的程序会立即无法调用。确定吊销吗？", "key_done": "我已保存", "keys_left": "还可以创建 {n} 个", "err_bad_amount": "请输入 10 到 10,000 之间的整数金额（美元）。", "err_insufficient_funds": "余额和可用额度不够支付这笔订单，请先充值，或换一种付款方式。", "err_account_overdue": "账户欠费已逾期，充值补齐后才能开通新机器或续费。", "err_use_case_short": "请把用途写得具体一些，至少 20 个字。", "err_already_applied": "你已经提交过申请了，请等待审核结果。", "err_api_closed": "暂时不接受新的 API 申请。", "err_api_suspended": "你的 API 权限已停用，请联系客服。", "err_api_not_approved": "API 权限还没有开通。", "err_too_many_keys": "有效密钥已经到上限，请先吊销不用的密钥。", "err_key_name": "请给密钥起个名字。", "err_bad_ip": "IP 白名单里有无法识别的地址，请检查格式。", "autorenew_on": "开启自动续费", "autorenew_off": "关闭自动续费", "autorenew_note": "自动续费已开启：到期前 2 天从账户余额续费 1 个月。余额不够时我们会发邮件提醒。", "self_title": "维护", "self_reboot": "重启", "self_reset": "重置系统", "self_reset_close": "取消重置", "self_idle": "卡住或连不上时，可以在这里自己重启这台 Mac。", "self_reboot_running": "正在重启，大约 2 分钟后就能重新连接。", "self_reset_running": "正在重置，大约需要 10 分钟。完成后连接密码会更新，我们也会发邮件通知你。", "self_done_reboot": "{time} 已重启。", "self_done_reset": "{time} 已重置，连接密码已更新。", "self_failed": "{time} 的操作没有完成。我们已经收到通知，会尽快处理。", "self_offline": "这台 Mac 现在联系不上，我们已经收到通知。恢复后，离线的时间会自动补到你的租期里。", "self_unavailable": "这台 Mac 暂时不支持自助重启和重置，需要时请提交工单。", "self_old": "管理程序正在更新，请几分钟后再试。", "reset_warn": "重置会删除这台 Mac 上你的用户账户，以及里面的全部文件和应用设置，换成一个全新的账户；登录密码和远程连接密码都会更换。删除后无法恢复，请先备份需要的文件。macOS 和预装的软件会保留。", "reset_erase": "确认重置并删除全部数据", "reboot_confirm": "现在重启这台 Mac？正在运行的程序会被关闭。", "comp_line": "{time}：离线约 {minutes} 分钟，已补偿 {hours} 小时租期。", "comp_manual": "{time}：已为你延长 {hours} 小时租期。", "receipt": "收据", "bill_saved": "开票信息已保存，之后开出的收据会使用新的信息。", "err_captcha_failed": "人机验证没有通过，请重试。", "err_machine_offline": "这台 Mac 现在联系不上，暂时不能操作。我们已经收到通知。", "err_job_running": "上一次重启或重置还没完成，请稍等。", "err_locked": "租期已结束，续费后才能操作。", "err_inactive": "这台设备没有在使用中。", "err_no_agent": "这台 Mac 不支持自助操作，请提交工单。", "err_agent_old": "管理程序正在更新，请几分钟后再试。", "err_webhook_https_only": "Webhook 地址需要以 https:// 开头。", "err_webhook_bad_url": "这个地址不能用作 Webhook。", "err_webhook_private_address": "Webhook 地址必须是公网地址，不能是内网或本机地址。", "err_webhook_unresolvable": "这个域名解析不到，请检查地址。", "err_webhook_limit": "最多只能添加 5 个地址，请先删除一个。", "wh_all": "全部事件", "wh_all_sub": "以后新增的事件也会推送", "wh_add": "添加地址", "wh_test": "发送测试", "wh_delete": "删除", "wh_enable": "重新启用", "wh_last_ok": "最近一次成功送达：{time}", "wh_never": "还没有成功送达过", "wh_fail": "最近的错误：{error}", "wh_off": "已停用：{why}", "wh_left": "还可以添加 {n} 个地址", "wh_test_sent": "已发送测试事件，几秒内到达。", "wh_delete_confirm": "删除这个地址？之后的事件不会再推送给它。", "wh_secret_title": "签名密钥", "wh_secret_note": "这是唯一一次显示完整密钥，请现在复制保存。用它校验每个请求头里的 Macyun-Signature。", "ev_order_paid": "订单付款成功", "ev_device_ready": "机器已开通", "ev_device_renewed": "续费到账", "ev_device_expiring": "即将到期（7、3、1 天前）", "ev_device_expired": "已到期", "ev_device_released": "机器已收回", "ev_device_compensated": "故障补偿", "ev_device_reset": "重置完成", "ev_order_refunded": "订单退款", "otp_note": "这个账户开启了两步验证。输入验证器 App 里的 6 位数字；手机不在身边时，可以用一个恢复码。", "err_otp_required": "请输入两步验证码。", "err_bad_otp": "验证码不对或已经用过。请输入验证器 App 里新出现的 6 位数字，或一个没用过的恢复码。", "skip_content": "跳转到主要内容", "code_example": "代码示例", "script_unavailable": "此功能需要加载脚本。请刷新页面，或联系支持。", "retry": "重试", "status_unavailable": "暂时无法获取最新状态。", "checking_payment": "正在确认付款。若已付款，请稍后重试查询。", "confirm_payment": "确认本次应付金额：{amount}。", "price_changed": "当前报价已变更。请再次提交以查看并确认最新金额。", "billing_duplicate_unknown": "暂时无法确认操作结果。请重试当前操作，或先查看你的订单和余额。"};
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
      location.href = '/zh-cn/login/?next=' + encodeURIComponent(location.pathname);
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
        location.href = r.data.pay_url || ('/zh-cn/order-status/?no=' + encodeURIComponent(r.data.no));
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
        location.href = r.data.pay_url || ('/zh-cn/orders/?no=' + encodeURIComponent(r.data.no));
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

MacyunRT.mount(Component, {"start": "Mac Studio", "stock": "in", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"主导航\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/zh-cn/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"菜单\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/zh-cn/mac-mini/\">Mac mini</a>\n<a href=\"/zh-cn/mac-studio/\">Mac Studio</a>\n<a href=\"/zh-cn/hosting/\">设备托管</a>\n<a href=\"/zh-cn/cards/\">会员与点卡<span class=\"gn-new\">新</span></a>\n<a href=\"/zh-cn/support/\">技术支持</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/zh-cn/account/\">我的设备</a>\n<a class=\"gn-login\" href=\"/zh-cn/login/\">登录</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"账户菜单\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/zh-cn/account/?tab=overview\">账户概览</a>\n<a href=\"/zh-cn/account/?tab=devices\">我的设备</a>\n<a href=\"/zh-cn/account/?tab=orders\">订单记录</a>\n<a href=\"/zh-cn/account/?tab=orders#cards\">会员与点卡订单</a>\n<a href=\"/zh-cn/account/?tab=balance\">余额</a>\n<a href=\"/zh-cn/account/?tab=tickets\">工单</a>\n<a href=\"/zh-cn/account/?tab=settings\">账户设置</a>\n<button type=\"button\" class=\"gn-out\">退出登录</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#configure/mac-studio/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header class=\"cfg-config-header cfg-shell cfg-price\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">自选配置</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 56px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">租用 {{sum.product}}</h1>\n</header>\n\n<div class=\"cfg-topbar\">\n<div class=\"cfg-topbar-inner cfg-shell\">\n<p class=\"cfg-topbar-model\">{{sum.product}}</p>\n<div class=\"cfg-topbar-price\">\n<p>{{sum.monthly}}<span> /月</span></p>\n<p class=\"cfg-topbar-note\">当前配置的月费，含电费与网络</p>\n</div>\n</div>\n</div>\n\n<section class=\"cfg-layout cfg-shell\">\n<section class=\"cfg-gallery\" data-configurator-gallery data-gallery-model=\"{{sum.product}}\" aria-label=\"产品图片\">\n<div class=\"cfg-gallery-media\"><div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"front\"><img src=\"/assets/gallery/mini-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/mini-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/mini-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 顶部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"setup\" hidden><img src=\"/assets/gallery/mini-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 搭配显示器\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"front\"><img src=\"/assets/gallery/studio-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/studio-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/studio-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 顶部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"bottom\" hidden><img src=\"/assets/gallery/studio-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 底部\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"chatgpt\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">ChatGPT</p><img src=\"/assets/gallery/ai-chatgpt.jpg\" width=\"1600\" height=\"1025\" alt=\"ChatGPT\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"claude\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Claude</p><img src=\"/assets/gallery/ai-claude.jpg\" width=\"1600\" height=\"1025\" alt=\"Claude\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"gemini\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Gemini</p><img src=\"/assets/gallery/ai-gemini.jpg\" width=\"1600\" height=\"1025\" alt=\"Gemini\" loading=\"lazy\" decoding=\"async\"></div></div>\n<div class=\"cfg-gallery-controls\">\n<button type=\"button\" data-gallery-toggle data-gallery-play=\"播放图片\" data-gallery-pause=\"暂停轮播\" aria-label=\"暂停轮播\"></button>\n<button type=\"button\" data-gallery-step=\"-1\" aria-label=\"上一张图片\" disabled><span aria-hidden=\"true\">‹</span></button>\n<div class=\"cfg-gallery-dots\" data-gallery-dots></div>\n<button type=\"button\" data-gallery-step=\"1\" aria-label=\"下一张图片\"><span aria-hidden=\"true\">›</span></button>\n</div>\n<p class=\"cfg-gallery-status\" data-gallery-status aria-live=\"polite\"></p>\n</section>\n<div class=\"cfg-options\">\n<section aria-labelledby=\"g-prod\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-prod\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>机型</span> <span style=\"color: #86868b\">想租哪一款？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{products}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-chip\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-chip\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>芯片</span> <span style=\"color: #86868b\">选一款性能合适的</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{chips}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<sc-if value=\"{{hasVariants}}\" hint-placeholder-val=\"{{ false }}\">\n<section aria-labelledby=\"g-core\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-core\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>处理器</span> <span style=\"color: #86868b\">需要多少核心？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{variants}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</sc-if>\n\n<section aria-labelledby=\"g-mem\" data-gallery-section=\"hardware\" data-gallery-view=\"top\">\n<h2 id=\"g-mem\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>内存</span> <span style=\"color: #86868b\">需要多大的统一内存？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{mems}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" disabled=\"{{o.off}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ssd\" data-gallery-section=\"hardware\" data-gallery-view=\"rear\">\n<h2 id=\"g-ssd\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>存储</span> <span style=\"color: #86868b\">需要多大的固态硬盘？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{ssds}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ai\" data-gallery-section=\"ai\" data-gallery-view=\"chatgpt\">\n<h2 id=\"g-ai\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>AI 订阅</span> <span style=\"color: #86868b\">要不要一起开通？</span></h2>\n<p style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73\">可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购封号包赔。</p>\n<section aria-labelledby=\"g-ai-chatgpt\" data-gallery-section=\"ai\" data-gallery-view=\"chatgpt\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-chatgpt\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">ChatGPT <span style=\"font-weight: 400; color: #6e6e73\">OpenAI</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiGpt}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gGpt.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gGpt.on}}\" onClick=\"{{gGpt.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gGpt.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gGpt.box}}; background: {{gGpt.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gGpt.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gGpt.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gGpt.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gGpt.price}}</span>\n</button>\n</sc-if>\n</section>\n<section aria-labelledby=\"g-ai-claude\" data-gallery-section=\"ai\" data-gallery-view=\"claude\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-claude\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Claude <span style=\"font-weight: 400; color: #6e6e73\">Anthropic</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiClaude}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gClaude.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gClaude.on}}\" onClick=\"{{gClaude.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gClaude.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gClaude.box}}; background: {{gClaude.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gClaude.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gClaude.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gClaude.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gClaude.price}}</span>\n</button>\n</sc-if>\n</section>\n<section aria-labelledby=\"g-ai-gemini\" data-gallery-section=\"ai\" data-gallery-view=\"gemini\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-gemini\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Gemini <span style=\"font-weight: 400; color: #6e6e73\">Google</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiGemini}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gGemini.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gGemini.on}}\" onClick=\"{{gGemini.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gGemini.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gGemini.box}}; background: {{gGemini.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gGemini.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gGemini.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gGemini.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gGemini.price}}</span>\n</button>\n</sc-if>\n</section>\n<p style=\"margin-top: 16px; font-size: 14px; line-height: 1.43; color: #6e6e73\">只想买会员，不租 Mac？<a href=\"/zh-cn/cards/\">单独购买 ›</a></p>\n</section>\n\n<section aria-labelledby=\"g-term\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-term\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>租期</span> <span style=\"color: #86868b\">租得越久，月价越低</span></h2>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{terms}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 96px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n</section>\n\n<div class=\"cfg-shell cfg-benefits-wrap\"><ul class=\"cfg-benefits\" style=\"padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; font-size: 12px; line-height: 1.33; line-height: 1.4; color: #6e6e73\">\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">独享实体机</span>金边机房托管</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M3 11.5 12 4l9 7.5\"/><path d=\"M5.5 10v9.5h13V10\"/><path d=\"M9 15.2a4.3 4.3 0 0 1 6 0M10.6 17.2a2 2 0 0 1 2.8 0\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">独享宽带，独立 IP</span>电费与网络全含</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">自动开通</span><span style=\"color: {{stockInk}}\">{{stockText}}</span></span></li>\n</ul></div>\n\n<section id=\"summary\" aria-labelledby=\"sum-h\" style=\"background: #f5f5f7; padding: 88px 0 104px\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<h2 id=\"sum-h\" style=\"font-size: clamp(32px, 4.2vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">你的 {{sum.product}}，配好了</h2>\n<p style=\"margin-top: 14px; max-width: 760px; font-size: 21px; line-height: 1.38; color: #6e6e73; text-wrap: pretty\">{{sum.line}}</p>\n<div style=\"margin-top: 52px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px\">\n<section aria-labelledby=\"g-contact\">\n<h3 id=\"g-contact\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>联系方式</span> <span style=\"color: #6e6e73\">有事怎么找到你？</span></h3>\n<div style=\"margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px\">\n<sc-if value=\"{{memberMode}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245\">{{notify}}</p></sc-if>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"gmail\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"gmail\">邮箱</label>\n</div></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"im\" type=\"text\" placeholder=\"方便我们及时联系你\">\n<label for=\"im\">微信号或 Telegram</label>\n</div>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"flex: 1 1 100%; margin-top: -4px; font-size: 14px; line-height: 1.43; color: #424245\">不用注册也能买。付款后我们会发邮件到这个邮箱，用它注册（已有账户直接登录）就能在「我的设备」里查看连接信息。</p></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 100%\">\n<textarea id=\"memo\" rows=\"3\" placeholder=\"例如：希望预装的软件，或对系统版本的要求\"></textarea>\n<label for=\"memo\">备注 <span>（选填）</span></label>\n</div>\n</div>\n</section>\n<section aria-labelledby=\"g-pay\">\n<h3 id=\"g-pay\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>支付方式</span> <span style=\"color: #6e6e73\">选一种你常用的</span></h3>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{pays}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n<aside class=\"config-summary\" aria-labelledby=\"sum-card\" style=\"flex: 1 1 400px; min-width: 0; background: #fff; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h3 id=\"sum-card\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">订单摘要</h3>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">机型</dt><dd style=\"text-align: right\">{{sum.product}} · {{sum.chip}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">处理器</dt><dd style=\"text-align: right\">{{sum.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">内存</dt><dd style=\"text-align: right\">{{sum.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">存储</dt><dd style=\"text-align: right\">{{sum.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">机房与网络</dt><dd style=\"text-align: right\">柬埔寨金边 · 独享千兆宽带 · 独立 IP</dd></div>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 订阅</dt><dd style=\"text-align: right\">{{sum.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">租期</dt><dd style=\"text-align: right\">{{sum.term}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">开通</dt><dd style=\"text-align: right; color: {{stockInk}}\">{{sum.delivery}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed; border-top-color: #d2d2d7; margin-top: 8px\"><dt style=\"flex: none; color: #6e6e73\">机器月租 × 月数</dt><dd style=\"text-align: right\">{{sum.machine}} × {{sum.months}}</dd></div>\n<sc-if value=\"{{sum.hasSave}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">租期优惠</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.save}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 订阅 × 月数</dt><dd style=\"text-align: right\">{{sum.aiMonthly}} × {{sum.months}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">应付合计</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{sum.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{sum.payLine}}</p>\n<div style=\"margin-top: 24px; padding-top: 20px; border-top: 1px solid #e8e8ed\">\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"promo\" type=\"text\" autocomplete=\"off\" autocapitalize=\"characters\" spellcheck=\"false\" style=\"text-transform: uppercase; letter-spacing: 0.02em\" placeholder=\" \">\n<label for=\"promo\">折扣码 <span>（选填）</span></label>\n<span class=\"ff-size\" aria-hidden=\"true\">折扣码 <span>（选填）</span></span>\n</div>\n<button type=\"button\" onClick=\"{{applyPromo}}\">{{promoBtn}}</button>\n</div>\n<sc-if value=\"{{promoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #1d7a36\">{{promoApplied}} <button type=\"button\" onClick=\"{{removePromo}}\" style=\"min-height: 32px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 12px\">{{promoRemove}}</button></p>\n</sc-if>\n<sc-if value=\"{{hasPromoNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #b3261e\">{{promoNote}}</p>\n</sc-if>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #6e6e73\">折扣码只抵扣机器租金，不抵扣 AI 订阅和封号包赔。</p>\n</div>\n<div style=\"margin-top: 24px; display: flex; align-items: flex-start; gap: 10px\">\n<input id=\"agree\" type=\"checkbox\" onClick=\"{{agreed}}\" style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"agree\" style=\"font-size: 12px; line-height: 1.67; color: #424245\">我已阅读并同意<a href=\"/zh-cn/legal/terms/\">服务条款</a>、<a href=\"/zh-cn/legal/refund/\">退款规则</a>和<a href=\"/zh-cn/legal/privacy/\">隐私政策</a>。</label>\n</div>\n<sc-if value=\"{{sample}}\" hint-placeholder-val=\"{{ true }}\">\n<a class=\"btn lg\" href=\"/zh-cn/orders/\" style=\"margin-top: 20px\">提交订单并付款</a>\n</sc-if>\n<sc-if value=\"{{live}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" class=\"btn lg\" onClick=\"{{submit}}\" disabled=\"{{submitDisabled}}\" style=\"margin-top: 20px\">{{submitText}}</button>\n<sc-if value=\"{{paymentNotice}}\"><p role=\"status\" style=\"margin-top: 12px\">{{paymentNotice}}</p></sc-if>\n<sc-if value=\"{{retryOptions}}\"><button type=\"button\" class=\"btn2\" style=\"margin-top: 12px\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p>\n</sc-if>\n<p style=\"margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73\">有现货的配置付款后自动开通，连接信息立即显示在「我的设备」中；暂时没有现货的为预定，72 小时内开通，开通后会发邮件通知你。</p>\n<p style=\"margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; font-size: 12px; line-height: 1.5; color: #6e6e73\">已有账户？<a href=\"/zh-cn/login/\">登录</a>后下单，还能用账户余额付款。没有账户也能直接购买，或者先<a href=\"/zh-cn/register/\">注册</a>。</p>\n</aside>\n</div>\n</div>\n</section>\n\n<div class=\"bb\" role=\"region\" aria-label=\"订单摘要\">\n<div class=\"bb-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<p class=\"bb-cfg\">{{sum.short}}</p>\n<div class=\"bb-buy\">\n<p class=\"bb-price\">{{sum.monthly}}<span> /月</span></p>\n<a class=\"btn\" href=\"#summary\">继续</a>\n</div>\n</div>\n</div>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<p style=\"padding-bottom: 16px\">可选配置与月租以本页显示为准。AI 订阅由对应的官方服务提供，使用时需遵守其用户条款。</p>\n<ol aria-label=\"面包屑导航\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/zh-cn/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/zh-cn/mac-studio/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">Mac Studio</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">自选配置</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">租用</p><a href=\"/zh-cn/mac-mini/\">Mac mini</a><a href=\"/zh-cn/mac-studio/\">Mac Studio</a><a href=\"/zh-cn/configure/mac-mini/\">自选配置</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">托管</p><a href=\"/zh-cn/hosting/\">设备托管</a><a href=\"/zh-cn/hosting/apply/\">申请托管</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">会员与点卡</p><a href=\"/zh-cn/cards/\">全部商品</a><a href=\"/zh-cn/account/?tab=orders#cards\">我的订单</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">账户</p><a href=\"/zh-cn/account/\">我的设备</a><a href=\"/zh-cn/login/\">登录</a><a href=\"/zh-cn/register/\">注册</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">支持</p><a href=\"/zh-cn/support/\">技术支持</a><a href=\"/zh-cn/support/\">连接指南</a><a href=\"/zh-cn/support/\">联系客服</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/zh-cn/developers/\">API 文档</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">条款</p><a href=\"/zh-cn/legal/terms/\">服务条款</a><a href=\"/zh-cn/legal/privacy/\">隐私政策</a><a href=\"/zh-cn/legal/refund/\">退款规则</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun 是独立运营的设备租用与托管服务，与 Apple、OpenAI、Anthropic、Google 均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#configure/mac-studio/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>简体中文 <span class=\"vh\">选择语言</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();