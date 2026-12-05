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
    location.href = '/ja/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
    const L = {"lang": "ja", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "マイデバイス", "tab2": "ご注文履歴", "tab3": "アカウント設定", "st_delivered": "納品済み", "st_unpaid": "お支払い待ち", "st_cancelled": "キャンセル済み", "pay_none": "未払い", "act_pay": "支払う", "act_progress": "進行状況を見る", "act_reorder": "もう一度注文", "show": "表示", "hide": "隠す", "copy": "コピー", "copied": "コピーしました", "code_get": "コードを送信", "err_generic": "問題が発生しました。しばらくしてからもう一度お試しください。", "err_network": "接続できませんでした。ネットワークをご確認のうえ、もう一度お試しください。", "err_bad_request": "入力内容に誤りがあります。ご確認のうえ、もう一度お試しください。", "err_bad_email": "有効なメールアドレスを入力してください。", "err_bad_login": "メールアドレスまたはパスワードが正しくありません。", "err_disabled": "このアカウントは停止されています。サポートまでお問い合わせください。", "err_too_many": "操作の回数が多すぎます。数分おいてからもう一度お試しください。", "err_code_wrong": "確認コードが正しくありません。", "err_code_expired": "確認コードの有効期限が切れています。もう一度取得してください。", "err_code_format": "メールに記載された6桁の確認コードを入力してください。", "err_email_taken": "このメールアドレスはすでに登録されています。ログインしてください。", "err_weak_password": "パスワードは8文字以上で、英字と数字の両方を含めてください。", "err_pw_mismatch": "2つのパスワードが一致しません。", "err_bad_password": "現在のパスワードが正しくありません。", "err_agree": "利用規約、返金ポリシー、プライバシーポリシーへの同意にチェックを入れてください。", "err_agree_terms": "利用規約とプライバシーポリシーへの同意にチェックを入れてください。", "err_fill": "すべての項目を入力してください。", "err_login_required": "ログインしてください。", "err_pay_unavailable": "現在お支払いをご利用いただけません。しばらくしてからお試しいただくか、サポートまでお問い合わせください。", "err_too_many_unpaid": "未払いのご注文が多すぎます。お支払いいただくか、一部のご注文をキャンセルしてください。", "err_bad_pay_method": "このお支払い方法は現在ご利用いただけません。別の方法をお選びください。", "err_not_unpaid": "このご注文はすでにお支払い待ちではありません。ページを再読み込みしてください。", "err_cannot_renew": "このマシンは現在更新できません。サポートまでお問い合わせください。", "err_not_found": "該当する情報が見つかりません。ページを再読み込みしてください。", "submitting": "送信中…", "loading": "読み込み中…", "login_title": "ログイン", "login_sub": "デバイスとご注文を管理できます。", "sign_in": "ログイン", "register": "新規登録", "renew": "更新する", "reset_title": "パスワードの再設定", "reset_sub": "メールに届く確認コードで、新しいパスワードを設定します。", "signing_in": "ログイン中…", "reset_go": "パスワードを再設定してログイン", "code_again": "再送信（{n}秒）", "code_sent_to": "{email} に確認コードを送信しました。有効期限は10分です。", "st_running": "稼働中", "st_preorder": "ご予約中", "st_expired": "期間満了", "st_refunded": "返金済み", "act_view": "詳細", "row_ip": "専用IPアドレス", "row_ssh_user": "SSHユーザ名", "row_ssh_password": "SSHパスワード", "row_ssh": "SSHコマンド", "row_uu_code": "UU Remote デバイスコード", "row_uu_password": "UU Remote 接続パスワード", "row_sun_id": "Sunlogin 識別コード", "row_sun_code": "Sunlogin 認証コード", "ai_active": "開通済み", "ai_pending": "開通手続き中", "pending_note": "お支払いを確認しました。この構成は現在在庫がないため、{time}までに開通します。開通後はここに接続情報が表示され、メールでもお知らせします。", "expired_note": "ご利用期間は{date}に満了しました。データ保管期間内に更新いただくと、そのまま再開できます。", "order_line": "注文番号 {no}", "dates": "{start}納品 · {end}満了", "dc_tw": "プノンペンのデータセンター", "renew_close": "閉じる", "renew_go": "{total}を支払う", "renew_note": "現在の満了日から{months}延長します。マシンもデータもそのままです。", "renew_tag": "更新", "pw_saved": "パスワードを変更しました。ほかの端末ではログアウトしました。", "tab_tickets": "チケット", "new_ticket": "新しいチケット", "cancel": "キャンセル", "no_device": "特定の機器ではない", "no_device_sub": "アカウント、お支払い、その他", "cat_connect": "接続できない", "cat_network": "ネットワーク・速度", "cat_hardware": "ハードウェア・システムの不具合", "cat_ai": "AIサブスクリプション", "cat_billing": "請求・更新", "cat_other": "その他", "st_t_open": "対応中", "st_t_answered": "回答済み", "st_t_closed": "クローズ", "ticket_meta": "チケット {no} · {time} 更新", "who_me": "あなた", "who_staff": "MacYun サポート", "colon": "：", "view_thread": "やり取りを見る", "hide_thread": "閉じる", "reply_label": "返信", "reply_hint": "状況の補足や、サポートからの質問への回答", "reply_send": "返信する", "close_ticket": "チケットをクローズ", "closed_note": "このチケットはクローズしました。問題が再発した場合は、下から返信するとチケットが再開されます。", "ticket_send": "チケットを送信", "ticket_sent": "チケットを送信しました。回答したらメールでお知らせします。ここからいつでも確認できます。", "err_ticket_short": "問題をもう少し具体的にご記入ください。", "err_ticket_cat": "問題の種類を選んでください。", "err_too_many_tickets": "クローズしていないチケットが多すぎます。解決済みのものを先にクローズしてください。", "sample_q1": "今朝からSSHの接続が遅く、ダウンロード速度がいつもの半分ほどしか出ません。", "sample_a1": "原因がわかりました。今朝、データセンターの上流回線で一時的な混雑があり、現在は復旧しています。お手数ですが、もう一度速度をお試しください。まだ遅い場合は、このチケットにそのままご返信ください。", "sample_q2": "ChatGPT Proにログインすると、アカウントの確認が必要と表示されます。対応をお願いできますか？", "sample_a2": "お使いのマシン上で確認をやり直し、問題なく使えるようになりました。このチケットはいったんクローズします。何かあればいつでもご返信ください。", "tab_balance": "残高", "tab_api": "API", "w_note_plain": "注文や更新のときに「アカウント残高」を選ぶと、ここから引き落とされます。", "w_note_credit": "残高が足りないときは、後払い枠を使って先に開通できます。マイナス分は{days}日以内にチャージして精算してください。", "w_debt": "現在{amount}の未払いがあります。{date}までにチャージしてください。", "w_overdue": "未払いの{amount}は精算期限（{date}）を過ぎています。精算するまで新しいマシンの開通と更新はできません。ご利用中のマシンはそのままお使いいただけます。", "w_topup": "お支払いへ進む", "w_topup_go": "{amount}を支払う", "w_note_alipay": "Alipayでは1米ドル＝{rate}人民元で換算してお支払いいただきます。", "w_note_usdt": "米ドル金額相当をUSDTでお支払いいただきます。ネットワークは決済ページで選べます。", "w_custom": "その他の金額", "w_paid": "チャージが完了し、残高を更新しました。", "w_waiting": "お支払いを確認しています。着金すると残高は自動で更新されるので、このページを閉じてもかまいません。", "w_dev": "支払いをシミュレート（開発モード）", "k_topup": "チャージ", "k_charge": "引き落とし", "k_refund": "返金", "k_adjust": "調整", "t_order": "注文 {no}", "more": "さらに前の明細を表示", "sample_adjust": "回線障害のお詫び", "sample_key": "CIビルドサーバー", "api_apply": "申請する", "api_rejected": "前回の申請は承認されませんでした。内容を補足して、もう一度お申し込みいただけます。", "api_review_note": "審査担当より：{note}", "vol_0": "1〜5台", "vol_1": "6〜20台", "vol_2": "21〜100台", "vol_3": "100台以上", "scope_read": "参照用", "scope_read_sub": "アカウント、構成、注文、デバイスを照会（マシンのパスワードは見られません）", "scope_trade": "取引用", "scope_trade_sub": "注文と更新、接続情報の取得もできます", "key_meta": "{created}に発行 · {used}", "key_used": "最終利用 {time}（{ip}）", "key_unused": "未使用", "key_ips": "IP許可リスト：{ips}", "key_any_ip": "IP制限なし", "key_create": "APIキーを発行", "key_revoke": "無効化", "key_revoke_confirm": "無効化すると、このキーを使っているプログラムはすぐに呼び出せなくなります。無効化しますか？", "key_done": "保存しました", "keys_left": "あと{n}個発行できます", "err_bad_amount": "10〜10,000の整数で金額（米ドル）を入力してください。", "err_insufficient_funds": "残高と利用可能額では、このご注文のお支払いに足りません。チャージするか、別のお支払い方法をお選びください。", "err_account_overdue": "未払いの期限を過ぎています。チャージして精算すると、開通と更新ができるようになります。", "err_use_case_short": "ご利用目的をもう少し詳しくご記入ください（20文字以上）。", "err_already_applied": "すでにお申し込みいただいています。審査結果をお待ちください。", "err_api_closed": "現在、新しいAPI利用の申請は受け付けていません。", "err_api_suspended": "お客様のAPI利用は停止されています。サポートまでお問い合わせください。", "err_api_not_approved": "API利用はまだ承認されていません。", "err_too_many_keys": "有効なAPIキーが上限に達しています。使っていないキーを無効化してください。", "err_key_name": "APIキーに名前を付けてください。", "err_bad_ip": "IP許可リストに読み取れないアドレスがあります。形式をご確認ください。", "autorenew_on": "自動更新をオンにする", "autorenew_off": "自動更新をオフにする", "autorenew_note": "自動更新がオンです：終了日の 2 日前に、残高から 1 か月分を更新します。残高が足りない場合はメールでお知らせします。", "self_title": "メンテナンス", "self_reboot": "再起動", "self_reset": "リセット", "self_reset_close": "リセットをやめる", "self_idle": "動作が止まったり接続できなくなったりしたときは、ここから Mac を再起動できます。", "self_reboot_running": "再起動しています。約 2 分後に再接続できます。", "self_reset_running": "リセットしています。約 10 分かかります。完了すると接続パスワードが新しくなり、メールでお知らせします。", "self_done_reboot": "{time} に再起動しました。", "self_done_reset": "{time} にリセットしました。接続パスワードは新しくなっています。", "self_failed": "{time} の操作は完了しませんでした。担当者に通知が届いており、対応いたします。", "self_offline": "この Mac には現在接続できません。担当者に通知が届いています。復旧後、停止していた時間はご利用期間に自動で加算されます。", "self_unavailable": "この Mac ではまだご自身での再起動・リセットができません。必要なときはサポートチケットでご連絡ください。", "self_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "reset_warn": "リセットすると、この Mac 上のユーザーアカウントを、中のすべてのファイルやアプリの設定とともに削除し、新しいアカウントに置き換えます。ログインパスワードとリモート接続のパスワードも変わります。元に戻せないため、必要なファイルは先にバックアップしてください。macOS とプリインストールのアプリはそのまま残ります。", "reset_erase": "すべて削除してリセット", "reboot_confirm": "この Mac を今すぐ再起動しますか？実行中のアプリは終了します。", "comp_line": "{time}：約 {minutes} 分間接続できなかったため、ご利用期間を {hours} 時間延長しました。", "comp_manual": "{time}：ご利用期間を {hours} 時間延長しました。", "receipt": "領収書", "bill_saved": "保存しました。今後発行する領収書に反映されます。", "err_captcha_failed": "セキュリティチェックを通過できませんでした。もう一度お試しください。", "err_machine_offline": "この Mac には現在接続できないため、操作できません。担当者に通知が届いています。", "err_job_running": "前回の再起動またはリセットがまだ終わっていません。少しお待ちください。", "err_locked": "ご利用期間が終了しています。更新してから操作してください。", "err_inactive": "このデバイスは現在ご利用中ではありません。", "err_no_agent": "この Mac はセルフサービスに対応していません。サポートチケットでご連絡ください。", "err_agent_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "err_webhook_https_only": "Webhook の URL は https:// で始まる必要があります。", "err_webhook_bad_url": "この URL は Webhook に使えません。", "err_webhook_private_address": "Webhook の URL は公開アドレスである必要があります。プライベートやローカルのアドレスは使えません。", "err_webhook_unresolvable": "このホスト名は名前解決できません。URL をご確認ください。", "err_webhook_limit": "エンドポイントは 5 つまでです。先に 1 つ削除してください。", "wh_all": "すべてのイベント", "wh_all_sub": "今後追加されるイベントも含みます", "wh_add": "追加", "wh_test": "テスト送信", "wh_delete": "削除", "wh_enable": "再び有効にする", "wh_last_ok": "最終配信：{time}", "wh_never": "まだ配信されていません", "wh_fail": "直近のエラー：{error}", "wh_off": "停止中：{why}", "wh_left": "あと {n} 件追加できます", "wh_test_sent": "テストイベントを送信しました。数秒で届きます。", "wh_delete_confirm": "このエンドポイントを削除しますか？今後イベントは送信されません。", "wh_secret_title": "署名シークレット", "wh_secret_note": "全体が表示されるのは今回だけです。今すぐコピーして保存してください。各リクエストの Macyun-Signature ヘッダーの検証に使います。", "ev_order_paid": "注文の支払い完了", "ev_device_ready": "マシンの準備完了", "ev_device_renewed": "期間の更新完了", "ev_device_expiring": "終了間近（7・3・1 日前）", "ev_device_expired": "期間終了", "ev_device_released": "マシンの返却完了", "ev_device_compensated": "障害の補償", "ev_device_reset": "リセット完了", "ev_order_refunded": "注文の返金", "otp_note": "このアカウントでは2段階認証が有効です。認証アプリに表示される6桁のコードを入力してください。スマートフォンが手元にない場合は、回復用コードを使えます。", "err_otp_required": "2段階認証コードを入力してください。", "err_bad_otp": "コードが正しくないか、すでに使用されています。認証アプリに新しく表示された6桁のコード、またはまだ使っていない回復用コードを入力してください。", "blurb_mini": "M4、M6、M5 Proチップから選択", "blurb_studio": "M5 Max、M5 Ultraチップから選択", "chip": "{c}チップ", "tier": "{name} · ${usd}プラン", "tier_full": "{name} · ${usd}プラン", "term1": "月払い", "term3": "3か月払い", "term6": "6か月払い", "term12": "年払い", "off": "{p}%オフ", "pay_alipay": "Alipay", "pay_alipay_sub": "QRコードを読み取るか、アプリでお支払い", "pay_wechat": "WeChat Pay", "pay_wechat_sub": "WeChatでQRコードを読み取ってお支払い", "cpu": "{n}コアCPU", "gpu": "{n}コアGPU", "mem": "{n}GBユニファイドメモリ", "ssd": "{s} SSDストレージ", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n}か月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "月額{p}〜", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu}〜", "variant": "{cpu}、{gpu}", "needs": "{gpu}との組み合わせが必要です", "none": "追加しない", "none_sub": "オプションなし", "official": "公式価格 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "月あたり{p}", "short": "{chip} · {mem} · {ssd}", "line": "{chip}、{cpu}、{gpu}、{mem}、{ssd}。プノンペンのデータセンターに設置し、専用の住宅用ブロードバンド回線と固定IPがつきます。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "アカウント停止補償", "guard_sub": "本マシンでのコーディング専用。契約期間中に停止された場合は、48時間以内に同じプランの新しいアカウントを無料でご用意します。", "guard_name": "{name}（アカウント停止補償つき）", "stock_in": "在庫あり · お支払い後に自動開通", "stock_pre": "ご予約 · 72時間以内に開通", "stock_unknown": "在庫ありは即時開通 · ご予約は72時間以内", "cny": "{n}人民元", "pay_cny": "{method}で{cny}をお支払い · 1米ドル＝{rate}人民元", "pay_via": "{method}でお支払い", "notify_to": "開通のお知らせと請求書は、アカウントのメールアドレス（{email}）にお送りします。", "notify_account": "開通のお知らせと請求書は、アカウントのメールアドレスにお送りします。", "promo_apply": "適用", "promo_checking": "確認中…", "promo_applied": "割引コード {code} を適用しました", "promo_remove": "取り消す", "promo_row": "割引コード {code}", "promo_invalid": "この割引コードは無効です。内容をご確認のうえ、もう一度入力してください。", "promo_expired": "この割引コードは有効期限が切れています。", "promo_not_started": "この割引コードはまだご利用いただけません。", "promo_used_up": "この割引コードは利用上限に達しました。", "promo_wrong_model": "この割引コードは、選択中の機種には使えません。", "promo_min_months": "この割引コードを使うには、より長い契約期間を選んでください。", "promo_new_only": "この割引コードは新規のご注文専用で、更新には使えません。", "promo_already_used": "この割引コードはすでにご利用済みです。", "submit": "注文を確定して支払う", "pay_usdt": "暗号資産", "pay_usdt_sub": "USDTで支払い（ネットワークを選択可）", "pay_balance": "アカウント残高", "pay_balance_sub": "利用可能額 {n}", "pay_usdt_line": "{usd}相当をUSDTで支払う", "pay_balance_line": "アカウント残高から{usd}を引き落とし", "member_row": "お客様専用の割引", "member_ai_row": "AIサブスクリプションの専用割引", "err_email_unavailable": "このメールアドレスはアカウントなしのご購入にはご利用いただけません。別のメールアドレスをお使いいただくか、ログインしてからご注文ください。", "err_guest_unpaid": "このメールアドレスには未払いのご注文が多すぎます。先にお支払いいただくか、自動でキャンセルされるまでお待ちください。", "err_signed_in": "すでにログインしています。ページを再読み込みしてから、もう一度ご注文ください。", "load_failed": "商品を読み込めませんでした。ページを再読み込みしてください。", "empty": "現在販売中の商品はありません", "st_in": "在庫あり", "st_pre": "ご予約", "st_out": "売り切れ", "cta_buy": "購入する ›", "cta_view": "見る ›", "sample_steam": "Steam Wallet Card (US)", "sample_steam_eu": "Steam Wallet Card (EU)", "sample_apple": "Apple Gift Card (US)", "sample_play": "Google Play Gift Card (US)", "sample_region": "米国アカウント専用", "sample_region_eu": "ユーロ圏アカウント専用", "sample_intro": "Claude Pro の個人向けプランです。月単位でご購入いただけます。", "sample_how1": "お支払い後、注文ページでコードをご確認ください。", "sample_how2": "注文ページの案内に沿って、ご利用を開始してください。", "sample_how3": "お困りの際は、注文番号を添えてサポートまでご連絡ください。", "eyebrow": "プラン・ギフトカード", "eyebrow_no": "ご注文 {no}", "p_title_loading": "商品を読み込んでいます。", "p_title_missing": "この商品は見つかりませんでした。", "p_not_found": "販売を終了したか、リンクが正しくない可能性があります。", "back_all": "すべての商品を見る ›", "balance_signin": "ログインするとご利用いただけます", "left_n": "在庫あり（残り {n} 点）", "st_in_long": "在庫あり、お支払い後すぐにお届け", "st_pre_long": "ご予約、{h} 時間以内にお届け", "ship_now": "お支払い後すぐにお届け", "ship_pre": "ご予約、{h} 時間以内にお届け", "qty_hint": "1 回のご注文で最大 {n} 点まで購入できます。", "submit_login": "ログインして購入する", "err_not_for_sale": "この商品は現在販売していません。ページを再読み込みして、ほかの種類をご覧ください。", "err_bad_quantity": "数量が正しくありません。もう一度お選びください。", "err_over_limit": "この商品には 1 日あたりの購入上限があり、上限に達しました。明日以降にお試しください。", "err_out_of_stock": "この種類はたった今売り切れました。別の種類をお選びください。", "err_not_delivered": "このご注文はまだお届けしていません。", "step_ship": "お届け", "step_view": "コードの確認", "state_wait": "ご予約中、{time} までにお届け", "state_ready": "ご確認いただけます", "state_shown": "確認済み", "title_sent": "ご注文の商品をお届けしました。", "sub_sent": "コードの準備ができました。下でご確認いただけます。", "sub_shown": "コードは下に表示されています。お早めにご利用ください。", "title_wait": "お支払いを確認し、ご予約を承りました。", "sub_wait": "{item} は現在在庫がないため、{time} までにお届けします。準備が整いしだいメールでお知らせします。", "foot_wait": "お届け前であれば、いつでもサポートにご連絡いただくと全額返金いたします。", "sub_card_refunded": "返金が完了しました。返金先はお送りしたメールをご確認ください。", "copy_all": "すべてコピー", "download": "テキストファイルでダウンロード", "codes_note": "コードがご利用いただけない場合は、注文番号を添えてサポートにご連絡ください。", "reveal": "コードを表示", "card_view_codes": "コードを確認", "badge_new": "新登場", "badge_hot": "人気", "badge_sale": "お買い得", "badge_pick": "おすすめ", "sample_pro": "個人向けプラン、月単位で購入", "sample_max5": "5 時間ごと・週ごとに Pro の 5 倍の使用量", "sample_max20": "週の使用量が Pro の 10 倍", "sample_m1": "1 か月", "sample_m3": "3 か月", "sample_m6": "6 か月", "sample_m12": "12 か月", "hl_label": "ポイント", "sample_hl1": "在庫あり、お支払い後すぐにお届け", "sample_hl2": "月単位で、必要な期間だけ購入", "sample_hl3": "Alipay・USDT に対応", "sample_body": "個人向けの Claude Pro です。毎日 Claude を使う方に向いています。お支払い後、注文ページでコードを確認し、表示される手順に沿ってご自身のアカウントで引き換えてください。", "sample_note1": "個人アカウント専用です。引き換える前に、アップグレードしたいアカウントでログインしているかご確認ください。", "sample_note2": "コードを表示した時点でお届け済みとなり、お客様都合による返金はできません。", "skip_content": "メインコンテンツに移動", "code_example": "コード例", "script_unavailable": "この機能には JavaScript が必要です。ページを再読み込みするか、サポートへお問い合わせください。", "retry": "再試行", "status_unavailable": "最新の状態を一時的に取得できません。", "checking_payment": "お支払いを確認しています。すでにお支払い済みの場合は、少し待ってから再確認してください。", "confirm_payment": "今回のお支払い金額を確認してください：{amount}。", "price_changed": "見積もりが変わりました。再度送信し、最新の金額を確認してください。", "billing_duplicate_unknown": "処理結果を確認できませんでした。同じ操作を再試行するか、注文履歴と残高を確認してください。"};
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
        orderHref: '/ja/orders/?no=' + encodeURIComponent(d.order_no || ''),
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
          if (!live) { location.href = '/ja/orders/'; return; }
          if (s.rbusy || !pays[payIdx]) return;
          const pk = pays[payIdx].key;
          const path = '/api/devices/' + d.id + '/renew';
          this.setState({ rbusy: true, rerr: '' });
          MacyunRT.checkout(path, path + '/quote', { months, pay_method: pk, lang: L.lang }, { months }, me.id, approve(pk)).then((r) => {
            if (r.status === 401) { this.signIn(); return; }
            if (!r.ok) { this.setState({ rbusy: false, rerr: r.cancelled ? '' : checkoutError(r) }); return; }
            location.href = r.data.pay_url || ('/ja/orders/?no=' + encodeURIComponent(r.data.no));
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
      const view = '/ja/cards/order/?no=' + encodeURIComponent(o.no);
      const act = { unpaid: L.act_pay, preorder: L.act_progress, delivered: L.card_view_codes }[o.status] || L.act_view;
      return { no: o.no, item: o.product + ' · ' + o.label, qty: o.qty, amount: usd(o.total), ...(opill[o.status] || opill.unpaid), action: act, href: view,
               hasReceipt: !!receipts['c:' + o.no], receiptHref: receipts['c:' + o.no] ? receiptHref(receipts['c:' + o.no]) : '', receiptText: L.receipt };
    });
    const orderRows = (orders || []).map((o) => {
      const view = '/ja/orders/?no=' + encodeURIComponent(o.no);
      const act = {
        unpaid: [L.act_pay, view], preorder: [L.act_progress, view], delivered: [L.act_view, view], refunded: [L.act_view, view],
        cancelled: [L.act_reorder, o.model === 'Mac Studio' ? '/ja/configure/mac-studio/' : '/ja/configure/mac-mini/']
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
        if (!live) { location.href = '/ja/login/'; return; }
        MacyunRT.api('POST', '/api/auth/logout').then(() => {
          if (window.MacyunNav) window.MacyunNav.signedOut();
          location.href = '/ja/login/';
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

MacyunRT.mount(Component, {"live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"メインナビゲーション\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ja/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"メニュー\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ja/mac-mini/\">Mac mini</a>\n<a href=\"/ja/mac-studio/\">Mac Studio</a>\n<a href=\"/ja/hosting/\">ハウジング</a>\n<a href=\"/ja/cards/\">Claude 開通代行<span class=\"gn-new\">新登場</span></a>\n<a href=\"/ja/support/\">サポート</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ja/account/\">マイデバイス</a>\n<a class=\"gn-login\" href=\"/ja/login/\">ログイン</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"アカウントメニュー\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ja/account/?tab=overview\">アカウントの概要</a>\n<a href=\"/ja/account/?tab=devices\">マイデバイス</a>\n<a href=\"/ja/account/?tab=orders\">ご注文履歴</a>\n<a href=\"/ja/account/?tab=orders#cards\">プラン・ギフトカードのご注文</a>\n<a href=\"/ja/account/?tab=balance\">残高</a>\n<a href=\"/ja/account/?tab=tickets\">チケット</a>\n<a href=\"/ja/account/?tab=settings\">アカウント設定</a>\n<button type=\"button\" class=\"gn-out\">ログアウト</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#account/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">アカウント</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">マイデバイス</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{email}} · <button type=\"button\" onClick=\"{{logout}}\" style=\"padding: 0; background: none; border: 0; color: #0066cc; font-size: inherit\">ログアウト</button></p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 32px; padding-bottom: 104px\">\n<sc-if value=\"{{loading}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; color: #6e6e73\">{{loadingText}}</p></sc-if>\n<sc-if value=\"{{loadFailed}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{loadError}}</p><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n<sc-if value=\"{{showTabs}}\" hint-placeholder-val=\"{{ true }}\">\n<div class=\"acct-tabs\" style=\"display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7\">\n<sc-for list=\"{{tabs}}\" as=\"t\" hint-placeholder-count=\"6\">\n<button id=\"account-tab-{{t.index}}\" type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}\">{{t.name}}</button>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<sc-if value=\"{{showMac}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{noDevices}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">レンタル中のマシンはまだありません</h2>\n<p style=\"margin-top: 8px; font-size: 17px; line-height: 1.47; color: #424245\">構成を選んでお支払いいただくと、在庫のあるマシンはすぐに開通し、接続情報がここに表示されます。</p>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; gap: 12px\"><a class=\"btn\" href=\"/ja/configure/mac-mini/\">Mac miniを構成する</a><a class=\"btn2\" href=\"/ja/configure/mac-studio/\">Mac Studioを構成する</a></div>\n</div>\n</sc-if>\n<sc-for list=\"{{devices}}\" as=\"d\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px\">\n<div style=\"display: flex; align-items: center; gap: 18px\">\n<div aria-hidden=\"true\" style=\"flex: none; width: 64px; height: 64px; border-radius: 16px; background: #fff; display: flex; align-items: center; justify-content: center\"><svg aria-hidden=\"true\" width=\"30\" height=\"30\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg></div>\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">{{d.name}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.spec}}</p>\n</div>\n</div>\n<span style=\"display: inline-flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{d.pillBg}}; color: {{d.pillInk}}; font-size: 13px; font-weight: 600\"><span aria-hidden=\"true\" style=\"width: 8px; height: 8px; border-radius: 50%; box-sizing: border-box; {{d.pillDot}}\"></span>{{d.pillText}}</span>\n</div>\n<sc-if value=\"{{d.active}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 24px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">接続情報 <span style=\"font-weight: 400; color: #6e6e73\">· SSH、UU Remote、Sunlogin</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.rows}}\" as=\"r\" hint-placeholder-count=\"8\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt style=\"color: #6e6e73\">{{r.label}}</dt><dd style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; overflow-wrap: anywhere\">{{r.value}}</span><sc-if value=\"{{r.secret}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{r.toggle}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.toggleText}}</button></sc-if><button type=\"button\" onClick=\"{{r.copy}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.copyText}}</button></dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">AIサブスクリプション <span style=\"font-weight: 400; color: #6e6e73\">· 当社がこのマシン上で開通します</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.ai}}\" as=\"a\" hint-placeholder-count=\"2\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt>{{a.name}}</dt><dd style=\"color: {{a.ink}}; font-weight: 600\">{{a.status}}</dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasSelf}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 16px 24px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px\">\n<div style=\"min-width: 0; max-width: 640px\">\n<h3 style=\"font-size: 14px; font-weight: 600; line-height: 1.43\">{{d.selfTitle}}</h3>\n<p role=\"status\" style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{d.selfInk}}\">{{d.selfText}}</p>\n</div>\n<sc-if value=\"{{d.selfButtons}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px\">\n<button type=\"button\" onClick=\"{{d.reboot}}\" disabled=\"{{d.selfBusy}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.rebootText}}</button>\n<sc-if value=\"{{d.canReset}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.toggleReset}}\" disabled=\"{{d.selfBusy}}\" aria-expanded=\"{{d.resetOpen}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e\">{{d.resetText}}</button></sc-if>\n</div>\n</sc-if>\n</div>\n<sc-if value=\"{{d.resetOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{d.resetGo}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 14px\">\n<p role=\"alert\" style=\"max-width: 680px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.resetWarn}}</p>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"reset-pw\">現在のパスワード</label>\n</div>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{d.selfBusy}}\" style=\"background: #b3261e\">{{d.resetGoText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{d.hasSelfErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.selfErr}}</p></sc-if>\n<sc-for list=\"{{d.comps}}\" as=\"c\" hint-placeholder-count=\"1\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{c.text}}</p>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 20px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{d.note}}</p>\n</sc-if>\n<div style=\"margin-top: 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 28px\">\n<p style=\"font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.dates}}</p>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px\">\n<a href=\"/ja/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">接続ガイド ›</a>\n<sc-if value=\"{{d.canReport}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.report}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">不具合を報告 ›</button></sc-if>\n<sc-if value=\"{{d.pending}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{d.orderHref}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">進行状況を見る ›</a></sc-if>\n<sc-if value=\"{{d.canAuto}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{d.toggleAuto}}\" aria-pressed=\"{{d.autoOn}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.autoText}}</button></sc-if>\n<sc-if value=\"{{d.canRenew}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" class=\"btn\" onClick=\"{{d.toggleRenew}}\">{{d.renewBtn}}</button></sc-if>\n</div>\n</div>\n<sc-if value=\"{{d.autoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{d.autoNote}}</p>\n</sc-if>\n<sc-if value=\"{{d.renewOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 20px; background: #fff; border-radius: 12px; padding: 24px\">\n<h3 style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{d.name}}を更新</h3>\n<div style=\"margin-top: 14px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.terms}}\" as=\"t\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{t.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{t.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{t.sub}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.pays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"button\" class=\"btn\" onClick=\"{{d.renewGo}}\" disabled=\"{{d.renewBusy}}\">{{d.renewGoText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{d.renewNote}}</span>\n</div>\n<sc-if value=\"{{d.hasRenewErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; color: #b3261e\">{{d.renewErr}}</p></sc-if>\n</div>\n</sc-if>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showOrders}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 16px; overflow-x: auto\">\n<sc-if value=\"{{noOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 24px 0; font-size: 17px; color: #6e6e73\">ご注文はまだありません。</p></sc-if>\n<div role=\"table\" aria-label=\"ご注文履歴\" style=\"min-width: 900px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">ご注文番号</span><span role=\"columnheader\">構成</span><span role=\"columnheader\">契約期間</span><span role=\"columnheader\">金額</span><span role=\"columnheader\">お支払い方法</span><span role=\"columnheader\">ステータス</span><span role=\"columnheader\">操作</span>\n</div>\n<sc-for list=\"{{orders}}\" as=\"o\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.spec}}</span><span role=\"cell\">{{o.term}}</span><span role=\"cell\">{{o.amount}}</span><span role=\"cell\">{{o.pay}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n<section id=\"cards\" aria-labelledby=\"cards-h\" style=\"margin-top: 48px\">\n<h2 id=\"cards-h\" style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">プラン・ギフトカードのご注文</h2>\n<sc-if value=\"{{noCardOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 16px 0 8px; font-size: 17px; color: #6e6e73\">ご注文はまだありません。<a href=\"/ja/cards/\">購入する ›</a></p></sc-if>\n<sc-if value=\"{{hasCardOrders}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 8px; overflow-x: auto\">\n<div role=\"table\" aria-labelledby=\"cards-h\" style=\"min-width: 760px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">ご注文番号</span><span role=\"columnheader\">商品</span><span role=\"columnheader\">台数</span><span role=\"columnheader\">金額</span><span role=\"columnheader\">ステータス</span><span role=\"columnheader\">操作</span>\n</div>\n<sc-for list=\"{{cardOrders}}\" as=\"o\" hint-placeholder-count=\"2\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.item}}</span><span role=\"cell\">{{o.qty}}</span><span role=\"cell\">{{o.amount}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n</sc-if>\n</section>\n</sc-if>\n<sc-if value=\"{{showWallet}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{hasWInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: {{wInfoInk}}\">{{wInfo}}</p></sc-if>\n<sc-if value=\"{{retryTopup}}\"><button class=\"btn2\" type=\"button\" onClick=\"{{checkTopup}}\" style=\"margin-top: 12px\">{{retryText}}</button></sc-if>\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-end; gap: 24px 64px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">アカウント残高</p><p style=\"margin-top: 4px; font-size: 48px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: {{wBalInk}}\">{{wBalance}}</p></div>\n<sc-if value=\"{{wHasCredit}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; gap: 24px 48px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">後払い枠</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wCredit}}</p></div>\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">利用可能額</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wAvail}}</p></div>\n</div>\n</sc-if>\n</div>\n<p style=\"margin-top: 16px; max-width: 680px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{wNote}}</p>\n<sc-if value=\"{{wHasDebt}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; max-width: 680px; font-size: 17px; line-height: 1.47; font-weight: 600; color: {{wDebtInk}}\">{{wDebt}}</p></sc-if>\n</div>\n<form onSubmit=\"{{topupGo}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">チャージ</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">チャージ後は、注文や更新のときに「アカウント残高」を選ぶだけで引き落とされ、毎回お支払い手続きをする必要はありません。残高は米ドル建てです。</p>\n</div>\n<div role=\"group\" aria-labelledby=\"w-amt-h\">\n<p id=\"w-amt-h\" style=\"font-size: 14px; font-weight: 600\">チャージ金額</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{amounts}}\" as=\"m\" hint-placeholder-count=\"5\">\n<button type=\"button\" aria-pressed=\"{{m.on}}\" onClick=\"{{m.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{m.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 56px\"><span style=\"font-size: 17px; font-weight: 600\">{{m.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{wCustom}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 320px\">\n<input id=\"w-amount\" type=\"text\" inputmode=\"numeric\" maxlength=\"5\" placeholder=\"10 – 10000\">\n<label for=\"w-amount\">その他の金額（米ドル）</label>\n</div>\n</sc-if>\n<div role=\"group\" aria-labelledby=\"w-pay-h\">\n<p id=\"w-pay-h\" style=\"font-size: 14px; font-weight: 600\">お支払い方法</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tpays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{p.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{topupBusy}}\">{{topupText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{topupNote}}</span>\n</div>\n<sc-if value=\"{{hasTopupErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{topupErr}}</p></sc-if>\n<sc-if value=\"{{showDevTopup}}\" hint-placeholder-val=\"{{ false }}\"><div><button type=\"button\" class=\"btn2\" onClick=\"{{devTopup}}\">{{devTopupText}}</button></div></sc-if>\n</form>\n<div>\n<h2 style=\"margin-top: 20px; font-size: 24px; font-weight: 600; line-height: 1.17\">残高の明細</h2>\n<sc-if value=\"{{noTxns}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 20px 0; font-size: 17px; color: #6e6e73\">残高の動きはまだありません。</p></sc-if>\n<div style=\"margin-top: 12px; overflow-x: auto\">\n<div role=\"table\" aria-label=\"残高の明細\" style=\"min-width: 640px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">日時</span><span role=\"columnheader\">内容</span><span role=\"columnheader\" style=\"text-align: right\">金額</span><span role=\"columnheader\" style=\"text-align: right\">残高</span>\n</div>\n<sc-for list=\"{{txns}}\" as=\"x\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; align-items: center; min-height: 60px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{x.at}}</span><span role=\"cell\"><span style=\"font-weight: 600\">{{x.kind}}</span> <span style=\"color: #6e6e73\">{{x.detail}}</span><sc-if value=\"{{x.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"> · <a href=\"{{x.receiptHref}}\" target=\"_blank\" rel=\"noopener\">{{x.receiptText}}</a></sc-if></span><span role=\"cell\" style=\"text-align: right; font-weight: 600; color: {{x.ink}}\">{{x.amount}}</span><span role=\"cell\" style=\"text-align: right\">{{x.after}}</span>\n</div>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{moreTxns}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{loadMore}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{moreText}}</button></sc-if>\n</div>\n</div>\n</sc-if>\n<sc-if value=\"{{showTickets}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px\">\n<p style=\"max-width: 640px; font-size: 17px; line-height: 1.47; color: #424245\">接続、ネットワーク、ハードウェアに問題があれば、ここからお知らせください。受付順に対応し、返信したらメールでお知らせします。</p>\n<button type=\"button\" class=\"{{composeClass}}\" onClick=\"{{toggleCompose}}\">{{composeText}}</button>\n</div>\n<sc-if value=\"{{composeOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{sendTicket}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">新しいチケット</h2>\n<div role=\"group\" aria-labelledby=\"t-dev-h\">\n<p id=\"t-dev-h\" style=\"font-size: 14px; font-weight: 600\">対象の機器</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tdevices}}\" as=\"x\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{x.on}}\" onClick=\"{{x.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{x.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{x.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{x.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div role=\"group\" aria-labelledby=\"t-cat-h\">\n<p id=\"t-cat-h\" style=\"font-size: 14px; font-weight: 600\">問題の種類</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tcats}}\" as=\"c\" hint-placeholder-count=\"6\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{c.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"t-body\" rows=\"5\" placeholder=\"例：いつから起きているか、どんな操作をしたか、表示されたメッセージなど\"></textarea>\n<label for=\"t-body\">問題の内容</label>\n</div>\n<sc-if value=\"{{hasTicketErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{ticketErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{ticketBusy}}\">{{sendTicketText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{hasTicketInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{ticketInfo}}</p></sc-if>\n<sc-if value=\"{{noTickets}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">まだチケットはありません。</p></sc-if>\n<sc-for list=\"{{tickets}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 20px\">\n<div style=\"min-width: 0\">\n<h2 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.title}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n</div>\n<span style=\"display: inline-flex; align-items: center; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 13px; font-weight: 600\">{{k.statusText}}</span>\n</div>\n<sc-if value=\"{{k.showPreview}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"margin-top: 14px; font-size: 17px; line-height: 1.47; color: #424245; overflow-wrap: anywhere\">{{k.preview}}</p></sc-if>\n<sc-if value=\"{{k.open}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 10px\">\n<sc-for list=\"{{k.messages}}\" as=\"m\" hint-placeholder-count=\"2\">\n<div style=\"background: {{m.bg}}; border-radius: 12px; padding: 14px 18px\">\n<p style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{m.who}} · {{m.at}}</p>\n<p style=\"margin-top: 6px; font-size: 17px; line-height: 1.47; white-space: pre-wrap; overflow-wrap: anywhere\">{{m.body}}</p>\n</div>\n</sc-for>\n</div>\n<sc-if value=\"{{k.isClosed}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.closedNote}}</p></sc-if>\n<form onSubmit=\"{{k.send}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 12px\">\n<div class=\"ff\">\n<textarea id=\"{{k.replyId}}\" rows=\"3\" placeholder=\"{{k.replyHint}}\"></textarea>\n<label for=\"{{k.replyId}}\">{{k.replyLabel}}</label>\n</div>\n<sc-if value=\"{{k.hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{k.err}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{k.busy}}\">{{k.sendText}}</button>\n<sc-if value=\"{{k.canClose}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{k.close}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.closeText}}</button></sc-if>\n</div>\n</form>\n</sc-if>\n<button type=\"button\" onClick=\"{{k.toggle}}\" aria-expanded=\"{{k.open}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.toggleText}}</button>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showApi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{apiIntro}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">APIでマシンを開通</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Macをまとめて、または自動で開通したいチーム向けです。お客様のプログラムから構成と在庫の確認、アカウント残高での注文・開通と更新、接続情報の取得ができます。APIのご利用には別途申請が必要で、承認後にAPIキーを発行できます。</p>\n<a href=\"/ja/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">APIドキュメントを読む ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiRejected}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #b64400\">{{apiRejectedText}}</p></sc-if>\n<sc-if value=\"{{apiForm}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{applyApi}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">APIの利用を申請</h2>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px\">\n<div class=\"ff\">\n<input id=\"a-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"a-company\">会社名・チーム名（任意）</label>\n</div>\n<div class=\"ff\">\n<input id=\"a-site\" type=\"text\" maxlength=\"255\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"a-site\">Webサイト（任意）</label>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"a-use\" rows=\"4\" placeholder=\"例：CIで毎日Mac miniを3台開通してiOSアプリをビルドし、終わったら更新するか期間満了で返却する\"></textarea>\n<label for=\"a-use\">ご利用目的</label>\n</div>\n<div role=\"group\" aria-labelledby=\"a-vol-h\">\n<p id=\"a-vol-h\" style=\"font-size: 14px; font-weight: 600\">1か月の開通予定台数</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{volumes}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{v.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"a-contact\" type=\"text\" maxlength=\"120\" placeholder=\"WeChat IDまたはTelegram\">\n<label for=\"a-contact\">ご連絡先（任意）</label>\n</div>\n<sc-if value=\"{{hasApplyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{applyErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{applyBusy}}\">{{applyBtn}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{apiPending}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">申請を受け付けました</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">できるだけ早く審査し、結果をメールでお知らせします。その間にAPIドキュメントもご覧ください。</p>\n<a href=\"/ja/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">APIドキュメントを読む ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiClosed}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">現在、新しいAPI利用の申請は受け付けていません</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">まとめての開通をご希望の場合は、チケットでご連絡ください。</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiSuspended}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">API利用は停止中です</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">現在、お客様のAPIキーはすべて使えません。ご不明な点はチケットでお問い合わせください。</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiOn}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<p style=\"max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">リクエストヘッダーにAPIキーを付ければ呼び出せます。参照用キーは照会のみ、取引用キーは注文と更新、マシンの接続情報の取得までできるため、信頼できるプログラムにだけ渡してください。</p>\n<a href=\"/ja/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">APIドキュメント ›</a>\n</div>\n<sc-if value=\"{{hasNewKey}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">新しいAPIキーを発行しました</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">キー全体が表示されるのは今回限りです。今すぐコピーして、安全な場所に保管してください。</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newKey}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copyKey}}\">{{copyKeyText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneKey}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{noKeys}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">APIキーはまだありません。</p></sc-if>\n<sc-for list=\"{{keys}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.name}} <span style=\"display: inline-flex; align-items: center; min-height: 26px; margin-left: 8px; padding: 0 12px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 12px; font-weight: 600; vertical-align: middle\">{{k.scope}}</span></h3>\n<p style=\"margin-top: 6px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px; color: #424245\">{{k.hint}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.ips}}</p>\n</div>\n<button type=\"button\" onClick=\"{{k.revoke}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{k.revokeText}}</button>\n</article>\n</sc-for>\n<form onSubmit=\"{{makeKey}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">APIキーを発行</h3>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-name\" type=\"text\" maxlength=\"60\" placeholder=\"例：CIビルドサーバー\">\n<label for=\"k-name\">名前</label>\n</div>\n<div role=\"group\" aria-labelledby=\"k-scope-h\">\n<p id=\"k-scope-h\" style=\"font-size: 14px; font-weight: 600\">権限</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{scopes}}\" as=\"c\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{c.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{c.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<textarea id=\"k-ips\" rows=\"2\" placeholder=\"203.0.113.10\"></textarea>\n<label for=\"k-ips\">IP許可リスト（任意）</label>\n</div>\n<p style=\"margin-top: -12px; font-size: 12px; line-height: 1.5; color: #6e6e73\">1行に1つずつIPアドレスまたは範囲を入力します（例：203.0.113.10、203.0.113.0/24）。空欄なら制限しません。</p>\n<sc-if value=\"{{needPw}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"k-pw\">現在のパスワード</label>\n</div>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.5; color: #6e6e73\">取引用キーは残高を使えるため、発行時にログインパスワードをもう一度確認します。</p>\n</sc-if>\n<sc-if value=\"{{hasKeyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{keyErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{keyBusy}}\">{{keyBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{keysLeft}}</span></div>\n</form>\n<div style=\"margin-top: 36px; display: flex; flex-direction: column; gap: 20px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Webhook</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">何度も問い合わせる必要はありません。マシンの開通、更新、終了間近、障害補償などのイベントが起きると、署名付きの JSON をお客様のサーバーに送信します。形式と検証方法は API ドキュメントをご覧ください。</p>\n</div>\n<sc-if value=\"{{hasNewSecret}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{whSecretTitle}}</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{whSecretNote}}</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newSecret}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copySecret}}\">{{copySecretText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneSecret}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{hasWhInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{whInfo}}</p></sc-if>\n<sc-for list=\"{{hooks}}\" as=\"h\" hint-placeholder-count=\"1\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<p style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere\">{{h.url}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{h.events}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{h.ink}}\">{{h.state}}</p>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; gap: 4px 24px\">\n<sc-if value=\"{{h.canEnable}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{h.enable}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.enableText}}</button></sc-if>\n<button type=\"button\" onClick=\"{{h.test}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.testText}}</button>\n<button type=\"button\" onClick=\"{{h.remove}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{h.removeText}}</button>\n</div>\n</div>\n</article>\n</sc-for>\n<sc-if value=\"{{canAddHook}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{addHook}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">エンドポイントを追加</h3>\n<div class=\"ff\" style=\"max-width: 560px\">\n<input id=\"w-url\" type=\"text\" maxlength=\"500\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"w-url\">Webhook の URL</label>\n</div>\n<div role=\"group\" aria-labelledby=\"w-ev-h\">\n<p id=\"w-ev-h\" style=\"font-size: 14px; font-weight: 600\">送信するイベント</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{whEvents}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace\">{{v.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{v.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"w-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"w-pw\">現在のパスワード</label>\n</div>\n<sc-if value=\"{{hasHookErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{hookErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{hookBusy}}\">{{hookBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{hooksLeft}}</span></div>\n</form>\n</sc-if>\n</div>\n</sc-if>\n</div>\n</sc-if>\n<sc-if value=\"{{showSettings}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{savePw}}\" style=\"margin-top: 32px; max-width: 460px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-direction: column; gap: 8px\"><span style=\"font-size: 14px; font-weight: 600\">ログイン用メールアドレス</span><span style=\"font-size: 17px; line-height: 1.47\">{{email}}</span></div>\n<div class=\"ff\">\n<input id=\"acc-old\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"acc-old\">現在のパスワード</label>\n</div>\n<div class=\"ff\">\n<input id=\"acc-new\" type=\"password\" autocomplete=\"new-password\" placeholder=\"8文字以上で、英字と数字を含めてください\">\n<label for=\"acc-new\">新しいパスワード</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{pwBusy}}\" style=\"align-self: flex-start\">パスワードを変更</button>\n<sc-if value=\"{{hasPwMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{pwInk}}\">{{pwMsg}}</p></sc-if>\n</form>\n<form onSubmit=\"{{saveBill}}\" style=\"margin-top: 56px; max-width: 560px; display: flex; flex-direction: column; gap: 18px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">領収書の宛名</h2>\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #6e6e73\">今後発行する領収書に記載されます。発行済みの領収書は変わりません。領収書は「注文」から開いて、印刷または PDF で保存できます。</p>\n</div>\n<div class=\"ff\">\n<input id=\"bill-name\" type=\"text\" maxlength=\"120\" autocomplete=\"name\" placeholder=\" \">\n<label for=\"bill-name\">氏名（任意）</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"bill-company\">会社名（任意）</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-tax\" type=\"text\" maxlength=\"64\" placeholder=\" \">\n<label for=\"bill-tax\">登録番号（任意）</label>\n</div>\n<div class=\"ff\">\n<textarea id=\"bill-addr\" rows=\"3\" placeholder=\" \"></textarea>\n<label for=\"bill-addr\">住所（任意）</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{billBusy}}\" style=\"align-self: flex-start\">宛名を保存</button>\n<sc-if value=\"{{hasBillMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{billInk}}\">{{billMsg}}</p></sc-if>\n</form>\n</sc-if>\n</sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"パンくずリスト\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ja/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">マイデバイス</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">レンタル</p><a href=\"/ja/mac-mini/\">Mac mini</a><a href=\"/ja/mac-studio/\">Mac Studio</a><a href=\"/ja/configure/mac-mini/\">カスタマイズ</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">ハウジング</p><a href=\"/ja/hosting/\">ハウジング</a><a href=\"/ja/hosting/apply/\">ハウジングを申し込む</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">プラン・ギフトカード</p><a href=\"/ja/cards/\">すべての商品</a><a href=\"/ja/account/?tab=orders#cards\">ご注文履歴</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">アカウント</p><a href=\"/ja/account/\">マイデバイス</a><a href=\"/ja/login/\">ログイン</a><a href=\"/ja/register/\">新規登録</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">サポート</p><a href=\"/ja/support/\">サポート</a><a href=\"/ja/support/\">接続ガイド</a><a href=\"/ja/support/\">お問い合わせ</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ja/developers/\">APIドキュメント</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">規約</p><a href=\"/ja/legal/terms/\">利用規約</a><a href=\"/ja/legal/privacy/\">プライバシーポリシー</a><a href=\"/ja/legal/refund/\">返金ポリシー</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">macyunは独立して運営する事業者です。Apple、OpenAI、Anthropic、Google、および本サイトに記載のその他のブランドとの提携関係はなく、各社の承認や後援も受けていません。記載の製品名および商標は各所有者に帰属します。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#account/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();