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
    const L = {"lang": "ko", "money": "US${n}", "sep": ",", "dec": ".", "blurb_mini": "M4, M6, M5 Pro 칩 선택 가능", "blurb_studio": "M5 Max, M5 Ultra 칩 선택 가능", "chip": "{c} 칩", "tier": "{name} · ${usd} 요금제", "tier_full": "{name} · ${usd} 요금제", "term1": "월간 결제", "term3": "분기 결제", "term6": "반기 결제", "term12": "연간 결제", "off": "{p}% 할인", "pay_alipay": "알리페이", "pay_alipay_sub": "QR 코드를 스캔하거나 앱에서 결제", "pay_wechat": "위챗페이", "pay_wechat_sub": "위챗으로 QR 코드를 스캔해 결제", "cpu": "{n}코어 CPU", "gpu": "{n}코어 GPU", "mem": "{n}GB 통합 메모리", "ssd": "{s} SSD 저장 장치", "size_gb": "{n}GB", "size_tb": "{n}TB", "months": "other={n}개월", "delta_plus": "+ {p}/월", "delta_minus": "− {p}/월", "from": "월 {p}부터", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu}부터", "variant": "{cpu}, {gpu}", "needs": "{gpu} 선택 시 가능", "none": "필요 없음", "none_sub": "추가하지 않음", "official": "공식 가격 {p}/월", "term_sub": "{months} · {tag}", "per_month_eq": "월 {p} 수준", "short": "{chip} · {mem} · {ssd}", "line": "{chip}, {cpu}, {gpu}, {mem}, {ssd}. 프놈펜 데이터센터에 설치되며, 전용 가정용 인터넷 회선과 고정 IP가 제공됩니다.", "list_sep": ", ", "term_line": "{label} · {months}", "guard_title": "계정 정지 보상", "guard_sub": "이 기기에서 코딩용으로만 사용할 수 있습니다. 구독 기간에 정지되면 48시간 안에 같은 요금제의 새 계정을 무료로 드립니다.", "guard_name": "{name}(계정 정지 보상 포함)", "stock_in": "재고 있음 · 결제 후 자동 개통", "stock_pre": "예약 주문 · 72시간 안에 개통", "stock_unknown": "재고 있으면 즉시 개통 · 예약은 72시간 안에", "cny": "{n}위안", "pay_cny": "{method}로 {cny} 결제 · 1달러 = {rate}위안", "pay_via": "{method}로 결제", "notify_to": "개통 안내와 청구서는 계정 이메일({email})로 보내 드립니다.", "notify_account": "개통 안내와 청구서는 계정 이메일로 보내 드립니다.", "promo_apply": "적용", "promo_checking": "확인 중…", "promo_applied": "할인 코드 {code} 적용됨", "promo_remove": "삭제", "promo_row": "할인 코드 {code}", "promo_invalid": "유효하지 않은 할인 코드입니다. 확인 후 다시 입력해 주세요.", "promo_expired": "기간이 지난 할인 코드입니다.", "promo_not_started": "아직 사용할 수 없는 할인 코드입니다.", "promo_used_up": "사용 한도에 도달한 할인 코드입니다.", "promo_wrong_model": "선택한 기종에는 사용할 수 없는 할인 코드입니다.", "promo_min_months": "이 할인 코드를 쓰려면 더 긴 임대 기간을 선택해 주세요.", "promo_new_only": "신규 주문에만 쓸 수 있는 할인 코드로, 연장에는 사용할 수 없습니다.", "promo_already_used": "이미 사용한 할인 코드입니다.", "submit": "주문하고 결제하기", "pay_usdt": "암호화폐", "pay_usdt_sub": "USDT로 결제, 네트워크 선택 가능", "pay_balance": "계정 잔액", "pay_balance_sub": "사용 가능 {n}", "pay_usdt_line": "{usd}에 해당하는 USDT로 결제", "pay_balance_line": "계정 잔액에서 {usd} 차감", "member_row": "고객 전용 할인", "member_ai_row": "AI 구독 전용 할인", "err_email_unavailable": "이 이메일로는 회원가입 없이 구매하실 수 없습니다. 다른 이메일을 사용하시거나 로그인한 뒤 주문해 주세요.", "err_guest_unpaid": "이 이메일로 결제하지 않은 주문이 너무 많습니다. 먼저 결제하시거나, 자동으로 취소된 뒤 다시 주문해 주세요.", "err_signed_in": "이미 로그인되어 있습니다. 페이지를 새로고침한 뒤 다시 주문해 주세요.", "tab1": "내 기기", "tab2": "주문 내역", "tab3": "계정 설정", "st_delivered": "전달 완료", "st_unpaid": "결제 대기", "st_cancelled": "취소됨", "pay_none": "미결제", "act_pay": "결제하기", "act_progress": "진행 상황 보기", "act_reorder": "다시 주문", "show": "보기", "hide": "숨기기", "copy": "복사", "copied": "복사됨", "code_get": "인증 코드 받기", "err_generic": "문제가 발생했습니다. 잠시 후 다시 시도해 주세요.", "err_network": "연결하지 못했습니다. 네트워크를 확인한 뒤 다시 시도해 주세요.", "err_bad_request": "입력한 내용에 오류가 있습니다. 확인 후 다시 시도해 주세요.", "err_bad_email": "올바른 이메일 주소를 입력해 주세요.", "err_bad_login": "이메일 또는 비밀번호가 올바르지 않습니다.", "err_disabled": "이용이 정지된 계정입니다. 고객 지원팀에 문의해 주세요.", "err_too_many": "시도 횟수가 너무 많습니다. 몇 분 뒤 다시 시도해 주세요.", "err_code_wrong": "인증 코드가 올바르지 않습니다.", "err_code_expired": "인증 코드가 만료되었습니다. 다시 받아 주세요.", "err_code_format": "이메일로 받은 6자리 인증 코드를 입력해 주세요.", "err_email_taken": "이미 가입된 이메일입니다. 로그인해 주세요.", "err_weak_password": "비밀번호는 8자 이상이며 영문과 숫자를 모두 포함해야 합니다.", "err_pw_mismatch": "비밀번호가 서로 일치하지 않습니다.", "err_bad_password": "현재 비밀번호가 올바르지 않습니다.", "err_agree": "이용약관, 환불 규정, 개인정보 처리방침에 동의해 주세요.", "err_agree_terms": "이용약관과 개인정보 처리방침에 동의해 주세요.", "err_fill": "모든 항목을 입력해 주세요.", "err_login_required": "먼저 로그인해 주세요.", "err_pay_unavailable": "지금은 결제할 수 없습니다. 잠시 후 다시 시도하거나 고객 지원팀에 문의해 주세요.", "err_too_many_unpaid": "결제하지 않은 주문이 너무 많습니다. 먼저 결제하거나 일부 주문을 취소해 주세요.", "err_bad_pay_method": "지금은 이 결제 수단을 사용할 수 없습니다. 다른 수단을 선택해 주세요.", "err_not_unpaid": "이미 결제 대기 상태가 아닌 주문입니다. 페이지를 새로고침해 주세요.", "err_cannot_renew": "지금은 이 기기를 연장할 수 없습니다. 고객 지원팀에 문의해 주세요.", "err_not_found": "해당 정보를 찾을 수 없습니다. 페이지를 새로고침해 주세요.", "submitting": "처리 중…", "loading": "불러오는 중…", "login_title": "로그인", "login_sub": "기기와 주문을 관리하세요.", "sign_in": "로그인", "register": "회원가입", "renew": "연장하기", "reset_title": "비밀번호 재설정", "reset_sub": "이메일로 받은 인증 코드로 새 비밀번호를 설정합니다.", "signing_in": "로그인 중…", "reset_go": "비밀번호 재설정 후 로그인", "code_again": "다시 받기({n}초)", "code_sent_to": "{email} 주소로 인증 코드를 보냈습니다. 10분 동안 유효합니다.", "st_running": "사용 중", "st_preorder": "예약 주문", "st_expired": "만료됨", "st_refunded": "환불됨", "act_view": "보기", "row_ip": "전용 IP 주소", "row_ssh_user": "SSH 사용자 이름", "row_ssh_password": "SSH 비밀번호", "row_ssh": "SSH 명령어", "row_uu_code": "UU Remote 기기 코드", "row_uu_password": "UU Remote 접속 비밀번호", "row_sun_id": "Sunlogin 식별 코드", "row_sun_code": "Sunlogin 인증 코드", "ai_active": "개통 완료", "ai_pending": "개통 중", "pending_note": "결제가 확인되었습니다. 이 구성은 지금 재고가 없어 {time}까지 개통해 드립니다. 개통되면 이곳에 접속 정보가 표시되고 이메일로도 알려 드립니다.", "expired_note": "이용 기간이 {date}에 만료되었습니다. 데이터 보관 기간 안에 연장하면 그대로 다시 이용할 수 있습니다.", "order_line": "주문 번호 {no}", "dates": "{start} 개통 · {end} 만료", "dc_tw": "프놈펜 데이터센터", "renew_close": "닫기", "renew_go": "{total} 결제하기", "renew_note": "현재 만료일부터 {months} 연장됩니다. 기기와 데이터는 그대로 유지됩니다.", "renew_tag": "연장", "pw_saved": "비밀번호를 변경했습니다. 다른 기기에서는 로그아웃되었습니다.", "tab_tickets": "티켓", "new_ticket": "새 티켓", "cancel": "취소", "no_device": "특정 기기와 무관", "no_device_sub": "계정, 결제 또는 기타 문의", "cat_connect": "접속이 안 됨", "cat_network": "네트워크와 속도", "cat_hardware": "하드웨어 또는 시스템 장애", "cat_ai": "AI 구독", "cat_billing": "결제와 연장", "cat_other": "기타", "st_t_open": "처리 중", "st_t_answered": "답변 완료", "st_t_closed": "종료", "ticket_meta": "티켓 {no} · {time} 업데이트", "who_me": "나", "who_staff": "MacYun 고객지원", "colon": ": ", "view_thread": "대화 보기", "hide_thread": "접기", "reply_label": "답장", "reply_hint": "추가 상황이나 고객지원의 질문에 대한 답변", "reply_send": "답장 보내기", "close_ticket": "티켓 종료", "closed_note": "종료된 티켓입니다. 문제가 다시 생기면 아래에 답장해 주세요. 티켓이 다시 열립니다.", "ticket_send": "티켓 보내기", "ticket_sent": "티켓이 접수되었습니다. 답변하면 이메일로 알려 드리며, 이곳에서 언제든 확인할 수 있습니다.", "err_ticket_short": "문제를 조금 더 자세히 적어 주세요.", "err_ticket_cat": "문의 유형을 선택해 주세요.", "err_too_many_tickets": "종료되지 않은 티켓이 너무 많습니다. 해결된 티켓부터 종료해 주세요.", "sample_q1": "오늘 오전부터 SSH 접속이 느리고, 다운로드 속도가 평소의 절반 정도밖에 나오지 않습니다.", "sample_a1": "원인을 확인했습니다. 오늘 오전 데이터센터 상위 회선에 일시적인 혼잡이 있었고, 지금은 정상으로 돌아왔습니다. 번거로우시겠지만 다시 한번 확인해 주세요. 여전히 느리면 이 티켓에 바로 답장해 주세요.", "sample_q2": "Claude Max에 로그인하면 계정 인증이 필요하다고 나옵니다. 처리해 주실 수 있나요?", "sample_a2": "고객님 기기에서 인증을 다시 완료했고, 이제 정상적으로 사용할 수 있습니다. 이 티켓은 일단 종료하겠습니다. 문제가 있으면 언제든 답장해 주세요.", "tab_balance": "잔액", "tab_api": "API", "w_note_plain": "주문하거나 연장할 때 ‘계정 잔액’을 고르면 여기에서 차감됩니다.", "w_note_credit": "잔액이 부족하면 후불 한도로 먼저 개통할 수 있습니다. 미납 금액은 {days}일 안에 충전해 정산해야 합니다.", "w_debt": "현재 미납 금액은 {amount}입니다. {date}까지 충전해 주세요.", "w_overdue": "미납 금액 {amount}의 정산 기한({date})이 지났습니다. 정산하기 전까지 새 기기 개통과 연장을 할 수 없으며, 사용 중인 기기는 그대로 쓸 수 있습니다.", "w_topup": "결제하러 가기", "w_topup_go": "{amount} 결제하기", "w_note_alipay": "알리페이는 1달러 = {rate}위안으로 환산해 결제합니다.", "w_note_usdt": "미국 달러 금액만큼 USDT로 결제하며, 결제 페이지에서 네트워크를 고를 수 있습니다.", "w_custom": "다른 금액", "w_paid": "충전이 완료되어 잔액이 업데이트되었습니다.", "w_waiting": "결제를 확인하고 있습니다. 입금되면 잔액이 자동으로 업데이트되니 이 페이지를 닫아도 됩니다.", "w_dev": "결제 시뮬레이션(개발 모드)", "k_topup": "충전", "k_charge": "차감", "k_refund": "환불", "k_adjust": "조정", "t_order": "주문 {no}", "more": "이전 내역 더 보기", "sample_adjust": "네트워크 장애 보상", "sample_key": "CI 빌드 서버", "api_apply": "신청하기", "api_rejected": "지난 신청은 승인되지 않았습니다. 내용을 보완해 다시 신청할 수 있습니다.", "api_review_note": "검토 의견: {note}", "vol_0": "1~5대", "vol_1": "6~20대", "vol_2": "21~100대", "vol_3": "100대 이상", "scope_read": "읽기 전용", "scope_read_sub": "계정, 구성, 주문, 기기 조회(기기 비밀번호는 볼 수 없음)", "scope_trade": "거래용", "scope_trade_sub": "주문, 연장, 접속 정보 확인까지 가능", "key_meta": "{created} 발급 · {used}", "key_used": "최근 사용 {time}, {ip}", "key_unused": "아직 사용하지 않음", "key_ips": "IP 허용 목록: {ips}", "key_any_ip": "IP 제한 없음", "key_create": "API 키 발급", "key_revoke": "폐기", "key_revoke_confirm": "폐기하면 이 키를 쓰는 프로그램은 즉시 호출할 수 없게 됩니다. 폐기할까요?", "key_done": "저장했습니다", "keys_left": "{n}개 더 발급 가능", "err_bad_amount": "10에서 10,000 사이의 정수로 금액(미국 달러)을 입력하세요.", "err_insufficient_funds": "잔액과 사용 가능 한도로는 이 주문을 결제할 수 없습니다. 충전하거나 다른 결제 수단을 고르세요.", "err_account_overdue": "미납 기한이 지났습니다. 충전해 정산하면 다시 개통하거나 연장할 수 있습니다.", "err_use_case_short": "사용 목적을 조금 더 구체적으로 적어 주세요(20자 이상).", "err_already_applied": "이미 신청하셨습니다. 검토 결과를 기다려 주세요.", "err_api_closed": "지금은 새 API 사용 신청을 받지 않습니다.", "err_api_suspended": "API 사용이 정지되었습니다. 고객지원에 문의해 주세요.", "err_api_not_approved": "API 사용이 아직 승인되지 않았습니다.", "err_too_many_keys": "유효한 API 키가 최대 개수에 이르렀습니다. 쓰지 않는 키를 먼저 폐기하세요.", "err_key_name": "API 키 이름을 입력하세요.", "err_bad_ip": "IP 허용 목록에 알 수 없는 주소가 있습니다. 형식을 확인하세요.", "autorenew_on": "자동 연장 켜기", "autorenew_off": "자동 연장 끄기", "autorenew_note": "자동 연장이 켜져 있습니다: 종료 2일 전에 잔액에서 1개월을 연장합니다. 잔액이 부족하면 이메일로 알려 드립니다.", "self_title": "유지 관리", "self_reboot": "재시작", "self_reset": "초기화", "self_reset_close": "초기화 취소", "self_idle": "Mac이 멈추거나 접속되지 않으면 여기서 직접 재시작할 수 있습니다.", "self_reboot_running": "재시작 중입니다. 약 2분 뒤 다시 접속할 수 있습니다.", "self_reset_running": "초기화 중입니다. 약 10분 걸립니다. 완료되면 접속 비밀번호가 바뀌고 이메일로 알려 드립니다.", "self_done_reboot": "{time}에 재시작했습니다.", "self_done_reset": "{time}에 초기화했습니다. 접속 비밀번호가 새로 바뀌었습니다.", "self_failed": "{time}에 요청하신 작업이 완료되지 않았습니다. 담당자에게 알림이 갔으며 곧 처리하겠습니다.", "self_offline": "이 Mac에 지금 연결할 수 없으며 담당자에게 알림이 갔습니다. 복구되면 중단된 시간만큼 이용 기간이 자동으로 늘어납니다.", "self_unavailable": "이 Mac은 아직 직접 재시작·초기화를 지원하지 않습니다. 필요하시면 티켓을 남겨 주세요.", "self_old": "관리 프로그램을 업데이트하는 중입니다. 몇 분 뒤 다시 시도해 주세요.", "reset_warn": "초기화하면 이 Mac의 사용자 계정과 그 안의 모든 파일, 앱 설정이 삭제되고 새 계정으로 바뀝니다. 로그인 비밀번호와 원격 접속 비밀번호도 바뀝니다. 되돌릴 수 없으니 필요한 파일은 먼저 백업해 주세요. macOS와 기본 설치된 앱은 그대로 남습니다.", "reset_erase": "모두 삭제하고 초기화", "reboot_confirm": "지금 이 Mac을 재시작할까요? 실행 중인 프로그램은 종료됩니다.", "comp_line": "{time}: 약 {minutes}분 동안 접속이 끊겨 이용 기간을 {hours}시간 연장했습니다.", "comp_manual": "{time}: 이용 기간을 {hours}시간 연장했습니다.", "receipt": "영수증", "bill_saved": "저장했습니다. 앞으로 발행되는 영수증에 반영됩니다.", "err_captcha_failed": "보안 확인을 통과하지 못했습니다. 다시 시도해 주세요.", "err_machine_offline": "지금 이 Mac에 연결할 수 없어 작업할 수 없습니다. 담당자에게 알림이 갔습니다.", "err_job_running": "이전 재시작이나 초기화가 아직 끝나지 않았습니다. 잠시 기다려 주세요.", "err_locked": "이용 기간이 끝났습니다. 먼저 연장해 주세요.", "err_inactive": "이 기기는 현재 이용 중이 아닙니다.", "err_no_agent": "이 Mac은 직접 작업을 지원하지 않습니다. 티켓을 남겨 주세요.", "err_agent_old": "관리 프로그램을 업데이트하는 중입니다. 몇 분 뒤 다시 시도해 주세요.", "err_webhook_https_only": "Webhook URL은 https://로 시작해야 합니다.", "err_webhook_bad_url": "이 URL은 Webhook으로 사용할 수 없습니다.", "err_webhook_private_address": "Webhook URL은 공인 주소여야 하며, 사설 또는 로컬 주소는 사용할 수 없습니다.", "err_webhook_unresolvable": "이 호스트 이름을 찾을 수 없습니다. URL을 확인해 주세요.", "err_webhook_limit": "엔드포인트는 최대 5개까지입니다. 먼저 하나를 삭제해 주세요.", "wh_all": "모든 이벤트", "wh_all_sub": "나중에 추가되는 이벤트도 포함", "wh_add": "추가", "wh_test": "테스트 전송", "wh_delete": "삭제", "wh_enable": "다시 켜기", "wh_last_ok": "마지막 전송: {time}", "wh_never": "아직 전송된 적이 없습니다", "wh_fail": "최근 오류: {error}", "wh_off": "꺼짐: {why}", "wh_left": "{n}개 더 추가할 수 있습니다", "wh_test_sent": "테스트 이벤트를 보냈습니다. 몇 초 안에 도착합니다.", "wh_delete_confirm": "이 엔드포인트를 삭제할까요? 이후 이벤트는 더 이상 보내지 않습니다.", "wh_secret_title": "서명 시크릿", "wh_secret_note": "전체 값은 지금 한 번만 표시되니 바로 복사해 두세요. 모든 요청의 Macyun-Signature 헤더를 확인할 때 사용합니다.", "ev_order_paid": "주문 결제 완료", "ev_device_ready": "기기 개통 완료", "ev_device_renewed": "연장 완료", "ev_device_expiring": "종료 임박(7·3·1일 전)", "ev_device_expired": "기간 종료", "ev_device_released": "기기 회수", "ev_device_compensated": "장애 보상", "ev_device_reset": "초기화 완료", "ev_order_refunded": "주문 환불", "otp_note": "이 계정은 2단계 인증을 사용합니다. 인증 앱에 표시된 6자리 코드를 입력하세요. 휴대폰이 없다면 복구 코드 중 하나를 입력해도 됩니다.", "err_otp_required": "2단계 인증 코드를 입력하세요.", "err_bad_otp": "코드가 올바르지 않거나 이미 사용되었습니다. 인증 앱에 새로 표시된 6자리 코드나 아직 사용하지 않은 복구 코드를 입력하세요.", "skip_content": "본문으로 건너뛰기", "code_example": "코드 예제", "script_unavailable": "이 기능에는 JavaScript가 필요합니다. 페이지를 새로고침하거나 지원팀에 문의하세요.", "retry": "다시 시도", "status_unavailable": "최신 상태를 일시적으로 확인할 수 없습니다.", "checking_payment": "결제를 확인 중입니다. 이미 결제했다면 잠시 후 다시 확인하세요.", "confirm_payment": "지금 결제할 금액을 확인해 주세요: {amount}.", "price_changed": "견적이 변경되었습니다. 다시 제출하여 최신 금액을 확인해 주세요.", "billing_duplicate_unknown": "처리 결과를 확인할 수 없습니다. 같은 작업을 다시 시도하거나 주문 내역과 잔액을 확인하세요."};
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
      location.href = '/ko/login/?next=' + encodeURIComponent(location.pathname);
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
        location.href = r.data.pay_url || ('/ko/order-status/?no=' + encodeURIComponent(r.data.no));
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
        location.href = r.data.pay_url || ('/ko/orders/?no=' + encodeURIComponent(r.data.no));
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

