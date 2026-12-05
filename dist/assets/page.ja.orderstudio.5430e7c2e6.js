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
    const L = {"lang": "ja", "money": "US${n}", "sep": ",", "dec": ".", "blurb_mini": "M4、M6、M5 Proチップから選択", "blurb_studio": "M5 Max、M5 Ultraチップから選択", "chip": "{c}チップ", "tier": "{name} · ${usd}プラン", "tier_full": "{name} · ${usd}プラン", "term1": "月払い", "term3": "3か月払い", "term6": "6か月払い", "term12": "年払い", "off": "{p}%オフ", "pay_alipay": "Alipay", "pay_alipay_sub": "QRコードを読み取るか、アプリでお支払い", "pay_wechat": "WeChat Pay", "pay_wechat_sub": "WeChatでQRコードを読み取ってお支払い", "cpu": "{n}コアCPU", "gpu": "{n}コアGPU", "mem": "{n}GBユニファイドメモリ", "ssd": "{s} SSDストレージ", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n}か月", "delta_plus": "+ {p}/月", "delta_minus": "− {p}/月", "from": "月額{p}〜", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu}〜", "variant": "{cpu}、{gpu}", "needs": "{gpu}との組み合わせが必要です", "none": "追加しない", "none_sub": "オプションなし", "official": "公式価格 {p}/月", "term_sub": "{months} · {tag}", "per_month_eq": "月あたり{p}", "short": "{chip} · {mem} · {ssd}", "line": "{chip}、{cpu}、{gpu}、{mem}、{ssd}。プノンペンのデータセンターに設置し、専用の住宅用ブロードバンド回線と固定IPがつきます。", "list_sep": "、", "term_line": "{label} · {months}", "guard_title": "アカウント停止補償", "guard_sub": "本マシンでのコーディング専用。契約期間中に停止された場合は、48時間以内に同じプランの新しいアカウントを無料でご用意します。", "guard_name": "{name}（アカウント停止補償つき）", "stock_in": "在庫あり · お支払い後に自動開通", "stock_pre": "ご予約 · 72時間以内に開通", "stock_unknown": "在庫ありは即時開通 · ご予約は72時間以内", "cny": "{n}人民元", "pay_cny": "{method}で{cny}をお支払い · 1米ドル＝{rate}人民元", "pay_via": "{method}でお支払い", "notify_to": "開通のお知らせと請求書は、アカウントのメールアドレス（{email}）にお送りします。", "notify_account": "開通のお知らせと請求書は、アカウントのメールアドレスにお送りします。", "promo_apply": "適用", "promo_checking": "確認中…", "promo_applied": "割引コード {code} を適用しました", "promo_remove": "取り消す", "promo_row": "割引コード {code}", "promo_invalid": "この割引コードは無効です。内容をご確認のうえ、もう一度入力してください。", "promo_expired": "この割引コードは有効期限が切れています。", "promo_not_started": "この割引コードはまだご利用いただけません。", "promo_used_up": "この割引コードは利用上限に達しました。", "promo_wrong_model": "この割引コードは、選択中の機種には使えません。", "promo_min_months": "この割引コードを使うには、より長い契約期間を選んでください。", "promo_new_only": "この割引コードは新規のご注文専用で、更新には使えません。", "promo_already_used": "この割引コードはすでにご利用済みです。", "submit": "注文を確定して支払う", "pay_usdt": "暗号資産", "pay_usdt_sub": "USDTで支払い（ネットワークを選択可）", "pay_balance": "アカウント残高", "pay_balance_sub": "利用可能額 {n}", "pay_usdt_line": "{usd}相当をUSDTで支払う", "pay_balance_line": "アカウント残高から{usd}を引き落とし", "member_row": "お客様専用の割引", "member_ai_row": "AIサブスクリプションの専用割引", "err_email_unavailable": "このメールアドレスはアカウントなしのご購入にはご利用いただけません。別のメールアドレスをお使いいただくか、ログインしてからご注文ください。", "err_guest_unpaid": "このメールアドレスには未払いのご注文が多すぎます。先にお支払いいただくか、自動でキャンセルされるまでお待ちください。", "err_signed_in": "すでにログインしています。ページを再読み込みしてから、もう一度ご注文ください。", "tab1": "マイデバイス", "tab2": "ご注文履歴", "tab3": "アカウント設定", "st_delivered": "納品済み", "st_unpaid": "お支払い待ち", "st_cancelled": "キャンセル済み", "pay_none": "未払い", "act_pay": "支払う", "act_progress": "進行状況を見る", "act_reorder": "もう一度注文", "show": "表示", "hide": "隠す", "copy": "コピー", "copied": "コピーしました", "code_get": "コードを送信", "err_generic": "問題が発生しました。しばらくしてからもう一度お試しください。", "err_network": "接続できませんでした。ネットワークをご確認のうえ、もう一度お試しください。", "err_bad_request": "入力内容に誤りがあります。ご確認のうえ、もう一度お試しください。", "err_bad_email": "有効なメールアドレスを入力してください。", "err_bad_login": "メールアドレスまたはパスワードが正しくありません。", "err_disabled": "このアカウントは停止されています。サポートまでお問い合わせください。", "err_too_many": "操作の回数が多すぎます。数分おいてからもう一度お試しください。", "err_code_wrong": "確認コードが正しくありません。", "err_code_expired": "確認コードの有効期限が切れています。もう一度取得してください。", "err_code_format": "メールに記載された6桁の確認コードを入力してください。", "err_email_taken": "このメールアドレスはすでに登録されています。ログインしてください。", "err_weak_password": "パスワードは8文字以上で、英字と数字の両方を含めてください。", "err_pw_mismatch": "2つのパスワードが一致しません。", "err_bad_password": "現在のパスワードが正しくありません。", "err_agree": "利用規約、返金ポリシー、プライバシーポリシーへの同意にチェックを入れてください。", "err_agree_terms": "利用規約とプライバシーポリシーへの同意にチェックを入れてください。", "err_fill": "すべての項目を入力してください。", "err_login_required": "ログインしてください。", "err_pay_unavailable": "現在お支払いをご利用いただけません。しばらくしてからお試しいただくか、サポートまでお問い合わせください。", "err_too_many_unpaid": "未払いのご注文が多すぎます。お支払いいただくか、一部のご注文をキャンセルしてください。", "err_bad_pay_method": "このお支払い方法は現在ご利用いただけません。別の方法をお選びください。", "err_not_unpaid": "このご注文はすでにお支払い待ちではありません。ページを再読み込みしてください。", "err_cannot_renew": "このマシンは現在更新できません。サポートまでお問い合わせください。", "err_not_found": "該当する情報が見つかりません。ページを再読み込みしてください。", "submitting": "送信中…", "loading": "読み込み中…", "login_title": "ログイン", "login_sub": "デバイスとご注文を管理できます。", "sign_in": "ログイン", "register": "新規登録", "renew": "更新する", "reset_title": "パスワードの再設定", "reset_sub": "メールに届く確認コードで、新しいパスワードを設定します。", "signing_in": "ログイン中…", "reset_go": "パスワードを再設定してログイン", "code_again": "再送信（{n}秒）", "code_sent_to": "{email} に確認コードを送信しました。有効期限は10分です。", "st_running": "稼働中", "st_preorder": "ご予約中", "st_expired": "期間満了", "st_refunded": "返金済み", "act_view": "詳細", "row_ip": "専用IPアドレス", "row_ssh_user": "SSHユーザ名", "row_ssh_password": "SSHパスワード", "row_ssh": "SSHコマンド", "row_uu_code": "UU Remote デバイスコード", "row_uu_password": "UU Remote 接続パスワード", "row_sun_id": "Sunlogin 識別コード", "row_sun_code": "Sunlogin 認証コード", "ai_active": "開通済み", "ai_pending": "開通手続き中", "pending_note": "お支払いを確認しました。この構成は現在在庫がないため、{time}までに開通します。開通後はここに接続情報が表示され、メールでもお知らせします。", "expired_note": "ご利用期間は{date}に満了しました。データ保管期間内に更新いただくと、そのまま再開できます。", "order_line": "注文番号 {no}", "dates": "{start}納品 · {end}満了", "dc_tw": "プノンペンのデータセンター", "renew_close": "閉じる", "renew_go": "{total}を支払う", "renew_note": "現在の満了日から{months}延長します。マシンもデータもそのままです。", "renew_tag": "更新", "pw_saved": "パスワードを変更しました。ほかの端末ではログアウトしました。", "tab_tickets": "チケット", "new_ticket": "新しいチケット", "cancel": "キャンセル", "no_device": "特定の機器ではない", "no_device_sub": "アカウント、お支払い、その他", "cat_connect": "接続できない", "cat_network": "ネットワーク・速度", "cat_hardware": "ハードウェア・システムの不具合", "cat_ai": "AIサブスクリプション", "cat_billing": "請求・更新", "cat_other": "その他", "st_t_open": "対応中", "st_t_answered": "回答済み", "st_t_closed": "クローズ", "ticket_meta": "チケット {no} · {time} 更新", "who_me": "あなた", "who_staff": "MacYun サポート", "colon": "：", "view_thread": "やり取りを見る", "hide_thread": "閉じる", "reply_label": "返信", "reply_hint": "状況の補足や、サポートからの質問への回答", "reply_send": "返信する", "close_ticket": "チケットをクローズ", "closed_note": "このチケットはクローズしました。問題が再発した場合は、下から返信するとチケットが再開されます。", "ticket_send": "チケットを送信", "ticket_sent": "チケットを送信しました。回答したらメールでお知らせします。ここからいつでも確認できます。", "err_ticket_short": "問題をもう少し具体的にご記入ください。", "err_ticket_cat": "問題の種類を選んでください。", "err_too_many_tickets": "クローズしていないチケットが多すぎます。解決済みのものを先にクローズしてください。", "sample_q1": "今朝からSSHの接続が遅く、ダウンロード速度がいつもの半分ほどしか出ません。", "sample_a1": "原因がわかりました。今朝、データセンターの上流回線で一時的な混雑があり、現在は復旧しています。お手数ですが、もう一度速度をお試しください。まだ遅い場合は、このチケットにそのままご返信ください。", "sample_q2": "Claude Maxにログインすると、アカウントの確認が必要と表示されます。対応をお願いできますか？", "sample_a2": "お使いのマシン上で確認をやり直し、問題なく使えるようになりました。このチケットはいったんクローズします。何かあればいつでもご返信ください。", "tab_balance": "残高", "tab_api": "API", "w_note_plain": "注文や更新のときに「アカウント残高」を選ぶと、ここから引き落とされます。", "w_note_credit": "残高が足りないときは、後払い枠を使って先に開通できます。マイナス分は{days}日以内にチャージして精算してください。", "w_debt": "現在{amount}の未払いがあります。{date}までにチャージしてください。", "w_overdue": "未払いの{amount}は精算期限（{date}）を過ぎています。精算するまで新しいマシンの開通と更新はできません。ご利用中のマシンはそのままお使いいただけます。", "w_topup": "お支払いへ進む", "w_topup_go": "{amount}を支払う", "w_note_alipay": "Alipayでは1米ドル＝{rate}人民元で換算してお支払いいただきます。", "w_note_usdt": "米ドル金額相当をUSDTでお支払いいただきます。ネットワークは決済ページで選べます。", "w_custom": "その他の金額", "w_paid": "チャージが完了し、残高を更新しました。", "w_waiting": "お支払いを確認しています。着金すると残高は自動で更新されるので、このページを閉じてもかまいません。", "w_dev": "支払いをシミュレート（開発モード）", "k_topup": "チャージ", "k_charge": "引き落とし", "k_refund": "返金", "k_adjust": "調整", "t_order": "注文 {no}", "more": "さらに前の明細を表示", "sample_adjust": "回線障害のお詫び", "sample_key": "CIビルドサーバー", "api_apply": "申請する", "api_rejected": "前回の申請は承認されませんでした。内容を補足して、もう一度お申し込みいただけます。", "api_review_note": "審査担当より：{note}", "vol_0": "1〜5台", "vol_1": "6〜20台", "vol_2": "21〜100台", "vol_3": "100台以上", "scope_read": "参照用", "scope_read_sub": "アカウント、構成、注文、デバイスを照会（マシンのパスワードは見られません）", "scope_trade": "取引用", "scope_trade_sub": "注文と更新、接続情報の取得もできます", "key_meta": "{created}に発行 · {used}", "key_used": "最終利用 {time}（{ip}）", "key_unused": "未使用", "key_ips": "IP許可リスト：{ips}", "key_any_ip": "IP制限なし", "key_create": "APIキーを発行", "key_revoke": "無効化", "key_revoke_confirm": "無効化すると、このキーを使っているプログラムはすぐに呼び出せなくなります。無効化しますか？", "key_done": "保存しました", "keys_left": "あと{n}個発行できます", "err_bad_amount": "10〜10,000の整数で金額（米ドル）を入力してください。", "err_insufficient_funds": "残高と利用可能額では、このご注文のお支払いに足りません。チャージするか、別のお支払い方法をお選びください。", "err_account_overdue": "未払いの期限を過ぎています。チャージして精算すると、開通と更新ができるようになります。", "err_use_case_short": "ご利用目的をもう少し詳しくご記入ください（20文字以上）。", "err_already_applied": "すでにお申し込みいただいています。審査結果をお待ちください。", "err_api_closed": "現在、新しいAPI利用の申請は受け付けていません。", "err_api_suspended": "お客様のAPI利用は停止されています。サポートまでお問い合わせください。", "err_api_not_approved": "API利用はまだ承認されていません。", "err_too_many_keys": "有効なAPIキーが上限に達しています。使っていないキーを無効化してください。", "err_key_name": "APIキーに名前を付けてください。", "err_bad_ip": "IP許可リストに読み取れないアドレスがあります。形式をご確認ください。", "autorenew_on": "自動更新をオンにする", "autorenew_off": "自動更新をオフにする", "autorenew_note": "自動更新がオンです：終了日の 2 日前に、残高から 1 か月分を更新します。残高が足りない場合はメールでお知らせします。", "self_title": "メンテナンス", "self_reboot": "再起動", "self_reset": "リセット", "self_reset_close": "リセットをやめる", "self_idle": "動作が止まったり接続できなくなったりしたときは、ここから Mac を再起動できます。", "self_reboot_running": "再起動しています。約 2 分後に再接続できます。", "self_reset_running": "リセットしています。約 10 分かかります。完了すると接続パスワードが新しくなり、メールでお知らせします。", "self_done_reboot": "{time} に再起動しました。", "self_done_reset": "{time} にリセットしました。接続パスワードは新しくなっています。", "self_failed": "{time} の操作は完了しませんでした。担当者に通知が届いており、対応いたします。", "self_offline": "この Mac には現在接続できません。担当者に通知が届いています。復旧後、停止していた時間はご利用期間に自動で加算されます。", "self_unavailable": "この Mac ではまだご自身での再起動・リセットができません。必要なときはサポートチケットでご連絡ください。", "self_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "reset_warn": "リセットすると、この Mac 上のユーザーアカウントを、中のすべてのファイルやアプリの設定とともに削除し、新しいアカウントに置き換えます。ログインパスワードとリモート接続のパスワードも変わります。元に戻せないため、必要なファイルは先にバックアップしてください。macOS とプリインストールのアプリはそのまま残ります。", "reset_erase": "すべて削除してリセット", "reboot_confirm": "この Mac を今すぐ再起動しますか？実行中のアプリは終了します。", "comp_line": "{time}：約 {minutes} 分間接続できなかったため、ご利用期間を {hours} 時間延長しました。", "comp_manual": "{time}：ご利用期間を {hours} 時間延長しました。", "receipt": "領収書", "bill_saved": "保存しました。今後発行する領収書に反映されます。", "err_captcha_failed": "セキュリティチェックを通過できませんでした。もう一度お試しください。", "err_machine_offline": "この Mac には現在接続できないため、操作できません。担当者に通知が届いています。", "err_job_running": "前回の再起動またはリセットがまだ終わっていません。少しお待ちください。", "err_locked": "ご利用期間が終了しています。更新してから操作してください。", "err_inactive": "このデバイスは現在ご利用中ではありません。", "err_no_agent": "この Mac はセルフサービスに対応していません。サポートチケットでご連絡ください。", "err_agent_old": "管理プログラムを更新しています。数分後にもう一度お試しください。", "err_webhook_https_only": "Webhook の URL は https:// で始まる必要があります。", "err_webhook_bad_url": "この URL は Webhook に使えません。", "err_webhook_private_address": "Webhook の URL は公開アドレスである必要があります。プライベートやローカルのアドレスは使えません。", "err_webhook_unresolvable": "このホスト名は名前解決できません。URL をご確認ください。", "err_webhook_limit": "エンドポイントは 5 つまでです。先に 1 つ削除してください。", "wh_all": "すべてのイベント", "wh_all_sub": "今後追加されるイベントも含みます", "wh_add": "追加", "wh_test": "テスト送信", "wh_delete": "削除", "wh_enable": "再び有効にする", "wh_last_ok": "最終配信：{time}", "wh_never": "まだ配信されていません", "wh_fail": "直近のエラー：{error}", "wh_off": "停止中：{why}", "wh_left": "あと {n} 件追加できます", "wh_test_sent": "テストイベントを送信しました。数秒で届きます。", "wh_delete_confirm": "このエンドポイントを削除しますか？今後イベントは送信されません。", "wh_secret_title": "署名シークレット", "wh_secret_note": "全体が表示されるのは今回だけです。今すぐコピーして保存してください。各リクエストの Macyun-Signature ヘッダーの検証に使います。", "ev_order_paid": "注文の支払い完了", "ev_device_ready": "マシンの準備完了", "ev_device_renewed": "期間の更新完了", "ev_device_expiring": "終了間近（7・3・1 日前）", "ev_device_expired": "期間終了", "ev_device_released": "マシンの返却完了", "ev_device_compensated": "障害の補償", "ev_device_reset": "リセット完了", "ev_order_refunded": "注文の返金", "otp_note": "このアカウントでは2段階認証が有効です。認証アプリに表示される6桁のコードを入力してください。スマートフォンが手元にない場合は、回復用コードを使えます。", "err_otp_required": "2段階認証コードを入力してください。", "err_bad_otp": "コードが正しくないか、すでに使用されています。認証アプリに新しく表示された6桁のコード、またはまだ使っていない回復用コードを入力してください。", "skip_content": "メインコンテンツに移動", "code_example": "コード例", "script_unavailable": "この機能には JavaScript が必要です。ページを再読み込みするか、サポートへお問い合わせください。", "retry": "再試行", "status_unavailable": "最新の状態を一時的に取得できません。", "checking_payment": "お支払いを確認しています。すでにお支払い済みの場合は、少し待ってから再確認してください。", "confirm_payment": "今回のお支払い金額を確認してください：{amount}。", "price_changed": "見積もりが変わりました。再度送信し、最新の金額を確認してください。", "billing_duplicate_unknown": "処理結果を確認できませんでした。同じ操作を再試行するか、注文履歴と残高を確認してください。"};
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
    const P = MacyunRT.prices({"mac": [{"model": "Mac mini", "first": 1, "chips": [{"chip": "M4", "base": 9990, "variants": [[10, 10, 0]], "memory": [[16, 0], [24, 4000]], "storage": [[256, 0], [512, 4000]]}, {"chip": "M6", "base": 11900, "variants": [[12, 12, 0]], "memory": [[16, 0], [24, 4000], [32, 8000]], "storage": [[256, 0], [512, 4000], [1024, 10000], [2048, 20000]]}, {"chip": "M5 Pro", "base": 19900, "variants": [[15, 16, 0], [18, 20, 2000]], "memory": [[24, 0], [48, 12000], [64, 20000]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}]}, {"model": "Mac Studio", "first": 0, "chips": [{"chip": "M5 Max", "base": 29900, "variants": [[18, 32, 0], [18, 40, 6000]], "memory": [[36, 0, [0]], [48, 0, [1]], [64, 8000, [1]], [128, 40000, [1]]], "storage": [[512, 0], [1024, 6000], [2048, 16000], [4096, 36000], [8192, 76000]]}, {"chip": "M5 Ultra", "base": 59900, "variants": [[30, 64, 0], [36, 80, 13000]], "memory": [[96, 0], [256, 80000], [512, 310000, [1]]], "storage": [[1024, 0], [2048, 10000], [4096, 30000], [8192, 70000], [16384, 150000]]}]}], "ai": {"claude": [{"brand": "Claude", "name": "Pro", "split": false, "official": 2000, "price": 3000, "guard": 1000}, {"brand": "Claude", "name": "Max", "split": false, "official": 10000, "price": 15000, "guard": 5000}, {"brand": "Claude", "name": "Ultra", "split": false, "official": 20000, "price": 30000, "guard": 10000}]}, "terms": [[1, 1], [3, 0.95], [6, 0.9], [12, 0.85]]}, this);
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
    // The providers in the price list the page was built with: it has a block for each of them.
    const AI_PROPS = { gpt: ['aiGpt', 'gGpt'], claude: ['aiClaude', 'gClaude'], gemini: ['aiGemini', 'gGemini'] };
    const aiKeys = ["claude"] ?? Object.keys(P.ai);
    const aiData = aiKeys.filter((key) => P.ai[key]).map((key) => ({ key, tiers: P.ai[key].map(tier) }));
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
      location.href = '/ja/login/?next=' + encodeURIComponent(location.pathname);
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
        location.href = r.data.pay_url || ('/ja/order-status/?no=' + encodeURIComponent(r.data.no));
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
        location.href = r.data.pay_url || ('/ja/orders/?no=' + encodeURIComponent(r.data.no));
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
      // aiClaude / gClaude and so on: the tiers and the ban protection of each provider on sale
      ...Object.fromEntries(aiData.flatMap((p, n) => [[AI_PROPS[p.key][0], aiList(n)], [AI_PROPS[p.key][1], guardOf(n)]])),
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

MacyunRT.mount(Component, {"start": "Mac Studio", "stock": "in", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"メインナビゲーション\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ja/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"メニュー\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ja/mac-mini/\">Mac mini</a>\n<a href=\"/ja/mac-studio/\">Mac Studio</a>\n<a href=\"/ja/hosting/\">ハウジング</a>\n<a href=\"/ja/cards/\">Claude 開通代行<span class=\"gn-new\">新登場</span></a>\n<a href=\"/ja/partners/\">パートナー</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ja/account/\">マイデバイス</a>\n<a class=\"gn-login\" href=\"/ja/login/\">ログイン</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"アカウントメニュー\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ja/account/?tab=overview\">アカウントの概要</a>\n<a href=\"/ja/account/?tab=devices\">マイデバイス</a>\n<a href=\"/ja/account/?tab=orders\">ご注文履歴</a>\n<a href=\"/ja/account/?tab=orders#cards\">プラン・ギフトカードのご注文</a>\n<a href=\"/ja/account/?tab=balance\">残高</a>\n<a href=\"/ja/account/?tab=tickets\">チケット</a>\n<a href=\"/ja/account/?tab=settings\">アカウント設定</a>\n<button type=\"button\" class=\"gn-out\">ログアウト</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#configure/mac-studio/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Telegram でサポートに問い合わせる\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>サポート</span></a>\n\n<header class=\"cfg-config-header cfg-shell cfg-price\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">カスタマイズ</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 56px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{sum.product}}をレンタル</h1>\n</header>\n\n<div class=\"cfg-topbar\">\n<div class=\"cfg-topbar-inner cfg-shell\">\n<p class=\"cfg-topbar-model\">{{sum.product}}</p>\n<div class=\"cfg-topbar-price\">\n<p>{{sum.monthly}}<span> /月</span></p>\n<p class=\"cfg-topbar-note\">現在の構成の月額（電気代・ネットワーク込み）</p>\n</div>\n</div>\n</div>\n\n<section class=\"cfg-layout cfg-shell\">\n<section class=\"cfg-gallery\" data-configurator-gallery data-gallery-model=\"{{sum.product}}\" aria-label=\"製品ギャラリー\">\n<div class=\"cfg-gallery-media\"><div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"front\"><img src=\"/assets/gallery/mini-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/mini-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/mini-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 上面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"setup\" hidden><img src=\"/assets/gallery/mini-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · ディスプレイとの組み合わせ\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"front\"><img src=\"/assets/gallery/studio-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 正面\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/studio-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 背面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/studio-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 上面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"bottom\" hidden><img src=\"/assets/gallery/studio-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 底面\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"claude\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Claude</p><img src=\"/assets/gallery/ai-claude.jpg\" width=\"1600\" height=\"1025\" alt=\"Claude\" loading=\"lazy\" decoding=\"async\"></div></div>\n<div class=\"cfg-gallery-controls\">\n<button type=\"button\" data-gallery-toggle data-gallery-play=\"スライドショーを再生\" data-gallery-pause=\"スライドショーを一時停止\" aria-label=\"スライドショーを一時停止\"></button>\n<button type=\"button\" data-gallery-step=\"-1\" aria-label=\"前の画像\" disabled><span aria-hidden=\"true\">‹</span></button>\n<div class=\"cfg-gallery-dots\" data-gallery-dots></div>\n<button type=\"button\" data-gallery-step=\"1\" aria-label=\"次の画像\"><span aria-hidden=\"true\">›</span></button>\n</div>\n<p class=\"cfg-gallery-status\" data-gallery-status aria-live=\"polite\"></p>\n</section>\n<div class=\"cfg-options\">\n<section aria-labelledby=\"g-prod\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-prod\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>モデル</span> <span style=\"color: #86868b\">どのモデルをレンタルしますか？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{products}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-chip\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-chip\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>チップ</span> <span style=\"color: #86868b\">必要な性能に合わせて選べます</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{chips}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<sc-if value=\"{{hasVariants}}\" hint-placeholder-val=\"{{ false }}\">\n<section aria-labelledby=\"g-core\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-core\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>プロセッサ</span> <span style=\"color: #86868b\">コア数はどのくらい必要ですか？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{variants}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</sc-if>\n\n<section aria-labelledby=\"g-mem\" data-gallery-section=\"hardware\" data-gallery-view=\"top\">\n<h2 id=\"g-mem\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>メモリ</span> <span style=\"color: #86868b\">ユニファイドメモリはどのくらい必要ですか？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{mems}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" disabled=\"{{o.off}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ssd\" data-gallery-section=\"hardware\" data-gallery-view=\"rear\">\n<h2 id=\"g-ssd\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>ストレージ</span> <span style=\"color: #86868b\">SSDストレージはどのくらい必要ですか？</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{ssds}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ai\" data-gallery-section=\"ai\" data-gallery-view=\"claude\">\n<h2 id=\"g-ai\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>AIサブスクリプション</span> <span style=\"color: #86868b\">一緒に開通しますか？</span></h2>\n<p style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73\">任意です。サブスクリプションは当社がお客様のマシン上で直接開通します。プランを選ぶと、アカウント停止補償も追加できます。</p>\n<section aria-labelledby=\"g-ai-claude\" data-gallery-section=\"ai\" data-gallery-view=\"claude\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-claude\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Claude <span style=\"font-weight: 400; color: #6e6e73\">Anthropic</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiClaude}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gClaude.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gClaude.on}}\" onClick=\"{{gClaude.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gClaude.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gClaude.box}}; background: {{gClaude.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gClaude.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gClaude.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gClaude.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gClaude.price}}</span>\n</button>\n</sc-if>\n</section>\n</section>\n\n<section aria-labelledby=\"g-term\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-term\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>契約期間</span> <span style=\"color: #86868b\">長く借りるほど、月額がお得に</span></h2>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{terms}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 96px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n</section>\n\n<div class=\"cfg-shell cfg-benefits-wrap\"><ul class=\"cfg-benefits\" style=\"padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; font-size: 12px; line-height: 1.33; line-height: 1.4; color: #6e6e73\">\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">専用の物理マシン</span>プノンペンのデータセンターに設置</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M3 11.5 12 4l9 7.5\"/><path d=\"M5.5 10v9.5h13V10\"/><path d=\"M9 15.2a4.3 4.3 0 0 1 6 0M10.6 17.2a2 2 0 0 1 2.8 0\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">専用回線と固定IP</span>電気代・ネットワーク込み</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">自動開通</span><span style=\"color: {{stockInk}}\">{{stockText}}</span></span></li>\n</ul></div>\n\n<section id=\"summary\" aria-labelledby=\"sum-h\" style=\"background: #f5f5f7; padding: 88px 0 104px\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<h2 id=\"sum-h\" style=\"font-size: clamp(32px, 4.2vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">あなたの{{sum.product}}、構成が決まりました</h2>\n<p style=\"margin-top: 14px; max-width: 760px; font-size: 21px; line-height: 1.38; color: #6e6e73; text-wrap: pretty\">{{sum.line}}</p>\n<div style=\"margin-top: 52px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px\">\n<section aria-labelledby=\"g-contact\">\n<h3 id=\"g-contact\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>ご連絡先</span> <span style=\"color: #6e6e73\">ご連絡はどちらにお送りしますか？</span></h3>\n<div style=\"margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px\">\n<sc-if value=\"{{memberMode}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245\">{{notify}}</p></sc-if>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"gmail\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"gmail\">メールアドレス</label>\n</div></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"im\" type=\"text\" placeholder=\"すぐにご連絡できる連絡先\">\n<label for=\"im\">WeChat IDまたはTelegram</label>\n</div>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"flex: 1 1 100%; margin-top: -4px; font-size: 14px; line-height: 1.43; color: #424245\">アカウントがなくてもご購入いただけます。お支払い後、このメールアドレスにご案内をお送りします。このアドレスで会員登録（アカウントをお持ちの方はログイン）すると、「マイデバイス」で接続情報をご確認いただけます。</p></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 100%\">\n<textarea id=\"memo\" rows=\"3\" placeholder=\"例：あらかじめ入れておきたいソフトウェア、macOSのバージョンの指定など\"></textarea>\n<label for=\"memo\">備考 <span>（任意）</span></label>\n</div>\n</div>\n</section>\n<section aria-labelledby=\"g-pay\">\n<h3 id=\"g-pay\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>お支払い方法</span> <span style=\"color: #6e6e73\">ふだんお使いの方法をお選びください</span></h3>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{pays}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n<aside class=\"config-summary\" aria-labelledby=\"sum-card\" style=\"flex: 1 1 400px; min-width: 0; background: #fff; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h3 id=\"sum-card\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">ご注文内容</h3>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">モデル</dt><dd style=\"text-align: right\">{{sum.product}} · {{sum.chip}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">プロセッサ</dt><dd style=\"text-align: right\">{{sum.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">メモリ</dt><dd style=\"text-align: right\">{{sum.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">ストレージ</dt><dd style=\"text-align: right\">{{sum.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">設置場所とネットワーク</dt><dd style=\"text-align: right\">カンボジア・プノンペン · 専用の1Gbps回線 · 固定IP</dd></div>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AIサブスクリプション</dt><dd style=\"text-align: right\">{{sum.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">契約期間</dt><dd style=\"text-align: right\">{{sum.term}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">開通</dt><dd style=\"text-align: right; color: {{stockInk}}\">{{sum.delivery}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed; border-top-color: #d2d2d7; margin-top: 8px\"><dt style=\"flex: none; color: #6e6e73\">マシンの月額 × 月数</dt><dd style=\"text-align: right\">{{sum.machine}} × {{sum.months}}</dd></div>\n<sc-if value=\"{{sum.hasSave}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">長期割引</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.save}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AIサブスクリプション × 月数</dt><dd style=\"text-align: right\">{{sum.aiMonthly}} × {{sum.months}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">お支払い合計</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{sum.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{sum.payLine}}</p>\n<div style=\"margin-top: 24px; padding-top: 20px; border-top: 1px solid #e8e8ed\">\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"promo\" type=\"text\" autocomplete=\"off\" autocapitalize=\"characters\" spellcheck=\"false\" style=\"text-transform: uppercase; letter-spacing: 0.02em\" placeholder=\" \">\n<label for=\"promo\">割引コード <span>（任意）</span></label>\n<span class=\"ff-size\" aria-hidden=\"true\">割引コード <span>（任意）</span></span>\n</div>\n<button type=\"button\" onClick=\"{{applyPromo}}\">{{promoBtn}}</button>\n</div>\n<sc-if value=\"{{promoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #1d7a36\">{{promoApplied}} <button type=\"button\" onClick=\"{{removePromo}}\" style=\"min-height: 32px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 12px\">{{promoRemove}}</button></p>\n</sc-if>\n<sc-if value=\"{{hasPromoNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #b3261e\">{{promoNote}}</p>\n</sc-if>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #6e6e73\">割引コードはマシンのレンタル料金にのみ適用され、AIサブスクリプションとアカウント停止補償には適用されません。</p>\n</div>\n<div style=\"margin-top: 24px; display: flex; align-items: flex-start; gap: 10px\">\n<input id=\"agree\" type=\"checkbox\" onClick=\"{{agreed}}\" style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"agree\" style=\"font-size: 12px; line-height: 1.67; color: #424245\"><a href=\"/ja/legal/terms/\">利用規約</a>、<a href=\"/ja/legal/refund/\">返金ポリシー</a>、<a href=\"/ja/legal/privacy/\">プライバシーポリシー</a>を読み、同意します。</label>\n</div>\n<sc-if value=\"{{sample}}\" hint-placeholder-val=\"{{ true }}\">\n<a class=\"btn lg\" href=\"/ja/orders/\" style=\"margin-top: 20px\">注文を確定して支払う</a>\n</sc-if>\n<sc-if value=\"{{live}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" class=\"btn lg\" onClick=\"{{submit}}\" disabled=\"{{submitDisabled}}\" style=\"margin-top: 20px\">{{submitText}}</button>\n<sc-if value=\"{{paymentNotice}}\"><p role=\"status\" style=\"margin-top: 12px\">{{paymentNotice}}</p></sc-if>\n<sc-if value=\"{{retryOptions}}\"><button type=\"button\" class=\"btn2\" style=\"margin-top: 12px\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p>\n</sc-if>\n<p style=\"margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73\">在庫のある構成はお支払い後に自動で開通し、接続情報がすぐに「マイデバイス」に表示されます。在庫のない構成はご予約となり、72時間以内に開通して、完了しだいメールでお知らせします。</p>\n<p style=\"margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; font-size: 12px; line-height: 1.5; color: #6e6e73\">アカウントをお持ちの方は<a href=\"/ja/login/\">ログイン</a>してからご注文いただくと、残高でもお支払いいただけます。アカウントがなくてもそのままご購入いただけます。先に<a href=\"/ja/register/\">会員登録</a>することもできます。</p>\n</aside>\n</div>\n</div>\n</section>\n\n<div class=\"bb\" role=\"region\" aria-label=\"ご注文内容\">\n<div class=\"bb-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<p class=\"bb-cfg\">{{sum.short}}</p>\n<div class=\"bb-buy\">\n<p class=\"bb-price\">{{sum.monthly}}<span> /月</span></p>\n<a class=\"btn\" href=\"#summary\">続ける</a>\n</div>\n</div>\n</div>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<p style=\"padding-bottom: 16px\">選択できる構成と月額は、このページの表示が基準です。AIサブスクリプションは各社の公式サービスが提供するもので、ご利用には各社の利用規約が適用されます。</p>\n<ol aria-label=\"パンくずリスト\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ja/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/ja/mac-studio/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">Mac Studio</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">カスタマイズ</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">レンタル</p><a href=\"/ja/mac-mini/\">Mac mini</a><a href=\"/ja/mac-studio/\">Mac Studio</a><a href=\"/ja/configure/mac-mini/\">カスタマイズ</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">ハウジング</p><a href=\"/ja/hosting/\">ハウジング</a><a href=\"/ja/hosting/apply/\">ハウジングを申し込む</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">プラン・ギフトカード</p><a href=\"/ja/cards/\">すべての商品</a><a href=\"/ja/account/?tab=orders#cards\">ご注文履歴</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">アカウント</p><a href=\"/ja/account/\">マイデバイス</a><a href=\"/ja/login/\">ログイン</a><a href=\"/ja/register/\">新規登録</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">サポート</p><a href=\"/ja/support/\">サポート</a><a href=\"/ja/support/\">接続ガイド</a><a href=\"/ja/support/\">お問い合わせ</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ja/developers/\">APIドキュメント</a><a href=\"/ja/partners/\">パートナー</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">規約</p><a href=\"/ja/legal/terms/\">利用規約</a><a href=\"/ja/legal/privacy/\">プライバシーポリシー</a><a href=\"/ja/legal/refund/\">返金ポリシー</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">macyunは独立して運営する事業者です。Apple、OpenAI、Anthropic、Google、および本サイトに記載のその他のブランドとの提携関係はなく、各社の承認や後援も受けていません。記載の製品名および商標は各所有者に帰属します。</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#configure/mac-studio/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>日本語 <span class=\"vh\">言語を選択</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();