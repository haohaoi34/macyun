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
    const L = {"lang": "ja", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "マイデバイス", "tab2": "ご注文履歴", "tab3": "アカウント設定", "st_delivered": "納品済み", "st_unpaid": "お支払い待ち", "st_cancelled": "キャンセル済み", "pay_none": "未払い", "act_pay": "支払う", "act_progress": "進行状況を見る", "act_reorder": "もう一度注文", "show": "表示", "hide": "隠す", "copy": "コピー", "copied": "コピーしました", "code_get": "コードを送信", "err_generic": "問題が発生しました。しばらくしてからもう一度お試しください。", "err_network": "接続できませんでした。ネットワークをご確認のうえ、もう一度お試しください。", "err_bad_request": "入力内容に誤りがあります。ご確認のうえ、もう一度お試しください。", "err_bad_email": "有効なメールアドレスを入力してください。", "err_bad_login": "メールアドレスまたはパスワードが正しくありません。", "err_disabled": "このアカウントは停止されています。サポートまでお問い合わせください。", "err_too_many": "操作の回数が多すぎます。数分おいてからもう一度お試しください。", "err_code_wrong": "確認コードが正しくありません。", "err_code_expired": "確認コードの有効期限が切れています。もう一度取得してください。", "err_code_format": "メールに記載された6桁の確認コードを入力してください。", "err_email_taken": "このメールアドレスはすでに登録されています。ログインしてください。", "err_weak_password": "パスワードは8文字以上で、英字と数字の両方を含めてください。", "err_pw_mismatch": "2つのパスワードが一致しません。", "err_bad_password": "現在のパスワードが正しくありません。", "err_agree": "利用規約、返金ポリシー、プライバシーポリシーへの同意にチェックを入れてください。", "err_agree_terms": "利用規約とプライバシーポリシーへの同意にチェックを入れてください。", "err_fill": "すべての項目を入力してください。", "err_login_required": "ログインしてください。", "err_pay_unavailable": "現在お支払いをご利用いただけません。しばらくしてからお試しいただくか、サポートまでお問い合わせください。", "err_too_many_unpaid": "未払いのご注文が多すぎます。お支払いいただくか、一部のご注文をキャンセルしてください。", "err_bad_pay_method": "このお支払い方法は現在ご利用いただけません。別の方法をお選びください。", "err_not_unpaid": "このご注文はすでにお支払い待ちではありません。ページを再読み込みしてください。", "err_cannot_renew": "このマシンは現在更新できません。サポートまでお問い合わせください。", "err_not_found": "該当する情報が見つかりません。ページを再読み込みしてください。", "submitting": "送信中…", "loading": "読み込み中…", "login_title": "ログイン", "login_sub": "デバイスとご注文を管理できます。", "sign_in": "ログイン", "register": "新規登録", "renew": "更新する", "reset_title": "パスワードの再設定", "reset_sub": "メールに届く確認コードで、新しいパスワードを設定します。", "signing_in": "ログイン中…", "reset_go": "パスワードを再設定してログイン", "code_again": "再送信（{n}秒）", "code_sent_to": "{email} に確認コードを送信しました。有効期限は10分です。", "st_running": "稼働中", "st_preorder": "ご予約中", "st_expired": "期間満了", "st_refunded": "返金済み", "act_view": "詳細", "row_ip": "専用IPアドレス", "row_ssh_user": "SSHユーザ名", "row_ssh_password": "SSHパスワード", "row_ssh": "SSHコマンド", "row_uu_code": "UU Remote デバイスコード", "row_uu_password": "UU Remote 接続パスワード", "row_sun_id": "Sunlogin 識別コード", "row_sun_code": "Sunlogin 認証コード", "ai_active": "開通済み", "ai_pending": "開通手続き中", "pending_note": "お支払いを確認しました。この構成は現在在庫がないため、{time}までに開通します。開通後はここに接続情報が表示され、メールでもお知らせします。", "expired_note": "ご利用期間は{date}に満了しました。データ保管期間内に更新いただくと、そのまま再開できます。", "order_line": "注文番号 {no}", "dates": "{start}納品 · {end}満了", "dc_tw": "プノンペンのデータセンター", "renew_close": "閉じる", "renew_go": "{total}を支払う", "renew_note": "現在の満了日から{months}延長します。マシンもデータもそのままです。", "renew_tag": "更新", "pw_saved": "パスワードを変更しました。ほかの端末ではログアウトしました。", "tab_tickets": "チケット", "new_ticket": "新しいチケット", "cancel": "キャンセル", "no_device": "特定の機器ではない", "no_device_sub": "アカウント、お支払い、その他", "cat_connect": "接続できない", "cat_network": "ネットワーク・速度", "cat_hardware": "ハードウェア・システムの不具合", "cat_ai": "AIサブスクリプション", "cat_billing": "請求・更新", "cat_other": "その他", "st_t_open": "対応中", "st_t_answered": "回答済み", "st_t_closed": "クローズ", "ticket_meta": "チケット {no} · {time} 更新", "who_me": "あなた", "who_staff": "MacYun サポート", "colon": "：", "view_thread": "やり取りを見る", "hide_thread": "閉じる", "reply_label": "返信", "reply_hint": "状況の補足や、サポートからの質問への回答", "reply_send": "返信する", "close_ticket": "チケットをクローズ", "closed_note": "このチケットはクローズしました。問題が再発した場合は、下から返信するとチケットが再開されます。", "ticket_send": "チケットを送信", "ticket_sent": "チケットを送信しました。回答したらメールでお知らせします。ここからいつでも確認できます。", "err_ticket_short": "問題をもう少し具体的にご記入ください。", "err_ticket_cat": "問題の種類を選んでください。", "err_too_many_tickets": "クローズしていないチケットが多すぎます。解決済みのものを先にクローズしてください。", "sample_q1": "今朝からSSHの接続が遅く、ダウンロード速度がいつもの半分ほどしか出ません。", "sample_a1": "原因がわかりました。今朝、データセンターの上流回線で一時的な混雑があり、現在は復旧しています。お手数ですが、もう一度速度をお試しください。まだ遅い場合は、このチケットにそのままご返信ください。", "sample_q2": "Claude Maxにログインすると、アカウントの確認が必要と表示されます。対応をお願いできますか？", "sample_a2": "お使いのマシン上で確認をやり直し、問題なく使えるようになりました。このチケットはいったんクローズします。何かあればいつでもご返信ください。", "tab_balance": "残高", "tab_api": "API", "w_note_plain": "注文や更新のときに「アカウント残高」を選ぶと、ここから引き落とされます。", "w_note_credit": "残高が足りないときは、後払い枠を使って先に開通できます。マイナス分は{days}日以内にチャージして精算してください。", "w_debt": "現在{amount}の未払いがあります。{date}までにチャージしてください。", "w_overdue": "未払いの{amount}は精算期限（{date}）を過ぎています。精算するまで新しいマシンの開通と更新はできません。ご利用中のマシンはそのままお使いいただけます。", "w_topup": "お支払いへ進む", "w_topup_go": "{amount}を支払う", "w_note_alipay": "Alipayでは1米ドル＝{rate}人民元で換算してお支払いいただきます。", "w_note_usdt": "米ドル金額相当をUSDTでお支払いいただきます。ネットワークは決済ページで選べます。", "w_custom": "その他の金額", "w_paid": "チャージが完了し、残高を更新しました。", "w_waiting": "お支払いを確認しています。着金すると残高は自動で更新されるので、このページを閉じてもかまいません。", "w_dev": "支払いをシミュレート（開発モード）", "k_topup": "チャージ", "k_charge": "引き落とし", "k_refund": "返金", "k_adjust": "調整", "t_order": "注文 {no}", "more": "さらに前の明細を表示", "sample_adjust": "回線障害のお詫び", "sample_key": "CIビルドサーバー", "api_apply": "申請する", "api_rejected": "前回の申請は承認されませんでした。内容を補足して、もう一度お申し込みいただけます。", "api_review_note": "審査担当より：{note}", "vol_0": "1〜5台", "vol_1": "6〜20台", "vol_2": "21〜100台", "vol_3": "100台以上", "scope_read": "参照用", "scope_read_sub": "アカウント、構成、注文、デバイスを照会（マシンのパスワードは見られません）", "scope_trade": "取引用", "scope_trade_sub": "注文と更新、接続情報の取得もできます", "key_meta": "{created}に発行 · {used}", "key_used": "最終利用 {time}（{ip}）", "key_unused": "未使用", "key_ips": "IP許可リスト：{ips}", "key_any_ip": "IP制限なし", "key_create": "APIキーを発行", "key_revoke": "無効化", "key_revoke_confirm": "無効化すると、このキーを使っているプログラムはすぐに呼び出せなくなります。無効化しますか？", "key_done": "保存しました", "keys_left": "あと{n}個発行できます", "err_bad_amount": "10〜10,000の整数で金額（米ドル）を入力してください。", "err_insufficient_funds": "残高と利用可能額では、このご注文のお支払いに足りません。チャージするか、別のお支払い方法をお選びください。", "err_account_overdue": "未払いの期限を過ぎています。チャージして精算すると、開通と更新ができるようになります。", "err_use_case_short": "ご利用目的をもう少し詳しくご記入ください（20文字以上）。", "err_already_applied": "すでにお申し込みいただいています。審査結果をお待ちください。", "err_api_closed": "現在、新しいAPI利用の申請は受け付けていません。", "err_api_suspended": "お客様のAPI利用は停止されています。サポートまでお問い合わせください。", "err_api_not_approved": "API利用はまだ承認されていません。", "err_too_many_keys": "有効なAPIキーが上限に達しています。使っていないキーを無効化してください。", "err_key_name": "APIキーに名前を付けてください。", "err_bad_ip": "IP許可リストに読み取れないアドレスがあります。形式をご確認ください。", "autorenew_on": "自動更新をオンにする", "autorenew_off": "自動更新をオフにする", "autorenew_note": "自動更新がオンです：終了日の 2 日前に、残高から 1 か月分を更新します。残高が足りない場合はメールでお知らせします。", "self_title": "メンテナンス", "self_reboot": "再起動", "self_reset": "リセット", "self_reset_close": "リセットをやめる", "self_idle": "動作が止まったり接続できなくなったりしたときは、ここから Mac を再起動できます。", "self_reboot_running": "再起動しています。約 2 分後に再接続できます。", "self_reset_running": "リセットしています。約 10 分かかります。完了すると接続パスワードが新しくなり、メールでお知らせします。", "self_done_reboot": "{time} に再起動しました。", "self_done_reset": "{time} にリセットしました。接続パスワードは新しくなっています。", "self_failed": "{time} の操作は完了しませんでした。担当者に通知が届いており、対応いたします。", "self_offline": "この Mac には現在接続できません。担当者に通知が届いています。復旧後、停止していた時間はご利用期間に自動で加算されます。", "self_unavailable": "この Mac ではまだご自身での再起動・リセットができません。必要なときはサポートチケットでご連絡ください。", "self_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "reset_warn": "リセットすると、この Mac 上のユーザーアカウントを、中のすべてのファイルやアプリの設定とともに削除し、新しいアカウントに置き換えます。ログインパスワードとリモート接続のパスワードも変わります。元に戻せないため、必要なファイルは先にバックアップしてください。macOS とプリインストールのアプリはそのまま残ります。", "reset_erase": "すべて削除してリセット", "reboot_confirm": "この Mac を今すぐ再起動しますか？実行中のアプリは終了します。", "comp_line": "{time}：約 {minutes} 分間接続できなかったため、ご利用期間を {hours} 時間延長しました。", "comp_manual": "{time}：ご利用期間を {hours} 時間延長しました。", "receipt": "領収書", "bill_saved": "保存しました。今後発行する領収書に反映されます。", "err_captcha_failed": "セキュリティチェックを通過できませんでした。もう一度お試しください。", "err_machine_offline": "この Mac には現在接続できないため、操作できません。担当者に通知が届いています。", "err_job_running": "前回の再起動またはリセットがまだ終わっていません。少しお待ちください。", "err_locked": "ご利用期間が終了しています。更新してから操作してください。", "err_inactive": "このデバイスは現在ご利用中ではありません。", "err_no_agent": "この Mac はセルフサービスに対応していません。サポートチケットでご連絡ください。", "err_agent_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "err_webhook_https_only": "Webhook の URL は https:// で始まる必要があります。", "err_webhook_bad_url": "この URL は Webhook に使えません。", "err_webhook_private_address": "Webhook の URL は公開アドレスである必要があります。プライベートやローカルのアドレスは使えません。", "err_webhook_unresolvable": "このホスト名は名前解決できません。URL をご確認ください。", "err_webhook_limit": "エンドポイントは 5 つまでです。先に 1 つ削除してください。", "wh_all": "すべてのイベント", "wh_all_sub": "今後追加されるイベントも含みます", "wh_add": "追加", "wh_test": "テスト送信", "wh_delete": "削除", "wh_enable": "再び有効にする", "wh_last_ok": "最終配信：{time}", "wh_never": "まだ配信されていません", "wh_fail": "直近のエラー：{error}", "wh_off": "停止中：{why}", "wh_left": "あと {n} 件追加できます", "wh_test_sent": "テストイベントを送信しました。数秒で届きます。", "wh_delete_confirm": "このエンドポイントを削除しますか？今後イベントは送信されません。", "wh_secret_title": "署名シークレット", "wh_secret_note": "全体が表示されるのは今回だけです。今すぐコピーして保存してください。各リクエストの Macyun-Signature ヘッダーの検証に使います。", "ev_order_paid": "注文の支払い完了", "ev_device_ready": "マシンの準備完了", "ev_device_renewed": "期間の更新完了", "ev_device_expiring": "終了間近（7・3・1 日前）", "ev_device_expired": "期間終了", "ev_device_released": "マシンの返却完了", "ev_device_compensated": "障害の補償", "ev_device_reset": "リセット完了", "ev_order_refunded": "注文の返金", "otp_note": "このアカウントでは2段階認証が有効です。認証アプリに表示される6桁のコードを入力してください。スマートフォンが手元にない場合は、回復用コードを使えます。", "err_otp_required": "2段階認証コードを入力してください。", "err_bad_otp": "コードが正しくないか、すでに使用されています。認証アプリに新しく表示された6桁のコード、またはまだ使っていない回復用コードを入力してください。"};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/ja/account/';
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
      if (!live) { location.href = '/ja/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"メインナビゲーション\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ja/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"メニュー\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ja/mac-mini/\">Mac mini</a>\n<a href=\"/ja/mac-studio/\">Mac Studio</a>\n<a href=\"/ja/hosting/\">ハウジング</a>\n<a href=\"/ja/cards/\">Claude 開通代行<span class=\"gn-new\">新登場</span></a>\n<a href=\"/ja/partners/\">パートナー</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ja/account/\">マイデバイス</a>\n<a class=\"gn-login\" href=\"/ja/login/\">ログイン</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"アカウントメニュー\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ja/account/?tab=overview\">アカウントの概要</a>\n<a href=\"/ja/account/?tab=devices\">マイデバイス</a>\n<a href=\"/ja/account/?tab=orders\">ご注文履歴</a>\n<a href=\"/ja/account/?tab=orders#cards\">プラン・ギフトカードのご注文</a>\n<a href=\"/ja/account/?tab=balance\">残高</a>\n<a href=\"/ja/account/?tab=tickets\">チケット</a>\n<a href=\"/ja/account/?tab=settings\">アカウント設定</a>\n<button type=\"button\" class=\"gn-out\">ログアウト</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Telegram でサポートに問い合わせる\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>サポート</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">アカウント</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">メールアドレス</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">パスワード</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6桁の数字または回復用コード\">\n<label for=\"login-otp\">2段階認証コード</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">このデバイスでログイン状態を保持する</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">パスワードをお忘れですか？</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">ご登録のメールアドレスを入力してください。新しいパスワードを設定するための確認コードをお送りします。</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">メールアドレス</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6桁の数字\">\n<label for=\"reset-code\">メール認証コード</label>\n<span class=\"ff-size\" aria-hidden=\"true\">メール認証コード</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"8文字以上で、英字と数字を含めてください\">\n<label for=\"reset-pw\">新しいパスワード</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6桁の数字または回復用コード\">\n<label for=\"reset-otp\">2段階認証コード</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">ログインに戻る</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">アカウントをお持ちでない方は<a href=\"/ja/register/\">新規登録 ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"パンくずリスト\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ja/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">ログイン</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">レンタル</p><a href=\"/ja/mac-mini/\">Mac mini</a><a href=\"/ja/mac-studio/\">Mac Studio</a><a href=\"/ja/configure/mac-mini/\">カスタマイズ</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">ハウジング</p><a href=\"/ja/hosting/\">ハウジング</a><a href=\"/ja/hosting/apply/\">ハウジングを申し込む</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">プラン・ギフトカード</p><a href=\"/ja/cards/\">すべての商品</a><a href=\"/ja/account/?tab=orders#cards\">ご注文履歴</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">アカウント</p><a href=\"/ja/account/\">マイデバイス</a><a href=\"/ja/login/\">ログイン</a><a href=\"/ja/register/\">新規登録</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">サポート</p><a href=\"/ja/support/\">サポート</a><a href=\"/ja/support/\">接続ガイド</a><a href=\"/ja/support/\">お問い合わせ</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ja/developers/\">APIドキュメント</a><a href=\"/ja/partners/\">パートナー</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">規約</p><a href=\"/ja/legal/terms/\">利用規約</a><a href=\"/ja/legal/privacy/\">プライバシーポリシー</a><a href=\"/ja/legal/refund/\">返金ポリシー</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">macyunは独立して運営する事業者です。Apple、OpenAI、Anthropic、Google、および本サイトに記載のその他のブランドとの提携関係はなく、各社の承認や後援も受けていません。記載の製品名および商標は各所有者に帰属します。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();