MacyunRT.mount(Component, {"start": "Mac Studio", "stock": "in", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"주 메뉴\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ko/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"메뉴\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ko/mac-mini/\">Mac mini</a>\n<a href=\"/ko/mac-studio/\">Mac Studio</a>\n<a href=\"/ko/hosting/\">코로케이션</a>\n<a href=\"/ko/cards/\">Claude 개통 대행<span class=\"gn-new\">신규</span></a>\n<a href=\"/ko/partners/\">파트너</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ko/account/\">내 기기</a>\n<a class=\"gn-login\" href=\"/ko/login/\">로그인</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"계정 메뉴\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ko/account/?tab=overview\">계정 개요</a>\n<a href=\"/ko/account/?tab=devices\">내 기기</a>\n<a href=\"/ko/account/?tab=orders\">주문 내역</a>\n<a href=\"/ko/account/?tab=orders#cards\">구독·기프트 카드 주문</a>\n<a href=\"/ko/account/?tab=balance\">잔액</a>\n<a href=\"/ko/account/?tab=tickets\">티켓</a>\n<a href=\"/ko/account/?tab=settings\">계정 설정</a>\n<button type=\"button\" class=\"gn-out\">로그아웃</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#configure/mac-studio/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>한국어 <span class=\"vh\">언어 선택</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"텔레그램으로 고객센터에 문의하기\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>고객센터</span></a>\n\n<header class=\"cfg-config-header cfg-shell cfg-price\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">맞춤 구성</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 56px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{sum.product}} 임대하기</h1>\n</header>\n\n<div class=\"cfg-topbar\">\n<div class=\"cfg-topbar-inner cfg-shell\">\n<p class=\"cfg-topbar-model\">{{sum.product}}</p>\n<div class=\"cfg-topbar-price\">\n<p>{{sum.monthly}}<span> /월</span></p>\n<p class=\"cfg-topbar-note\">현재 구성의 월 요금, 전기 요금·네트워크 포함</p>\n</div>\n</div>\n</div>\n\n<section class=\"cfg-layout cfg-shell\">\n<section class=\"cfg-gallery\" data-configurator-gallery data-gallery-model=\"{{sum.product}}\" aria-label=\"제품 갤러리\">\n<div class=\"cfg-gallery-media\"><div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"front\"><img src=\"/assets/gallery/mini-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 정면\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/mini-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 후면\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/mini-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 윗면\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac mini\" data-gallery-view=\"setup\" hidden><img src=\"/assets/gallery/mini-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac mini · 디스플레이와 함께\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"front\"><img src=\"/assets/gallery/studio-front.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 정면\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"rear\" hidden><img src=\"/assets/gallery/studio-rear.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 후면\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"top\" hidden><img src=\"/assets/gallery/studio-top.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 윗면\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"hardware\" data-gallery-for=\"Mac Studio\" data-gallery-view=\"bottom\" hidden><img src=\"/assets/gallery/studio-angle.jpg\" width=\"1600\" height=\"1025\" alt=\"Mac Studio · 아랫면\" loading=\"lazy\" decoding=\"async\"></div>\n<div class=\"cfg-gallery-slide\" data-gallery-slide=\"ai\" data-gallery-view=\"claude\" hidden><p class=\"cfg-gallery-caption\" aria-hidden=\"true\">Claude</p><img src=\"/assets/gallery/ai-claude.jpg\" width=\"1600\" height=\"1025\" alt=\"Claude\" loading=\"lazy\" decoding=\"async\"></div></div>\n<div class=\"cfg-gallery-controls\">\n<button type=\"button\" data-gallery-toggle data-gallery-play=\"슬라이드 쇼 재생\" data-gallery-pause=\"슬라이드 쇼 일시 정지\" aria-label=\"슬라이드 쇼 일시 정지\"></button>\n<button type=\"button\" data-gallery-step=\"-1\" aria-label=\"이전 이미지\" disabled><span aria-hidden=\"true\">‹</span></button>\n<div class=\"cfg-gallery-dots\" data-gallery-dots></div>\n<button type=\"button\" data-gallery-step=\"1\" aria-label=\"다음 이미지\"><span aria-hidden=\"true\">›</span></button>\n</div>\n<p class=\"cfg-gallery-status\" data-gallery-status aria-live=\"polite\"></p>\n</section>\n<div class=\"cfg-options\">\n<section aria-labelledby=\"g-prod\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-prod\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>모델</span> <span style=\"color: #86868b\">어떤 모델을 임대하시겠어요?</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{products}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-chip\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-chip\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>칩</span> <span style=\"color: #86868b\">필요한 성능에 맞게 고르세요</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{chips}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<sc-if value=\"{{hasVariants}}\" hint-placeholder-val=\"{{ false }}\">\n<section aria-labelledby=\"g-core\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-core\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>프로세서</span> <span style=\"color: #86868b\">코어가 얼마나 필요하세요?</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{variants}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 76px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</sc-if>\n\n<section aria-labelledby=\"g-mem\" data-gallery-section=\"hardware\" data-gallery-view=\"top\">\n<h2 id=\"g-mem\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>메모리</span> <span style=\"color: #86868b\">통합 메모리가 얼마나 필요하세요?</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{mems}}\" as=\"o\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" disabled=\"{{o.off}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ssd\" data-gallery-section=\"hardware\" data-gallery-view=\"rear\">\n<h2 id=\"g-ssd\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>저장 장치</span> <span style=\"color: #86868b\">SSD 저장 장치가 얼마나 필요하세요?</span></h2>\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 12px\">\n<sc-for list=\"{{ssds}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"width: 100%; min-height: 64px; padding: 14px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: {{o.ink}}\">\n<span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span><sc-if value=\"{{o.hasSub}}\" hint-placeholder-val=\"{{ true }}\"><span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span></sc-if></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n\n<section aria-labelledby=\"g-ai\" data-gallery-section=\"ai\" data-gallery-view=\"claude\">\n<h2 id=\"g-ai\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>AI 구독</span> <span style=\"color: #86868b\">함께 개통하시겠어요?</span></h2>\n<p style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #6e6e73\">선택 사항입니다. 구독은 저희가 고객님의 기기에서 직접 개통하며, 요금제를 고르면 계정 정지 보상도 추가할 수 있습니다.</p>\n<section aria-labelledby=\"g-ai-claude\" data-gallery-section=\"ai\" data-gallery-view=\"claude\" style=\"margin-top: 22px\">\n<h3 id=\"g-ai-claude\" style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Claude <span style=\"font-weight: 400; color: #6e6e73\">Anthropic</span></h3>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{aiClaude}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n<sc-if value=\"{{gClaude.show}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" aria-pressed=\"{{gClaude.on}}\" onClick=\"{{gClaude.pick}}\" style=\"margin-top: 12px; width: 100%; min-height: 64px; padding: 12px 16px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{gClaude.ring}}; display: flex; align-items: center; justify-content: space-between; gap: 16px; text-align: left; color: #1d1d1f\">\n<span style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span aria-hidden=\"true\" style=\"flex: none; width: 20px; height: 20px; border-radius: 6px; box-shadow: {{gClaude.box}}; background: {{gClaude.fill}}; color: #fff; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; line-height: 1\">{{gClaude.mark}}</span><span style=\"display: flex; flex-direction: column; gap: 3px; min-width: 0\"><span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{gClaude.title}}</span><span style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{gClaude.sub}}</span></span></span>\n<span style=\"flex: none; font-size: 12px; line-height: 1.33; white-space: nowrap; font-variant-numeric: tabular-nums\">{{gClaude.price}}</span>\n</button>\n</sc-if>\n</section>\n</section>\n\n<section aria-labelledby=\"g-term\" data-gallery-section=\"hardware\" data-gallery-view=\"front\">\n<h2 id=\"g-term\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>임대 기간</span> <span style=\"color: #86868b\">오래 임대할수록 월 요금이 낮아집니다</span></h2>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{terms}}\" as=\"o\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 96px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n</section>\n\n<div class=\"cfg-shell cfg-benefits-wrap\"><ul class=\"cfg-benefits\" style=\"padding-top: 26px; border-top: 1px solid #d2d2d7; list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; text-align: center; font-size: 12px; line-height: 1.33; line-height: 1.4; color: #6e6e73\">\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">단독 사용 물리 서버</span>프놈펜 데이터센터에 설치</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M3 11.5 12 4l9 7.5\"/><path d=\"M5.5 10v9.5h13V10\"/><path d=\"M9 15.2a4.3 4.3 0 0 1 6 0M10.6 17.2a2 2 0 0 1 2.8 0\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">전용 회선, 고정 IP</span>전기 요금·네트워크 포함</span></li>\n<li style=\"display: flex; flex-direction: column; align-items: center; gap: 10px\"><svg aria-hidden=\"true\" width=\"26\" height=\"26\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.3\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/></svg><span><span style=\"display: block; font-weight: 600; color: #1d1d1f\">자동 개통</span><span style=\"color: {{stockInk}}\">{{stockText}}</span></span></li>\n</ul></div>\n\n<section id=\"summary\" aria-labelledby=\"sum-h\" style=\"background: #f5f5f7; padding: 88px 0 104px\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<h2 id=\"sum-h\" style=\"font-size: clamp(32px, 4.2vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">나만의 {{sum.product}}, 구성이 끝났습니다</h2>\n<p style=\"margin-top: 14px; max-width: 760px; font-size: 21px; line-height: 1.38; color: #6e6e73; text-wrap: pretty\">{{sum.line}}</p>\n<div style=\"margin-top: 52px; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 40px 64px\">\n<div style=\"flex: 999 1 440px; min-width: 0; display: flex; flex-direction: column; gap: 52px\">\n<section aria-labelledby=\"g-contact\">\n<h3 id=\"g-contact\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>연락처</span> <span style=\"color: #6e6e73\">연락은 어디로 드릴까요?</span></h3>\n<div style=\"margin-top: 18px; display: flex; flex-wrap: wrap; gap: 16px\">\n<sc-if value=\"{{memberMode}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"flex: 1 1 100%; font-size: 14px; line-height: 1.43; color: #424245\">{{notify}}</p></sc-if>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"gmail\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"gmail\">이메일</label>\n</div></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 220px\">\n<input id=\"im\" type=\"text\" placeholder=\"빠르게 연락드릴 수 있는 연락처\">\n<label for=\"im\">WeChat ID 또는 Telegram</label>\n</div>\n<sc-if value=\"{{guestMode}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"flex: 1 1 100%; margin-top: -4px; font-size: 14px; line-height: 1.43; color: #424245\">회원가입 없이도 구매하실 수 있습니다. 결제가 끝나면 이 이메일로 안내해 드립니다. 이 이메일로 가입(계정이 있으면 로그인)하시면 ‘내 기기’에서 접속 정보를 확인하실 수 있습니다.</p></sc-if>\n<div class=\"ff\" style=\"flex: 1 1 100%\">\n<textarea id=\"memo\" rows=\"3\" placeholder=\"예: 미리 설치해 두었으면 하는 소프트웨어, 원하는 macOS 버전\"></textarea>\n<label for=\"memo\">요청 사항 <span>(선택)</span></label>\n</div>\n</div>\n</section>\n<section aria-labelledby=\"g-pay\">\n<h3 id=\"g-pay\" style=\"font-size: 24px; font-weight: 600; line-height: 1.2\"><span data-heading-label>결제 수단</span> <span style=\"color: #6e6e73\">자주 쓰는 수단을 고르세요</span></h3>\n<div style=\"margin-top: 18px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px\">\n<sc-for list=\"{{pays}}\" as=\"o\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{o.on}}\" onClick=\"{{o.pick}}\" style=\"min-height: 76px; padding: 12px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{o.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 3px; text-align: left; color: {{o.ink}}\">\n<span style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">{{o.title}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; color: {{o.subInk}}\">{{o.sub}}</span>\n<span style=\"font-size: 12px; line-height: 1.33; font-variant-numeric: tabular-nums\">{{o.price}}</span>\n</button>\n</sc-for>\n</div>\n</section>\n</div>\n<aside class=\"config-summary\" aria-labelledby=\"sum-card\" style=\"flex: 1 1 400px; min-width: 0; background: #fff; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h3 id=\"sum-card\" style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">주문 요약</h3>\n<dl style=\"margin-top: 18px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">모델</dt><dd style=\"text-align: right\">{{sum.product}} · {{sum.chip}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">프로세서</dt><dd style=\"text-align: right\">{{sum.cores}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">메모리</dt><dd style=\"text-align: right\">{{sum.mem}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">저장 장치</dt><dd style=\"text-align: right\">{{sum.ssd}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">위치 및 네트워크</dt><dd style=\"text-align: right\">캄보디아 프놈펜 · 전용 기가 인터넷 · 고정 IP</dd></div>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 구독</dt><dd style=\"text-align: right\">{{sum.ai}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">임대 기간</dt><dd style=\"text-align: right\">{{sum.term}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">개통</dt><dd style=\"text-align: right; color: {{stockInk}}\">{{sum.delivery}}</dd></div>\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed; border-top-color: #d2d2d7; margin-top: 8px\"><dt style=\"flex: none; color: #6e6e73\">기기 월 요금 × 개월 수</dt><dd style=\"text-align: right\">{{sum.machine}} × {{sum.months}}</dd></div>\n<sc-if value=\"{{sum.hasSave}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">장기 임대 할인</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.save}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.promoLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.discount}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">AI 구독 × 개월 수</dt><dd style=\"text-align: right\">{{sum.aiMonthly}} × {{sum.months}}</dd></div>\n</sc-if>\n<sc-if value=\"{{sum.hasAiDiscount}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"display: flex; justify-content: space-between; gap: 16px; padding: 11px 0; border-top: 1px solid #e8e8ed\"><dt style=\"flex: none; color: #6e6e73\">{{sum.aiDiscountLabel}}</dt><dd style=\"text-align: right; color: #b64400\">− {{sum.aiDiscount}}</dd></div>\n</sc-if>\n<div style=\"display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 0 0; border-top: 1px solid #d2d2d7\"><dt style=\"font-size: 17px; font-weight: 600\">결제 금액</dt><dd style=\"font-size: 32px; font-weight: 600; line-height: 1.13; letter-spacing: -0.01em\">{{sum.total}}</dd></div>\n</dl>\n<p style=\"margin-top: 4px; text-align: right; font-size: 12px; line-height: 1.33; color: #6e6e73\">{{sum.payLine}}</p>\n<div style=\"margin-top: 24px; padding-top: 20px; border-top: 1px solid #e8e8ed\">\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"promo\" type=\"text\" autocomplete=\"off\" autocapitalize=\"characters\" spellcheck=\"false\" style=\"text-transform: uppercase; letter-spacing: 0.02em\" placeholder=\" \">\n<label for=\"promo\">할인 코드 <span>(선택)</span></label>\n<span class=\"ff-size\" aria-hidden=\"true\">할인 코드 <span>(선택)</span></span>\n</div>\n<button type=\"button\" onClick=\"{{applyPromo}}\">{{promoBtn}}</button>\n</div>\n<sc-if value=\"{{promoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #1d7a36\">{{promoApplied}} <button type=\"button\" onClick=\"{{removePromo}}\" style=\"min-height: 32px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 12px\">{{promoRemove}}</button></p>\n</sc-if>\n<sc-if value=\"{{hasPromoNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #b3261e\">{{promoNote}}</p>\n</sc-if>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.33; color: #6e6e73\">할인 코드는 기기 임대료에만 적용되며 AI 구독과 계정 정지 보상에는 적용되지 않습니다.</p>\n</div>\n<div style=\"margin-top: 24px; display: flex; align-items: flex-start; gap: 10px\">\n<input id=\"agree\" type=\"checkbox\" onClick=\"{{agreed}}\" style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"agree\" style=\"font-size: 12px; line-height: 1.67; color: #424245\"><a href=\"/ko/legal/terms/\">이용약관</a>, <a href=\"/ko/legal/refund/\">환불 규정</a>, <a href=\"/ko/legal/privacy/\">개인정보 처리방침</a>을 읽었으며 이에 동의합니다.</label>\n</div>\n<sc-if value=\"{{sample}}\" hint-placeholder-val=\"{{ true }}\">\n<a class=\"btn lg\" href=\"/ko/orders/\" style=\"margin-top: 20px\">주문하고 결제하기</a>\n</sc-if>\n<sc-if value=\"{{live}}\" hint-placeholder-val=\"{{ false }}\">\n<button type=\"button\" class=\"btn lg\" onClick=\"{{submit}}\" disabled=\"{{submitDisabled}}\" style=\"margin-top: 20px\">{{submitText}}</button>\n<sc-if value=\"{{paymentNotice}}\"><p role=\"status\" style=\"margin-top: 12px\">{{paymentNotice}}</p></sc-if>\n<sc-if value=\"{{retryOptions}}\"><button type=\"button\" class=\"btn2\" style=\"margin-top: 12px\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\">\n<p role=\"alert\" style=\"margin-top: 12px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p>\n</sc-if>\n<p style=\"margin-top: 16px; font-size: 12px; line-height: 1.5; color: #6e6e73\">재고가 있는 구성은 결제 후 자동으로 개통되며, 접속 정보가 바로 ‘내 기기’에 표시됩니다. 재고가 없는 구성은 예약 주문으로 72시간 안에 개통되며, 개통되면 이메일로 알려 드립니다.</p>\n<p style=\"margin-top: 14px; padding-top: 14px; border-top: 1px solid #e8e8ed; font-size: 12px; line-height: 1.5; color: #6e6e73\">계정이 있으신가요? <a href=\"/ko/login/\">로그인</a>한 뒤 주문하시면 잔액으로도 결제하실 수 있습니다. 계정이 없어도 바로 구매하실 수 있으며, 먼저 <a href=\"/ko/register/\">회원가입</a>하셔도 됩니다.</p>\n</aside>\n</div>\n</div>\n</section>\n\n<div class=\"bb\" role=\"region\" aria-label=\"주문 요약\">\n<div class=\"bb-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<p class=\"bb-cfg\">{{sum.short}}</p>\n<div class=\"bb-buy\">\n<p class=\"bb-price\">{{sum.monthly}}<span> /월</span></p>\n<a class=\"btn\" href=\"#summary\">계속</a>\n</div>\n</div>\n</div>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<p style=\"padding-bottom: 16px\">선택 가능한 구성과 월 요금은 이 페이지에 표시된 내용을 기준으로 합니다. AI 구독은 각 공식 서비스가 제공하며, 이용 시 해당 서비스의 이용약관을 따라야 합니다.</p>\n<ol aria-label=\"현재 위치\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ko/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li><a href=\"/ko/mac-studio/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">Mac Studio</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">맞춤 구성</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">임대하기</p><a href=\"/ko/mac-mini/\">Mac mini</a><a href=\"/ko/mac-studio/\">Mac Studio</a><a href=\"/ko/configure/mac-mini/\">맞춤 구성</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">코로케이션</p><a href=\"/ko/hosting/\">코로케이션</a><a href=\"/ko/hosting/apply/\">코로케이션 신청</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">구독·기프트 카드</p><a href=\"/ko/cards/\">전체 상품</a><a href=\"/ko/account/?tab=orders#cards\">내 주문</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">계정</p><a href=\"/ko/account/\">내 기기</a><a href=\"/ko/login/\">로그인</a><a href=\"/ko/register/\">회원가입</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">지원</p><a href=\"/ko/support/\">지원</a><a href=\"/ko/support/\">접속 가이드</a><a href=\"/ko/support/\">문의하기</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ko/developers/\">API 문서</a><a href=\"/ko/partners/\">파트너</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">약관</p><a href=\"/ko/legal/terms/\">이용약관</a><a href=\"/ko/legal/privacy/\">개인정보 처리방침</a><a href=\"/ko/legal/refund/\">환불 규정</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">macyun은 독립적으로 운영되는 사업자입니다. Apple, OpenAI, Anthropic, Google 및 이 사이트에 언급된 다른 브랜드와 제휴 관계가 없으며, 이들의 승인이나 후원을 받지 않았습니다. 본문에 언급된 제품명과 상표는 각 소유자의 자산입니다.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#configure/mac-studio/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>한국어 <span class=\"vh\">언어 선택</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();