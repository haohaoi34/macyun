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
    const L = {"lang": "ru", "money": "{n} $", "sep": " ", "dec": ",", "tab1": "Мои устройства", "tab2": "История заказов", "tab3": "Настройки аккаунта", "st_delivered": "Передано", "st_unpaid": "Ожидает оплаты", "st_cancelled": "Отменён", "pay_none": "Не оплачен", "act_pay": "Оплатить", "act_progress": "Посмотреть статус", "act_reorder": "Заказать снова", "show": "Показать", "hide": "Скрыть", "copy": "Скопировать", "copied": "Скопировано", "code_get": "Получить код", "err_generic": "Что-то пошло не так. Попробуйте ещё раз чуть позже.", "err_network": "Не удалось подключиться. Проверьте интернет и попробуйте снова.", "err_bad_request": "Некоторые данные указаны неверно. Проверьте и попробуйте снова.", "err_bad_email": "Введите корректный адрес почты.", "err_bad_login": "Неверная почта или пароль.", "err_disabled": "Этот аккаунт отключён. Обратитесь в поддержку.", "err_too_many": "Слишком много попыток. Подождите несколько минут.", "err_code_wrong": "Неверный код.", "err_code_expired": "Срок действия кода истёк. Запросите новый.", "err_code_format": "Введите 6-значный код из письма.", "err_email_taken": "Эта почта уже зарегистрирована. Просто войдите.", "err_weak_password": "Пароль должен быть не короче 8 символов и содержать буквы и цифры.", "err_pw_mismatch": "Пароли не совпадают.", "err_bad_password": "Текущий пароль указан неверно.", "err_agree": "Сначала примите Условия обслуживания, Правила возврата и Политику конфиденциальности.", "err_agree_terms": "Сначала примите Условия обслуживания и Политику конфиденциальности.", "err_fill": "Заполните все поля.", "err_login_required": "Сначала войдите в аккаунт.", "err_pay_unavailable": "Оплата сейчас недоступна. Попробуйте позже или обратитесь в поддержку.", "err_too_many_unpaid": "У вас слишком много неоплаченных заказов. Сначала оплатите или отмените часть из них.", "err_bad_pay_method": "Этот способ оплаты сейчас недоступен. Выберите другой.", "err_not_unpaid": "Этот заказ уже не ожидает оплаты. Обновите страницу.", "err_cannot_renew": "Сейчас это устройство нельзя продлить. Обратитесь в поддержку.", "err_not_found": "Ничего не найдено. Обновите страницу.", "submitting": "Отправляем…", "loading": "Загрузка…", "login_title": "Вход", "login_sub": "Управляйте своими устройствами и заказами.", "sign_in": "Войти", "register": "Регистрация", "renew": "Продлить", "reset_title": "Сброс пароля", "reset_sub": "Задайте новый пароль с помощью кода из письма.", "signing_in": "Входим…", "reset_go": "Сменить пароль и войти", "code_again": "Отправить снова ({n} с)", "code_sent_to": "Мы отправили код на {email}. Он действует 10 минут.", "st_running": "Работает", "st_preorder": "Предзаказ", "st_expired": "Срок истёк", "st_refunded": "Возвращён", "act_view": "Открыть", "row_ip": "Выделенный IP-адрес", "row_ssh_user": "Пользователь SSH", "row_ssh_password": "Пароль SSH", "row_ssh": "Команда SSH", "row_uu_code": "Код устройства UU Remote", "row_uu_password": "Пароль UU Remote", "row_sun_id": "ID Sunlogin", "row_sun_code": "Код доступа Sunlogin", "ai_active": "Активна", "ai_pending": "Активируется", "pending_note": "Оплата получена. Этой конфигурации сейчас нет в наличии, поэтому мы запустим машину не позднее {time}. Тогда здесь появятся данные для подключения, а мы сообщим вам по почте.", "expired_note": "Срок аренды истёк {date}. Продлите аренду, пока данные хранятся, — и продолжите с того места, где остановились.", "order_line": "Заказ {no}", "dates": "Передано {start} · Действует до {end}", "dc_tw": "Дата-центр в Пномпене", "renew_close": "Свернуть", "renew_go": "Оплатить {total}", "renew_note": "Продление на {months} с текущей даты окончания. Машина и данные остаются без изменений.", "renew_tag": "Продление", "pw_saved": "Пароль изменён. На других устройствах выполнен выход.", "tab_tickets": "Обращения", "new_ticket": "Новое обращение", "cancel": "Отмена", "no_device": "Не связано с конкретным устройством", "no_device_sub": "Аккаунт, оплата или другое", "cat_connect": "Не удаётся подключиться", "cat_network": "Сеть и скорость", "cat_hardware": "Сбой оборудования или системы", "cat_ai": "Подписка на ИИ", "cat_billing": "Оплата и продление", "cat_other": "Другое", "st_t_open": "В работе", "st_t_answered": "Есть ответ", "st_t_closed": "Закрыто", "ticket_meta": "Обращение {no} · обновлено {time}", "who_me": "Вы", "who_staff": "Поддержка MacYun", "colon": ": ", "view_thread": "Показать переписку", "hide_thread": "Скрыть", "reply_label": "Ответ", "reply_hint": "Дополните описание или ответьте на вопросы поддержки", "reply_send": "Отправить ответ", "close_ticket": "Закрыть обращение", "closed_note": "Обращение закрыто. Если проблема повторится, просто ответьте ниже — обращение откроется снова.", "ticket_send": "Отправить обращение", "ticket_sent": "Обращение отправлено. Когда мы ответим, придёт письмо, а следить за ним можно здесь.", "err_ticket_short": "Опишите проблему чуть подробнее.", "err_ticket_cat": "Выберите тип проблемы.", "err_too_many_tickets": "У вас слишком много открытых обращений. Сначала закройте те, что уже решены.", "sample_q1": "С утра SSH работает медленно, а скорость загрузки примерно вдвое ниже обычной.", "sample_a1": "Причину нашли: утром был перегружен вышестоящий канал дата-центра, сейчас всё в норме. Проверьте, пожалуйста, ещё раз. Если по-прежнему медленно, просто ответьте на это обращение.", "sample_q2": "Claude Max при входе просит подтвердить аккаунт. Можете помочь?", "sample_a2": "Мы заново прошли подтверждение на вашей машине, теперь всё работает. Пока закрываем обращение — если что-то понадобится, просто ответьте.", "tab_balance": "Баланс", "tab_api": "API", "w_note_plain": "Выберите «Баланс аккаунта» при заказе или продлении — оплата спишется отсюда.", "w_note_credit": "Если баланса не хватает, можно запускать машины в счёт кредитного лимита. Задолженность нужно погасить в течение {days} дн.", "w_debt": "Ваша задолженность — {amount}. Пополните баланс до {date}.", "w_overdue": "Задолженность {amount} нужно было погасить до {date}. Пока она не погашена, запуск и продление машин недоступны; работающие машины продолжают работать.", "w_topup": "Перейти к оплате", "w_topup_go": "Оплатить {amount}", "w_note_alipay": "Alipay списывает юани по курсу 1 $ = {rate} ¥.", "w_note_usdt": "Вы платите в USDT сумму в долларах. Сеть выбирается на странице оплаты.", "w_custom": "Другая сумма", "w_paid": "Пополнение поступило, баланс обновлён.", "w_waiting": "Подтверждаем оплату. Баланс обновится сам, когда деньги поступят, — страницу можно закрыть.", "w_dev": "Имитировать оплату (режим разработки)", "k_topup": "Пополнение", "k_charge": "Списание", "k_refund": "Возврат", "k_adjust": "Корректировка", "t_order": "Заказ {no}", "more": "Показать более ранние операции", "sample_adjust": "Компенсация за сбой сети", "sample_key": "Сервер CI", "api_apply": "Отправить заявку", "api_rejected": "Прошлая заявка не одобрена. Можно подать её снова, описав задачу подробнее.", "api_review_note": "Комментарий нашей команды: {note}", "vol_0": "1–5 машин", "vol_1": "6–20 машин", "vol_2": "21–100 машин", "vol_3": "Больше 100", "scope_read": "Чтение", "scope_read_sub": "Аккаунт, конфигурации, заказы и устройства, без паролей машин", "scope_trade": "Заказы", "scope_trade_sub": "Ещё заказ, продление и данные для подключения", "key_meta": "Создан {created} · {used}", "key_used": "последнее использование {time} с {ip}", "key_unused": "ещё не использовался", "key_ips": "Разрешённые IP: {ips}", "key_any_ip": "Любой IP", "key_create": "Создать ключ", "key_revoke": "Отозвать", "key_revoke_confirm": "Программы с этим ключом сразу перестанут работать. Отозвать ключ?", "key_done": "Я сохранил ключ", "keys_left": "Можно создать ещё {n}", "err_bad_amount": "Введите целую сумму от 10 до 10 000 долларов.", "err_insufficient_funds": "Баланса и доступного кредита не хватает для этого заказа. Пополните баланс или выберите другой способ оплаты.", "err_account_overdue": "Задолженность просрочена. Пополните баланс, чтобы снова запускать и продлевать машины.", "err_use_case_short": "Опишите задачу чуть подробнее (не меньше 20 символов).", "err_already_applied": "Вы уже подали заявку. Мы пришлём ответ на почту.", "err_api_closed": "Сейчас мы не принимаем новые заявки на API.", "err_api_suspended": "Доступ вашего аккаунта к API приостановлен. Обратитесь в поддержку.", "err_api_not_approved": "Доступ к API ещё не одобрен.", "err_too_many_keys": "Достигнуто максимальное число ключей. Отзовите ненужный.", "err_key_name": "Укажите название ключа.", "err_bad_ip": "В списке IP есть адрес, который не удалось распознать. Проверьте формат.", "autorenew_on": "Включить автопродление", "autorenew_off": "Отключить автопродление", "autorenew_note": "Автопродление включено: за 2 дня до окончания мы продлим аренду на 1 месяц с баланса. Если денег не хватит, напишем вам.", "self_title": "Обслуживание", "self_reboot": "Перезагрузить", "self_reset": "Сбросить", "self_reset_close": "Отмена", "self_idle": "Если Mac завис или к нему не удаётся подключиться, перезагрузите его здесь.", "self_reboot_running": "Перезагрузка. Подключиться снова можно будет примерно через 2 минуты.", "self_reset_running": "Идёт сброс, это займёт около 10 минут. Пароли для подключения изменятся; когда всё будет готово, мы пришлём письмо.", "self_done_reboot": "Перезагружен: {time}.", "self_done_reset": "Сброшен: {time}. Пароли для подключения обновлены.", "self_failed": "Операция, запущенная {time}, не завершилась. Мы уже получили уведомление и разберёмся.", "self_offline": "Сейчас этот Mac недоступен, мы уже получили уведомление. Когда он снова заработает, время простоя автоматически добавится к аренде.", "self_unavailable": "Для этого Mac самостоятельная перезагрузка и сброс пока недоступны. Если они нужны, создайте обращение.", "self_old": "Программа управления обновляется. Попробуйте через несколько минут.", "reset_warn": "При сбросе ваша учётная запись на этом Mac удаляется вместе со всеми файлами и настройками приложений и заменяется новой. Пароли для входа и удалённого доступа тоже меняются. Отменить это нельзя, поэтому заранее сохраните нужные файлы. macOS и предустановленные приложения останутся.", "reset_erase": "Сбросить и удалить всё", "reboot_confirm": "Перезагрузить этот Mac сейчас? Все запущенные программы будут закрыты.", "comp_line": "{time}: простой около {minutes} мин, к аренде добавлено {hours} ч.", "comp_manual": "{time}: к аренде добавлено {hours} ч.", "receipt": "Квитанция", "bill_saved": "Сохранено. Новые квитанции будут содержать эти данные.", "err_captcha_failed": "Проверка безопасности не пройдена. Попробуйте ещё раз.", "err_machine_offline": "Сейчас этот Mac недоступен, поэтому команда не может быть выполнена. Мы уже получили уведомление.", "err_job_running": "Предыдущая перезагрузка или сброс ещё не завершены. Подождите немного.", "err_locked": "Аренда закончилась. Сначала продлите её.", "err_inactive": "Это устройство сейчас не активно.", "err_no_agent": "Для этого Mac самостоятельные действия недоступны. Создайте обращение.", "err_agent_old": "Программа управления обновляется. Попробуйте через несколько минут.", "err_webhook_https_only": "URL вебхука должен начинаться с https://.", "err_webhook_bad_url": "Этот адрес нельзя использовать для вебхука.", "err_webhook_private_address": "URL вебхука должен указывать на публичный адрес, а не на частный или локальный.", "err_webhook_unresolvable": "Это имя хоста не разрешается. Проверьте адрес.", "err_webhook_limit": "Можно добавить не больше 5 адресов. Сначала удалите один.", "wh_all": "Все события", "wh_all_sub": "Включая события, которые появятся позже", "wh_add": "Добавить", "wh_test": "Отправить тест", "wh_delete": "Удалить", "wh_enable": "Включить снова", "wh_last_ok": "Последняя доставка: {time}", "wh_never": "Пока ничего не доставлено", "wh_fail": "Последняя ошибка: {error}", "wh_off": "Отключён: {why}", "wh_left": "Можно добавить ещё {n}", "wh_test_sent": "Тестовое событие отправлено и придёт через несколько секунд.", "wh_delete_confirm": "Удалить этот адрес? Он больше не будет получать события.", "wh_secret_title": "Секрет подписи", "wh_secret_note": "Полностью он показывается только сейчас — скопируйте его. Он нужен для проверки заголовка Macyun-Signature в каждом запросе.", "ev_order_paid": "Заказ оплачен", "ev_device_ready": "Машина готова", "ev_device_renewed": "Аренда продлена", "ev_device_expiring": "Скоро истекает (за 7, 3 и 1 день)", "ev_device_expired": "Аренда закончилась", "ev_device_released": "Машина возвращена", "ev_device_compensated": "Компенсация простоя", "ev_device_reset": "Сброс завершён", "ev_order_refunded": "Возврат по заказу", "otp_note": "Для этого аккаунта включена двухэтапная проверка. Введите 6-значный код из приложения-аутентификатора или, если телефона нет под рукой, один из резервных кодов.", "err_otp_required": "Введите код двухэтапной проверки.", "err_bad_otp": "Код неверный или уже использован. Введите новый 6-значный код из приложения-аутентификатора или ещё не использованный резервный код."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/ru/account/';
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
      if (!live) { location.href = '/ru/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Основная навигация\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/ru/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Меню\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/ru/mac-mini/\">Mac mini</a>\n<a href=\"/ru/mac-studio/\">Mac Studio</a>\n<a href=\"/ru/hosting/\">Колокация</a>\n<a href=\"/ru/cards/\">Подключение Claude<span class=\"gn-new\">Новинка</span></a>\n<a href=\"/ru/partners/\">Партнёрам</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/ru/account/\">Мои устройства</a>\n<a class=\"gn-login\" href=\"/ru/login/\">Войти</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Меню аккаунта\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/ru/account/?tab=overview\">Обзор аккаунта</a>\n<a href=\"/ru/account/?tab=devices\">Мои устройства</a>\n<a href=\"/ru/account/?tab=orders\">История заказов</a>\n<a href=\"/ru/account/?tab=orders#cards\">Заказы подписок и карт</a>\n<a href=\"/ru/account/?tab=balance\">Остаток</a>\n<a href=\"/ru/account/?tab=tickets\">Обращения</a>\n<a href=\"/ru/account/?tab=settings\">Настройки аккаунта</a>\n<button type=\"button\" class=\"gn-out\">Выйти</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Русский <span class=\"vh\">Выбрать язык</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Написать в поддержку в Telegram\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Поддержка</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Аккаунт</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Электронная почта</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Пароль</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 цифр или резервный код\">\n<label for=\"login-otp\">Код двухэтапной проверки</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Оставаться в системе на этом устройстве</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">Забыли пароль?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Введите почту, с которой вы регистрировались. Мы пришлём код, чтобы задать новый пароль.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Электронная почта</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 цифр\">\n<label for=\"reset-code\">Код из письма</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Код из письма</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"Не менее 8 символов, буквы и цифры\">\n<label for=\"reset-pw\">Новый пароль</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 цифр или резервный код\">\n<label for=\"reset-otp\">Код двухэтапной проверки</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Вернуться ко входу</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">Ещё нет аккаунта? <a href=\"/ru/register/\">Зарегистрироваться ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Навигационная цепочка\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/ru/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Войти</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Арендовать</p><a href=\"/ru/mac-mini/\">Mac mini</a><a href=\"/ru/mac-studio/\">Mac Studio</a><a href=\"/ru/configure/mac-mini/\">Конфигуратор</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Колокация</p><a href=\"/ru/hosting/\">Колокация</a><a href=\"/ru/hosting/apply/\">Заявка на колокацию</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Подписки и карты</p><a href=\"/ru/cards/\">Все товары</a><a href=\"/ru/account/?tab=orders#cards\">Мои заказы</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Аккаунт</p><a href=\"/ru/account/\">Мои устройства</a><a href=\"/ru/login/\">Войти</a><a href=\"/ru/register/\">Регистрация</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Поддержка</p><a href=\"/ru/support/\">Поддержка</a><a href=\"/ru/support/\">Инструкции по подключению</a><a href=\"/ru/support/\">Связаться с нами</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/ru/developers/\">Документация API</a><a href=\"/ru/partners/\">Партнёрам</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Правовая информация</p><a href=\"/ru/legal/terms/\">Условия обслуживания</a><a href=\"/ru/legal/privacy/\">Политика конфиденциальности</a><a href=\"/ru/legal/refund/\">Правила возврата</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun — независимая компания. Она не связана с Apple, OpenAI, Anthropic, Google и другими брендами, упомянутыми на сайте, не одобрена и не спонсируется ими. Названия продуктов и товарные знаки принадлежат их владельцам.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Русский <span class=\"vh\">Выбрать язык</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();