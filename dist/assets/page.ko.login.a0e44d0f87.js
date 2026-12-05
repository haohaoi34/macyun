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
    const L = {"lang": "ko", "money": "US${n}", "sep": ",", "dec": ".", "tab1": "내 기기", "tab2": "주문 내역", "tab3": "계정 설정", "st_delivered": "전달 완료", "st_unpaid": "결제 대기", "st_cancelled": "취소됨", "pay_none": "미결제", "act_pay": "결제하기", "act_progress": "진행 상황 보기", "act_reorder": "다시 주문", "show": "보기", "hide": "숨기기", "copy": "복사", "copied": "복사됨", "code_get": "인증 코드 받기", "err_generic": "문제가 발생했습니다. 잠시 후 다시 시도해 주세요.", "err_network": "연결하지 못했습니다. 네트워크를 확인한 뒤 다시 시도해 주세요.", "err_bad_request": "입력한 내용에 오류가 있습니다. 확인 후 다시 시도해 주세요.", "err_bad_email": "올바른 이메일 주소를 입력해 주세요.", "err_bad_login": "이메일 또는 비밀번호가 올바르지 않습니다.", "err_disabled": "이용이 정지된 계정입니다. 고객 지원팀에 문의해 주세요.", "err_too_many": "시도 횟수가 너무 많습니다. 몇 분 뒤 다시 시도해 주세요.", "err_code_wrong": "인증 코드가 올바르지 않습니다.", "err_code_expired": "인증 코드가 만료되었습니다. 다시 받아 주세요.", "err_code_format": "이메일로 받은 6자리 인증 코드를 입력해 주세요.", "err_email_taken": "이미 가입된 이메일입니다. 로그인해 주세요.", "err_weak_password": "비밀번호는 8자 이상이며 영문과 숫자를 모두 포함해야 합니다.", "err_pw_mismatch": "비밀번호가 서로 일치하지 않습니다.", "err_bad_password": "현재 비밀번호가 올바르지 않습니다.", "err_agree": "이용약관, 환불 규정, 개인정보 처리방침에 동의해 주세요.", "err_agree_terms": "이용약관과 개인정보 처리방침에 동의해 주세요.", "err_fill": "모든 항목을 입력해 주세요.", "err_login_required": "먼저 로그인해 주세요.", "err_pay_unavailable": "지금은 결제할 수 없습니다. 잠시 후 다시 시도하거나 고객 지원팀에 문의해 주세요.", "err_too_many_unpaid": "결제하지 않은 주문이 너무 많습니다. 먼저 결제하거나 일부 주문을 취소해 주세요.", "err_bad_pay_method": "지금은 이 결제 수단을 사용할 수 없습니다. 다른 수단을 선택해 주세요.", "err_not_unpaid": "이미 결제 대기 상태가 아닌 주문입니다. 페이지를 새로고침해 주세요.", "err_cannot_renew": "지금은 이 기기를 연장할 수 없습니다. 고객 지원팀에 문의해 주세요.", "err_not_found": "해당 정보를 찾을 수 없습니다. 페이지를 새로고침해 주세요.", "submitting": "처리 중…", "loading": "불러오는 중…", "login_title": "로그인", "login_sub": "기기와 주문을 관리하세요.", "sign_in": "로그인", "register": "회원가입", "renew": "연장하기", "reset_title": "비밀번호 재설정", "reset_sub": "이메일로 받은 인증 코드로 새 비밀번호를 설정합니다.", "signing_in": "로그인 중…", "reset_go": "비밀번호 재설정 후 로그인", "code_again": "다시 받기({n}초)", "code_sent_to": "{email} 주소로 인증 코드를 보냈습니다. 10분 동안 유효합니다.", "st_running": "사용 중", "st_preorder": "예약 주문", "st_expired": "만료됨", "st_refunded": "환불됨", "act_view": "보기", "row_ip": "전용 IP 주소", "row_ssh_user": "SSH 사용자 이름", "row_ssh_password": "SSH 비밀번호", "row_ssh": "SSH 명령어", "row_uu_code": "UU Remote 기기 코드", "row_uu_password": "UU Remote 접속 비밀번호", "row_sun_id": "Sunlogin 식별 코드", "row_sun_code": "Sunlogin 인증 코드", "ai_active": "개통 완료", "ai_pending": "개통 중", "pending_note": "결제가 확인되었습니다. 이 구성은 지금 재고가 없어 {time}까지 개통해 드립니다. 개통되면 이곳에 접속 정보가 표시되고 이메일로도 알려 드립니다.", "expired_note": "이용 기간이 {date}에 만료되었습니다. 데이터 보관 기간 안에 연장하면 그대로 다시 이용할 수 있습니다.", "order_line": "주문 번호 {no}", "dates": "{start} 개통 · {end} 만료", "dc_tw": "프놈펜 데이터센터", "renew_close": "닫기", "renew_go": "{total} 결제하기", "renew_note": "현재 만료일부터 {months} 연장됩니다. 기기와 데이터는 그대로 유지됩니다.", "renew_tag": "연장", "pw_saved": "비밀번호를 변경했습니다. 다른 기기에서는 로그아웃되었습니다.", "tab_tickets": "티켓", "new_ticket": "새 티켓", "cancel": "취소", "no_device": "특정 기기와 무관", "no_device_sub": "계정, 결제 또는 기타 문의", "cat_connect": "접속이 안 됨", "cat_network": "네트워크와 속도", "cat_hardware": "하드웨어 또는 시스템 장애", "cat_ai": "AI 구독", "cat_billing": "결제와 연장", "cat_other": "기타", "st_t_open": "처리 중", "st_t_answered": "답변 완료", "st_t_closed": "종료", "ticket_meta": "티켓 {no} · {time} 업데이트", "who_me": "나", "who_staff": "MacYun 고객지원", "colon": ": ", "view_thread": "대화 보기", "hide_thread": "접기", "reply_label": "답장", "reply_hint": "추가 상황이나 고객지원의 질문에 대한 답변", "reply_send": "답장 보내기", "close_ticket": "티켓 종료", "closed_note": "종료된 티켓입니다. 문제가 다시 생기면 아래에 답장해 주세요. 티켓이 다시 열립니다.", "ticket_send": "티켓 보내기", "ticket_sent": "티켓이 접수되었습니다. 답변하면 이메일로 알려 드리며, 이곳에서 언제든 확인할 수 있습니다.", "err_ticket_short": "문제를 조금 더 자세히 적어 주세요.", "err_ticket_cat": "문의 유형을 선택해 주세요.", "err_too_many_tickets": "종료되지 않은 티켓이 너무 많습니다. 해결된 티켓부터 종료해 주세요.", "sample_q1": "오늘 오전부터 SSH 접속이 느리고, 다운로드 속도가 평소의 절반 정도밖에 나오지 않습니다.", "sample_a1": "원인을 확인했습니다. 오늘 오전 데이터센터 상위 회선에 일시적인 혼잡이 있었고, 지금은 정상으로 돌아왔습니다. 번거로우시겠지만 다시 한번 확인해 주세요. 여전히 느리면 이 티켓에 바로 답장해 주세요.", "sample_q2": "Claude Max에 로그인하면 계정 인증이 필요하다고 나옵니다. 처리해 주실 수 있나요?", "sample_a2": "고객님 기기에서 인증을 다시 완료했고, 이제 정상적으로 사용할 수 있습니다. 이 티켓은 일단 종료하겠습니다. 문제가 있으면 언제든 답장해 주세요.", "tab_balance": "잔액", "tab_api": "API", "w_note_plain": "주문하거나 연장할 때 ‘계정 잔액’을 고르면 여기에서 차감됩니다.", "w_note_credit": "잔액이 부족하면 후불 한도로 먼저 개통할 수 있습니다. 미납 금액은 {days}일 안에 충전해 정산해야 합니다.", "w_debt": "현재 미납 금액은 {amount}입니다. {date}까지 충전해 주세요.", "w_overdue": "미납 금액 {amount}의 정산 기한({date})이 지났습니다. 정산하기 전까지 새 기기 개통과 연장을 할 수 없으며, 사용 중인 기기는 그대로 쓸 수 있습니다.", "w_topup": "결제하러 가기", "w_topup_go": "{amount} 결제하기", "w_note_alipay": "알리페이는 1달러 = {rate}위안으로 환산해 결제합니다.", "w_note_usdt": "미국 달러 금액만큼 USDT로 결제하며, 결제 페이지에서 네트워크를 고를 수 있습니다.", "w_custom": "다른 금액", "w_paid": "충전이 완료되어 잔액이 업데이트되었습니다.", "w_waiting": "결제를 확인하고 있습니다. 입금되면 잔액이 자동으로 업데이트되니 이 페이지를 닫아도 됩니다.", "w_dev": "결제 시뮬레이션(개발 모드)", "k_topup": "충전", "k_charge": "차감", "k_refund": "환불", "k_adjust": "조정", "t_order": "주문 {no}", "more": "이전 내역 더 보기", "sample_adjust": "네트워크 장애 보상", "sample_key": "CI 빌드 서버", "api_apply": "신청하기", "api_rejected": "지난 신청은 승인되지 않았습니다. 내용을 보완해 다시 신청할 수 있습니다.", "api_review_note": "검토 의견: {note}", "vol_0": "1~5대", "vol_1": "6~20대", "vol_2": "21~100대", "vol_3": "100대 이상", "scope_read": "읽기 전용", "scope_read_sub": "계정, 구성, 주문, 기기 조회(기기 비밀번호는 볼 수 없음)", "scope_trade": "거래용", "scope_trade_sub": "주문, 연장, 접속 정보 확인까지 가능", "key_meta": "{created} 발급 · {used}", "key_used": "최근 사용 {time}, {ip}", "key_unused": "아직 사용하지 않음", "key_ips": "IP 허용 목록: {ips}", "key_any_ip": "IP 제한 없음", "key_create": "API 키 발급", "key_revoke": "폐기", "key_revoke_confirm": "폐기하면 이 키를 쓰는 프로그램은 즉시 호출할 수 없게 됩니다. 폐기할까요?", "key_done": "저장했습니다", "keys_left": "{n}개 더 발급 가능", "err_bad_amount": "10에서 10,000 사이의 정수로 금액(미국 달러)을 입력하세요.", "err_insufficient_funds": "잔액과 사용 가능 한도로는 이 주문을 결제할 수 없습니다. 충전하거나 다른 결제 수단을 고르세요.", "err_account_overdue": "미납 기한이 지났습니다. 충전해 정산하면 다시 개통하거나 연장할 수 있습니다.", "err_use_case_short": "사용 목적을 조금 더 구체적으로 적어 주세요(20자 이상).", "err_already_applied": "이미 신청하셨습니다. 검토 결과를 기다려 주세요.", "err_api_closed": "지금은 새 API 사용 신청을 받지 않습니다.", "err_api_suspended": "API 사용이 정지되었습니다. 고객지원에 문의해 주세요.", "err_api_not_approved": "API 사용이 아직 승인되지 않았습니다.", "err_too_many_keys": "유효한 API 키가 최대 개수에 이르렀습니다. 쓰지 않는 키를 먼저 폐기하세요.", "err_key_name": "API 키 이름을 입력하세요.", "err_bad_ip": "IP 허용 목록에 알 수 없는 주소가 있습니다. 형식을 확인하세요.", "autorenew_on": "자동 연장 켜기", "autorenew_off": "자동 연장 끄기", "autorenew_note": "자동 연장이 켜져 있습니다: 종료 2일 전에 잔액에서 1개월을 연장합니다. 잔액이 부족하면 이메일로 알려 드립니다.", "self_title": "유지 관리", "self_reboot": "재시작", "self_reset": "초기화", "self_reset_close": "초기화 취소", "self_idle": "Mac이 멈추거나 접속되지 않으면 여기서 직접 재시작할 수 있습니다.", "self_reboot_running": "재시작 중입니다. 약 2분 뒤 다시 접속할 수 있습니다.", "self_reset_running": "초기화 중입니다. 약 10분 걸립니다. 완료되면 접속 비밀번호가 바뀌고 이메일로 알려 드립니다.", "self_done_reboot": "{time}에 재시작했습니다.", "self_done_reset": "{time}에 초기화했습니다. 접속 비밀번호가 새로 바뀌었습니다.", "self_failed": "{time}에 요청하신 작업이 완료되지 않았습니다. 담당자에게 알림이 갔으며 곧 처리하겠습니다.", "self_offline": "이 Mac에 지금 연결할 수 없으며 담당자에게 알림이 갔습니다. 복구되면 중단된 시간만큼 이용 기간이 자동으로 늘어납니다.", "self_unavailable": "이 Mac은 아직 직접 재시작·초기화를 지원하지 않습니다. 필요하시면 티켓을 남겨 주세요.", "self_old": "관리 프로그램을 업데이트하는 중입니다. 몇 분 뒤 다시 시도해 주세요.", "reset_warn": "초기화하면 이 Mac의 사용자 계정과 그 안의 모든 파일, 앱 설정이 삭제되고 새 계정으로 바뀝니다. 로그인 비밀번호와 원격 접속 비밀번호도 바뀝니다. 되돌릴 수 없으니 필요한 파일은 먼저 백업해 주세요. macOS와 기본 설치된 앱은 그대로 남습니다.", "reset_erase": "모두 삭제하고 초기화", "reboot_confirm": "지금 이 Mac을 재시작할까요? 실행 중인 프로그램은 종료됩니다.", "comp_line": "{time}: 약 {minutes}분 동안 접속이 끊겨 이용 기간을 {hours}시간 연장했습니다.", "comp_manual": "{time}: 이용 기간을 {hours}시간 연장했습니다.", "receipt": "영수증", "bill_saved": "저장했습니다. 앞으로 발행되는 영수증에 반영됩니다.", "err_captcha_failed": "보안 확인을 통과하지 못했습니다. 다시 시도해 주세요.", "err_machine_offline": "지금 이 Mac에 연결할 수 없어 작업할 수 없습니다. 담당자에게 알림이 갔습니다.", "err_job_running": "이전 재시작이나 초기화가 아직 끝나지 않았습니다. 잠시 기다려 주세요.", "err_locked": "이용 기간이 끝났습니다. 먼저 연장해 주세요.", "err_inactive": "이 기기는 현재 이용 중이 아닙니다.", "err_no_agent": "이 Mac은 직접 작업을 지원하지 않습니다. 티켓을 남겨 주세요.", "err_agent_old": "관리 프로그램을 업데이트하는 중입니다. 몇 분 뒤 다시 시도해 주세요.", "err_webhook_https_only": "Webhook URL은 https://로 시작해야 합니다.", "err_webhook_bad_url": "이 URL은 Webhook으로 사용할 수 없습니다.", "err_webhook_private_address": "Webhook URL은 공인 주소여야 하며, 사설 또는 로컬 주소는 사용할 수 없습니다.", "err_webhook_unresolvable": "이 호스트 이름을 찾을 수 없습니다. URL을 확인해 주세요.", "err_webhook_limit": "엔드포인트는 최대 5개까지입니다. 먼저 하나를 삭제해 주세요.", "wh_all": "모든 이벤트", "wh_all_sub": "나중에 추가되는 이벤트도 포함", "wh_add": "추가", "wh_test": "테스트 전송", "wh_delete": "삭제", "wh_enable": "다시 켜기", "wh_last_ok": "마지막 전송: {time}", "wh_never": "아직 전송된 적이 없습니다", "wh_fail": "최근 오류: {error}", "wh_off": "꺼짐: {why}", "wh_left": "{n}개 더 추가할 수 있습니다", "wh_test_sent": "테스트 이벤트를 보냈습니다. 몇 초 안에 도착합니다.", "wh_delete_confirm": "이 엔드포인트를 삭제할까요? 이후 이벤트는 더 이상 보내지 않습니다.", "wh_secret_title": "서명 시크릿", "wh_secret_note": "전체 값은 지금 한 번만 표시되니 바로 복사해 두세요. 모든 요청의 Macyun-Signature 헤더를 확인할 때 사용합니다.", "ev_order_paid": "주문 결제 완료", "ev_device_ready": "기기 개통 완료", "ev_device_renewed": "연장 완료", "ev_device_expiring": "종료 임박(7·3·1일 전)", "ev_device_expired": "기간 종료", "ev_device_released": "기기 회수", "ev_device_compensated": "장애 보상", "ev_device_reset": "초기화 완료", "ev_order_refunded": "주문 환불", "otp_note": "이 계정은 2단계 인증을 사용합니다. 인증 앱에 표시된 6자리 코드를 입력하세요. 휴대폰이 없다면 복구 코드 중 하나를 입력해도 됩니다.", "err_otp_required": "2단계 인증 코드를 입력하세요.", "err_bad_otp": "코드가 올바르지 않거나 이미 사용되었습니다. 인증 앱에 새로 표시된 6자리 코드나 아직 사용하지 않은 복구 코드를 입력하세요."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/ko/account/';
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
      if (!live) { location.href = '/ko/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"주 메뉴\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ko/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"메뉴\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ko/mac-mini/\">Mac mini</a>\n<a href=\"/ko/mac-studio/\">Mac Studio</a>\n<a href=\"/ko/hosting/\">코로케이션</a>\n<a href=\"/ko/cards/\">Claude 개통 대행<span class=\"gn-new\">신규</span></a>\n<a href=\"/ko/partners/\">파트너</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ko/account/\">내 기기</a>\n<a class=\"gn-login\" href=\"/ko/login/\">로그인</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"계정 메뉴\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ko/account/?tab=overview\">계정 개요</a>\n<a href=\"/ko/account/?tab=devices\">내 기기</a>\n<a href=\"/ko/account/?tab=orders\">주문 내역</a>\n<a href=\"/ko/account/?tab=orders#cards\">구독·기프트 카드 주문</a>\n<a href=\"/ko/account/?tab=balance\">잔액</a>\n<a href=\"/ko/account/?tab=tickets\">티켓</a>\n<a href=\"/ko/account/?tab=settings\">계정 설정</a>\n<button type=\"button\" class=\"gn-out\">로그아웃</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>한국어 <span class=\"vh\">언어 선택</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"텔레그램으로 고객센터에 문의하기\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>고객센터</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">계정</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">이메일</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">비밀번호</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6자리 숫자 또는 복구 코드\">\n<label for=\"login-otp\">2단계 인증 코드</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">이 기기에서 로그인 상태 유지</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">비밀번호를 잊으셨나요?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">가입한 이메일 주소를 입력하세요. 새 비밀번호를 설정할 인증 코드를 보내 드립니다.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">이메일</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"숫자 6자리\">\n<label for=\"reset-code\">이메일 인증 코드</label>\n<span class=\"ff-size\" aria-hidden=\"true\">이메일 인증 코드</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"8자 이상, 영문과 숫자 포함\">\n<label for=\"reset-pw\">새 비밀번호</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6자리 숫자 또는 복구 코드\">\n<label for=\"reset-otp\">2단계 인증 코드</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">로그인으로 돌아가기</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">아직 계정이 없으신가요? <a href=\"/ko/register/\">회원가입 ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"현재 위치\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ko/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">로그인</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">임대하기</p><a href=\"/ko/mac-mini/\">Mac mini</a><a href=\"/ko/mac-studio/\">Mac Studio</a><a href=\"/ko/configure/mac-mini/\">맞춤 구성</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">코로케이션</p><a href=\"/ko/hosting/\">코로케이션</a><a href=\"/ko/hosting/apply/\">코로케이션 신청</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">구독·기프트 카드</p><a href=\"/ko/cards/\">전체 상품</a><a href=\"/ko/account/?tab=orders#cards\">내 주문</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">계정</p><a href=\"/ko/account/\">내 기기</a><a href=\"/ko/login/\">로그인</a><a href=\"/ko/register/\">회원가입</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">지원</p><a href=\"/ko/support/\">지원</a><a href=\"/ko/support/\">접속 가이드</a><a href=\"/ko/support/\">문의하기</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ko/developers/\">API 문서</a><a href=\"/ko/partners/\">파트너</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">약관</p><a href=\"/ko/legal/terms/\">이용약관</a><a href=\"/ko/legal/privacy/\">개인정보 처리방침</a><a href=\"/ko/legal/refund/\">환불 규정</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">macyun은 독립적으로 운영되는 사업자입니다. Apple, OpenAI, Anthropic, Google 및 이 사이트에 언급된 다른 브랜드와 제휴 관계가 없으며, 이들의 승인이나 후원을 받지 않았습니다. 본문에 언급된 제품명과 상표는 각 소유자의 자산입니다.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>한국어 <span class=\"vh\">언어 선택</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();