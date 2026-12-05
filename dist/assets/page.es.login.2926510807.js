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
    const L = {"lang": "es", "money": "US${n}", "sep": ".", "dec": ",", "tab1": "Mis equipos", "tab2": "Historial de pedidos", "tab3": "Ajustes de la cuenta", "st_delivered": "Entregado", "st_unpaid": "Pendiente de pago", "st_cancelled": "Cancelado", "pay_none": "Sin pagar", "act_pay": "Pagar", "act_progress": "Ver estado", "act_reorder": "Volver a pedir", "show": "Mostrar", "hide": "Ocultar", "copy": "Copiar", "copied": "Copiado", "code_get": "Enviar código", "err_generic": "Algo ha fallado. Vuelve a intentarlo dentro de un rato.", "err_network": "No se ha podido conectar. Comprueba tu conexión y vuelve a intentarlo.", "err_bad_request": "Hay algún dato incorrecto. Revísalo y vuelve a intentarlo.", "err_bad_email": "Escribe un correo electrónico válido.", "err_bad_login": "El correo o la contraseña no son correctos.", "err_disabled": "Esta cuenta está desactivada. Ponte en contacto con soporte.", "err_too_many": "Demasiados intentos. Espera unos minutos y vuelve a intentarlo.", "err_code_wrong": "El código no es correcto.", "err_code_expired": "El código ha caducado. Pide uno nuevo.", "err_code_format": "Escribe el código de 6 cifras que te hemos enviado por correo.", "err_email_taken": "Este correo ya está registrado. Puedes iniciar sesión.", "err_weak_password": "La contraseña debe tener al menos 8 caracteres, con letras y números.", "err_pw_mismatch": "Las contraseñas no coinciden.", "err_bad_password": "La contraseña actual no es correcta.", "err_agree": "Primero tienes que aceptar las Condiciones del servicio, la Política de reembolsos y la Política de privacidad.", "err_agree_terms": "Primero tienes que aceptar las Condiciones del servicio y la Política de privacidad.", "err_fill": "Rellena todos los campos.", "err_login_required": "Primero inicia sesión.", "err_pay_unavailable": "Ahora mismo no se puede pagar. Inténtalo más tarde o escribe a soporte.", "err_too_many_unpaid": "Tienes demasiados pedidos sin pagar. Paga o cancela alguno primero.", "err_bad_pay_method": "Este método de pago no está disponible ahora mismo. Elige otro.", "err_not_unpaid": "Este pedido ya no está pendiente de pago. Recarga la página.", "err_cannot_renew": "Ahora mismo no se puede renovar este equipo. Ponte en contacto con soporte.", "err_not_found": "No lo encontramos. Recarga la página.", "submitting": "Enviando…", "loading": "Cargando…", "login_title": "Inicia sesión", "login_sub": "Gestiona tus equipos y tus pedidos.", "sign_in": "Iniciar sesión", "register": "Crear cuenta", "renew": "Renovar", "reset_title": "Restablece tu contraseña", "reset_sub": "Elige una contraseña nueva con un código que te enviamos por correo.", "signing_in": "Iniciando sesión…", "reset_go": "Cambiar la contraseña e iniciar sesión", "code_again": "Reenviar ({n} s)", "code_sent_to": "Hemos enviado un código a {email}. Vale durante 10 minutos.", "st_running": "En marcha", "st_preorder": "Reservado", "st_expired": "Vencido", "st_refunded": "Reembolsado", "act_view": "Ver", "row_ip": "Dirección IP dedicada", "row_ssh_user": "Usuario SSH", "row_ssh_password": "Contraseña SSH", "row_ssh": "Comando SSH", "row_uu_code": "Código de dispositivo de UU Remote", "row_uu_password": "Contraseña de UU Remote", "row_sun_id": "ID de Sunlogin", "row_sun_code": "Código de acceso de Sunlogin", "ai_active": "Activa", "ai_pending": "Activándose", "pending_note": "Hemos recibido el pago. Esta configuración no está en stock ahora mismo, así que la tendremos en marcha como muy tarde el {time}. Cuando esté lista, verás aquí los datos de conexión y te avisaremos por correo.", "expired_note": "El alquiler venció el {date}. Si renuevas dentro del periodo de conservación de datos, lo recuperas tal como estaba.", "order_line": "Pedido {no}", "dates": "Entregado el {start} · Vence el {end}", "dc_tw": "Centro de datos en Phnom Penh", "renew_close": "Cerrar", "renew_go": "Pagar {total}", "renew_note": "Se añaden {months} a partir de la fecha de vencimiento actual. La máquina y tus datos no cambian.", "renew_tag": "Renovación", "pw_saved": "Contraseña cambiada. Hemos cerrado tu sesión en los demás dispositivos.", "tab_tickets": "Incidencias", "new_ticket": "Nueva incidencia", "cancel": "Cancelar", "no_device": "No es de un equipo concreto", "no_device_sub": "Cuenta, pagos u otros temas", "cat_connect": "No puedo conectarme", "cat_network": "Red y velocidad", "cat_hardware": "Fallo de hardware o del sistema", "cat_ai": "Suscripción de IA", "cat_billing": "Facturación y renovaciones", "cat_other": "Otro tema", "st_t_open": "En curso", "st_t_answered": "Respondida", "st_t_closed": "Cerrada", "ticket_meta": "Incidencia {no} · actualizada {time}", "who_me": "Tú", "who_staff": "Soporte de MacYun", "colon": ": ", "view_thread": "Ver conversación", "hide_thread": "Ocultar", "reply_label": "Respuesta", "reply_hint": "Añade detalles o responde a las preguntas de soporte", "reply_send": "Enviar respuesta", "close_ticket": "Cerrar incidencia", "closed_note": "Esta incidencia está cerrada. Si el problema vuelve, responde aquí abajo y se reabrirá.", "ticket_send": "Enviar incidencia", "ticket_sent": "Hemos recibido tu incidencia. Te avisaremos por correo cuando respondamos, y puedes consultarla aquí cuando quieras.", "err_ticket_short": "Describe el problema con un poco más de detalle.", "err_ticket_cat": "Elige de qué trata el problema.", "err_too_many_tickets": "Tienes demasiadas incidencias abiertas. Cierra primero las que ya estén resueltas.", "sample_q1": "Desde esta mañana el SSH va lento y las descargas van a la mitad de lo normal.", "sample_a1": "Ya sabemos qué pasaba: esta mañana hubo congestión en una línea de subida del centro de datos y ya está resuelta. ¿Puedes volver a probar? Si sigue lento, responde a esta incidencia.", "sample_q2": "Claude Max me pide verificar la cuenta al iniciar sesión. ¿Podéis encargaros?", "sample_a2": "Hemos repetido la verificación en tu máquina y ya funciona con normalidad. Cerramos la incidencia por ahora; si surge algo, responde cuando quieras.", "tab_balance": "Saldo", "tab_api": "API", "w_note_plain": "Al pedir o renovar, elige «Saldo de la cuenta» y se cobrará de aquí.", "w_note_credit": "Si te falta saldo, puedes poner en marcha máquinas con tu línea de crédito. La deuda debe saldarse en {days} días.", "w_debt": "Debes {amount}. Recarga antes del {date}.", "w_overdue": "Los {amount} que debes vencían el {date}. Hasta que los saldes no podrás poner en marcha ni renovar máquinas; las que usas ahora siguen funcionando.", "w_topup": "Ir al pago", "w_topup_go": "Pagar {amount}", "w_note_alipay": "Alipay cobra en yuanes a 1 US$ = {rate} ¥.", "w_note_usdt": "Pagas en USDT el importe en dólares. La red la eliges en la página de pago.", "w_custom": "Otro importe", "w_paid": "La recarga ha llegado y tu saldo está actualizado.", "w_waiting": "Estamos confirmando el pago. El saldo se actualizará solo cuando llegue, así que puedes salir de esta página.", "w_dev": "Simular pago (modo de desarrollo)", "k_topup": "Recarga", "k_charge": "Cobro", "k_refund": "Reembolso", "k_adjust": "Ajuste", "t_order": "Pedido {no}", "more": "Ver movimientos anteriores", "sample_adjust": "Compensación por una caída de red", "sample_key": "Servidor de CI", "api_apply": "Enviar solicitud", "api_rejected": "Tu última solicitud no se aprobó. Puedes volver a enviarla con más detalles.", "api_review_note": "Nota de nuestro equipo: {note}", "vol_0": "1–5 máquinas", "vol_1": "6–20 máquinas", "vol_2": "21–100 máquinas", "vol_3": "Más de 100", "scope_read": "Solo lectura", "scope_read_sub": "Consulta la cuenta, configuraciones, pedidos y equipos, sin contraseñas de máquinas", "scope_trade": "Pedidos", "scope_trade_sub": "Además pide, renueva y lee los datos de conexión", "key_meta": "Creada el {created} · {used}", "key_used": "último uso: {time}, desde {ip}", "key_unused": "sin usar todavía", "key_ips": "IP permitidas: {ips}", "key_any_ip": "Cualquier IP", "key_create": "Crear clave", "key_revoke": "Revocar", "key_revoke_confirm": "Los programas que usan esta clave dejarán de funcionar al instante. ¿La revocas?", "key_done": "Ya la he guardado", "keys_left": "Puedes crear {n} más", "err_bad_amount": "Introduce un importe entero entre 10 y 10.000 dólares.", "err_insufficient_funds": "El saldo y el crédito disponible no cubren este pedido. Recarga o elige otro método de pago.", "err_account_overdue": "Tu deuda está vencida. Recarga para volver a poner en marcha o renovar máquinas.", "err_use_case_short": "Cuéntanos con algo más de detalle cómo la usarás (al menos 20 caracteres).", "err_already_applied": "Ya has enviado una solicitud. Te avisaremos del resultado por correo.", "err_api_closed": "Ahora mismo no aceptamos nuevas solicitudes de API.", "err_api_suspended": "El acceso a la API de tu cuenta está suspendido. Ponte en contacto con soporte.", "err_api_not_approved": "El acceso a la API aún no está aprobado.", "err_too_many_keys": "Has llegado al máximo de claves. Revoca alguna que ya no uses.", "err_key_name": "Ponle un nombre a la clave.", "err_bad_ip": "Hay una dirección que no entendemos en la lista de IP. Revisa el formato.", "autorenew_on": "Activar renovación automática", "autorenew_off": "Desactivar renovación automática", "autorenew_note": "La renovación automática está activada: 2 días antes del final renovamos 1 mes con tu saldo. Si no te alcanza, te avisamos por correo.", "self_title": "Mantenimiento", "self_reboot": "Reiniciar", "self_reset": "Restablecer", "self_reset_close": "Cancelar", "self_idle": "Si el Mac se bloquea o no puedes conectarte, reinícialo tú mismo desde aquí.", "self_reboot_running": "Reiniciando. Podrás volver a conectarte en unos 2 minutos.", "self_reset_running": "Restableciendo. Tarda unos 10 minutos. Las contraseñas de conexión cambiarán y te avisaremos por correo cuando termine.", "self_done_reboot": "Reiniciado: {time}.", "self_done_reset": "Restablecido: {time}. Las contraseñas de conexión son nuevas.", "self_failed": "Lo que iniciaste a las {time} no terminó. Ya nos ha llegado el aviso y lo resolveremos.", "self_offline": "Ahora mismo no se puede acceder a este Mac y ya nos ha llegado el aviso. Cuando vuelva, el tiempo sin servicio se sumará a tu alquiler automáticamente.", "self_unavailable": "Este Mac todavía no permite reiniciar ni restablecer desde aquí. Si lo necesitas, abre un ticket.", "self_old": "El agente de gestión se está actualizando. Vuelve a intentarlo en unos minutos.", "reset_warn": "Al restablecer se elimina tu cuenta de usuario de este Mac con todos sus archivos y ajustes de apps, y se sustituye por una cuenta nueva. También cambian las contraseñas de inicio de sesión y de acceso remoto. No se puede deshacer: haz antes una copia de lo que necesites. macOS y las apps preinstaladas se mantienen.", "reset_erase": "Restablecer y borrar todo", "reboot_confirm": "¿Reiniciar este Mac ahora? Se cerrará todo lo que esté en ejecución.", "comp_line": "{time}: sin conexión unos {minutes} minutos; hemos añadido {hours} horas a tu alquiler.", "comp_manual": "{time}: hemos añadido {hours} horas a tu alquiler.", "receipt": "Recibo", "bill_saved": "Guardado. Los nuevos recibos mostrarán estos datos.", "err_captcha_failed": "No se ha superado la verificación de seguridad. Vuelve a intentarlo.", "err_machine_offline": "Ahora mismo no se puede acceder a este Mac, así que no puede ejecutar la orden. Ya nos ha llegado el aviso.", "err_job_running": "El último reinicio o restablecimiento aún no ha terminado. Espera un momento.", "err_locked": "Este alquiler ha terminado. Renuévalo primero.", "err_inactive": "Este equipo no está activo.", "err_no_agent": "Este Mac no admite el autoservicio. Abre un ticket.", "err_agent_old": "El agente de gestión se está actualizando. Vuelve a intentarlo en unos minutos.", "err_webhook_https_only": "La URL del webhook debe empezar por https://.", "err_webhook_bad_url": "Esta URL no se puede usar como webhook.", "err_webhook_private_address": "La URL del webhook debe apuntar a una dirección pública, no a una privada o local.", "err_webhook_unresolvable": "Este nombre de host no se resuelve. Revisa la URL.", "err_webhook_limit": "Puedes tener hasta 5 endpoints. Elimina uno primero.", "wh_all": "Todos los eventos", "wh_all_sub": "Incluidos los que añadamos más adelante", "wh_add": "Añadir", "wh_test": "Enviar prueba", "wh_delete": "Eliminar", "wh_enable": "Volver a activar", "wh_last_ok": "Última entrega: {time}", "wh_never": "Aún no se ha entregado nada", "wh_fail": "Último error: {error}", "wh_off": "Desactivado: {why}", "wh_left": "Puedes añadir {n} más", "wh_test_sent": "Evento de prueba enviado. Llegará en unos segundos.", "wh_delete_confirm": "¿Eliminar este endpoint? Ya no recibirá más eventos.", "wh_secret_title": "Secreto de firma", "wh_secret_note": "Es la única vez que se muestra completo: cópialo ahora. Úsalo para comprobar la cabecera Macyun-Signature de cada solicitud.", "ev_order_paid": "Pedido pagado", "ev_device_ready": "Equipo listo", "ev_device_renewed": "Alquiler renovado", "ev_device_expiring": "Vence pronto (7, 3 y 1 días antes)", "ev_device_expired": "Alquiler vencido", "ev_device_released": "Equipo retirado", "ev_device_compensated": "Compensación por caída", "ev_device_reset": "Restablecimiento completado", "ev_order_refunded": "Pedido reembolsado", "otp_note": "Esta cuenta tiene activada la verificación en dos pasos. Escribe el código de 6 dígitos de tu app de autenticación o, si no tienes el móvil a mano, uno de tus códigos de recuperación.", "err_otp_required": "Escribe el código de verificación en dos pasos.", "err_bad_otp": "El código no es correcto o ya se ha usado. Escribe el código de 6 dígitos más reciente de tu app de autenticación o un código de recuperación que no hayas usado."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/es/account/';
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
      if (!live) { location.href = '/es/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Navegación principal\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/es/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menú\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/es/mac-mini/\">Mac mini</a>\n<a href=\"/es/mac-studio/\">Mac Studio</a>\n<a href=\"/es/hosting/\">Colocation</a>\n<a href=\"/es/cards/\">Activación de Claude<span class=\"gn-new\">Nuevo</span></a>\n<a href=\"/es/partners/\">Socios</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/es/account/\">Mis equipos</a>\n<a class=\"gn-login\" href=\"/es/login/\">Iniciar sesión</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Menú de la cuenta\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/es/account/?tab=overview\">Resumen de la cuenta</a>\n<a href=\"/es/account/?tab=devices\">Mis equipos</a>\n<a href=\"/es/account/?tab=orders\">Historial de pedidos</a>\n<a href=\"/es/account/?tab=orders#cards\">Pedidos de planes y tarjetas</a>\n<a href=\"/es/account/?tab=balance\">Saldo</a>\n<a href=\"/es/account/?tab=tickets\">Incidencias</a>\n<a href=\"/es/account/?tab=settings\">Ajustes de la cuenta</a>\n<button type=\"button\" class=\"gn-out\">Cerrar sesión</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Español <span class=\"vh\">Elegir idioma</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Contactar con soporte por Telegram\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Soporte</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Cuenta</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Correo electrónico</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Contraseña</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 dígitos o un código de recuperación\">\n<label for=\"login-otp\">Código de verificación en dos pasos</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Mantener la sesión iniciada en este dispositivo</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">¿Has olvidado la contraseña?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Escribe el correo con el que te registraste y te enviaremos un código para elegir una contraseña nueva.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">Correo electrónico</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 dígitos\">\n<label for=\"reset-code\">Código de verificación</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Código de verificación</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"Mínimo 8 caracteres, con letras y números\">\n<label for=\"reset-pw\">Nueva contraseña</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 dígitos o un código de recuperación\">\n<label for=\"reset-otp\">Código de verificación en dos pasos</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Volver a iniciar sesión</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">¿Aún no tienes cuenta? <a href=\"/es/register/\">Créala ahora ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Ruta de navegación\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/es/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Iniciar sesión</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Alquilar</p><a href=\"/es/mac-mini/\">Mac mini</a><a href=\"/es/mac-studio/\">Mac Studio</a><a href=\"/es/configure/mac-mini/\">Configurar</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/es/hosting/\">Colocation</a><a href=\"/es/hosting/apply/\">Solicitar colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Planes y tarjetas</p><a href=\"/es/cards/\">Todos los productos</a><a href=\"/es/account/?tab=orders#cards\">Mis pedidos</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Cuenta</p><a href=\"/es/account/\">Mis equipos</a><a href=\"/es/login/\">Iniciar sesión</a><a href=\"/es/register/\">Crear cuenta</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Soporte</p><a href=\"/es/support/\">Soporte</a><a href=\"/es/support/\">Guías de conexión</a><a href=\"/es/support/\">Contacto</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/es/developers/\">Documentación de la API</a><a href=\"/es/partners/\">Socios</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Legal</p><a href=\"/es/legal/terms/\">Condiciones del servicio</a><a href=\"/es/legal/privacy/\">Política de privacidad</a><a href=\"/es/legal/refund/\">Política de reembolsos</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun es una empresa independiente. No está afiliada a Apple, OpenAI, Anthropic, Google ni a ninguna otra marca mencionada en este sitio, ni cuenta con su aprobación o patrocinio. Los nombres de productos y las marcas pertenecen a sus respectivos propietarios.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Español <span class=\"vh\">Elegir idioma</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();