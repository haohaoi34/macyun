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
    const L = {"lang": "de", "money": "{n} US$", "sep": ".", "dec": ",", "tab1": "Meine Geräte", "tab2": "Bestellverlauf", "tab3": "Kontoeinstellungen", "st_delivered": "Bereitgestellt", "st_unpaid": "Zahlung offen", "st_cancelled": "Storniert", "pay_none": "Nicht bezahlt", "act_pay": "Jetzt bezahlen", "act_progress": "Status ansehen", "act_reorder": "Erneut bestellen", "show": "Anzeigen", "hide": "Verbergen", "copy": "Kopieren", "copied": "Kopiert", "code_get": "Code senden", "err_generic": "Da ist etwas schiefgelaufen. Bitte versuch es gleich noch einmal.", "err_network": "Keine Verbindung. Prüf deine Internetverbindung und versuch es noch einmal.", "err_bad_request": "Einige Angaben stimmen nicht. Bitte prüf sie und versuch es noch einmal.", "err_bad_email": "Bitte gib eine gültige E-Mail-Adresse ein.", "err_bad_login": "E-Mail-Adresse oder Passwort ist falsch.", "err_disabled": "Dieses Konto wurde deaktiviert. Bitte wende dich an den Support.", "err_too_many": "Zu viele Versuche. Bitte warte ein paar Minuten.", "err_code_wrong": "Der Code stimmt nicht.", "err_code_expired": "Der Code ist abgelaufen. Fordere einen neuen an.", "err_code_format": "Gib den 6-stelligen Code aus der E-Mail ein.", "err_email_taken": "Diese E-Mail-Adresse ist schon registriert. Du kannst dich direkt anmelden.", "err_weak_password": "Das Passwort braucht mindestens 8 Zeichen, mit Buchstaben und Ziffern.", "err_pw_mismatch": "Die Passwörter stimmen nicht überein.", "err_bad_password": "Das aktuelle Passwort ist falsch.", "err_agree": "Bitte stimme zuerst den Nutzungsbedingungen, den Erstattungsregeln und der Datenschutzerklärung zu.", "err_agree_terms": "Bitte stimme zuerst den Nutzungsbedingungen und der Datenschutzerklärung zu.", "err_fill": "Bitte füll alle Felder aus.", "err_login_required": "Bitte melde dich zuerst an.", "err_pay_unavailable": "Zahlungen sind gerade nicht möglich. Versuch es später noch einmal oder wende dich an den Support.", "err_too_many_unpaid": "Du hast zu viele unbezahlte Bestellungen. Bezahl oder storniere zuerst einige davon.", "err_bad_pay_method": "Diese Zahlungsart ist gerade nicht verfügbar. Bitte wähl eine andere.", "err_not_unpaid": "Diese Bestellung wartet nicht mehr auf Zahlung. Lade die Seite neu.", "err_cannot_renew": "Dieses Gerät lässt sich gerade nicht verlängern. Bitte wende dich an den Support.", "err_not_found": "Nicht gefunden. Lade die Seite neu.", "submitting": "Wird gesendet …", "loading": "Wird geladen …", "login_title": "Anmelden", "login_sub": "Verwalte deine Geräte und Bestellungen.", "sign_in": "Anmelden", "register": "Konto erstellen", "renew": "Verlängern", "reset_title": "Passwort zurücksetzen", "reset_sub": "Leg mit einem Code aus deiner E-Mail ein neues Passwort fest.", "signing_in": "Anmeldung läuft …", "reset_go": "Passwort zurücksetzen und anmelden", "code_again": "Erneut senden ({n} s)", "code_sent_to": "Wir haben einen Code an {email} geschickt. Er ist 10 Minuten gültig.", "st_running": "In Betrieb", "st_preorder": "Vorbestellt", "st_expired": "Abgelaufen", "st_refunded": "Erstattet", "act_view": "Ansehen", "row_ip": "Eigene IP-Adresse", "row_ssh_user": "SSH-Benutzername", "row_ssh_password": "SSH-Passwort", "row_ssh": "SSH-Befehl", "row_uu_code": "UU Remote – Gerätecode", "row_uu_password": "UU Remote – Passwort", "row_sun_id": "Sunlogin-ID", "row_sun_code": "Sunlogin-Zugangscode", "ai_active": "Aktiv", "ai_pending": "Wird eingerichtet", "pending_note": "Deine Zahlung ist eingegangen. Diese Konfiguration ist gerade nicht vorrätig – spätestens am {time} ist sie für dich eingerichtet. Dann erscheinen hier die Verbindungsdaten, und du bekommst eine E-Mail.", "expired_note": "Deine Miete ist am {date} abgelaufen. Verlängerst du innerhalb der Aufbewahrungsfrist, geht es genau dort weiter, wo du aufgehört hast.", "order_line": "Bestellung {no}", "dates": "Bereitgestellt am {start} · Läuft ab am {end}", "dc_tw": "Rechenzentrum in Phnom Penh", "renew_close": "Schließen", "renew_go": "{total} bezahlen", "renew_note": "Verlängert um {months} ab dem aktuellen Ablaufdatum. Mac und Daten bleiben unverändert.", "renew_tag": "Verlängerung", "pw_saved": "Passwort geändert. Auf deinen anderen Geräten wurdest du abgemeldet.", "tab_tickets": "Tickets", "new_ticket": "Neues Ticket", "cancel": "Abbrechen", "no_device": "Kein bestimmtes Gerät", "no_device_sub": "Konto, Zahlung oder Sonstiges", "cat_connect": "Keine Verbindung", "cat_network": "Netzwerk und Geschwindigkeit", "cat_hardware": "Hardware- oder Systemfehler", "cat_ai": "KI-Abo", "cat_billing": "Rechnung und Verlängerung", "cat_other": "Etwas anderes", "st_t_open": "In Bearbeitung", "st_t_answered": "Beantwortet", "st_t_closed": "Geschlossen", "ticket_meta": "Ticket {no} · aktualisiert {time}", "who_me": "Du", "who_staff": "MacYun Support", "colon": ": ", "view_thread": "Verlauf ansehen", "hide_thread": "Ausblenden", "reply_label": "Antwort", "reply_hint": "Ergänze Details oder beantworte Rückfragen vom Support", "reply_send": "Antwort senden", "close_ticket": "Ticket schließen", "closed_note": "Dieses Ticket ist geschlossen. Tritt das Problem wieder auf, antworte einfach unten – dann wird das Ticket wieder geöffnet.", "ticket_send": "Ticket senden", "ticket_sent": "Dein Ticket ist angekommen. Sobald wir antworten, bekommst du eine E-Mail – und hier kannst du jederzeit nachsehen.", "err_ticket_short": "Beschreib das Problem bitte etwas genauer.", "err_ticket_cat": "Wähl aus, worum es geht.", "err_too_many_tickets": "Du hast zu viele offene Tickets. Schließ zuerst die, die schon gelöst sind.", "sample_q1": "Seit heute Morgen ist SSH langsam, und Downloads laufen nur mit etwa der halben üblichen Geschwindigkeit.", "sample_a1": "Ursache gefunden: Eine vorgelagerte Leitung im Rechenzentrum war heute Morgen überlastet, inzwischen läuft wieder alles normal. Magst du noch einmal testen? Wenn es immer noch langsam ist, antworte einfach auf dieses Ticket.", "sample_q2": "Claude Max verlangt beim Anmelden, dass ich mein Konto bestätige. Könnt ihr euch darum kümmern?", "sample_a2": "Wir haben die Bestätigung auf deinem Gerät erneut durchgeführt, jetzt funktioniert alles wieder. Wir schließen das Ticket vorerst – melde dich jederzeit, falls etwas ist.", "tab_balance": "Guthaben", "tab_api": "API", "w_note_plain": "Wähl beim Bestellen oder Verlängern „Guthaben“, dann wird von hier abgebucht.", "w_note_credit": "Reicht dein Guthaben nicht, kannst du Maschinen über deinen Kreditrahmen starten. Offene Beträge musst du innerhalb von {days} Tagen ausgleichen.", "w_debt": "Offen sind {amount}. Bitte lade bis {date} auf.", "w_overdue": "Die offenen {amount} waren am {date} fällig. Bis sie beglichen sind, kannst du keine Maschinen starten oder verlängern; laufende Maschinen bleiben in Betrieb.", "w_topup": "Weiter zur Zahlung", "w_topup_go": "{amount} bezahlen", "w_note_alipay": "Alipay bucht in Yuan ab, zum Kurs 1 US$ = {rate} ¥.", "w_note_usdt": "Du zahlst den Dollarbetrag in USDT. Das Netzwerk wählst du auf der Zahlungsseite.", "w_custom": "Anderer Betrag", "w_paid": "Deine Aufladung ist da, dein Guthaben ist aktuell.", "w_waiting": "Wir bestätigen gerade deine Zahlung. Sobald sie da ist, aktualisiert sich dein Guthaben von selbst – du kannst die Seite schon verlassen.", "w_dev": "Zahlung simulieren (Entwicklungsmodus)", "k_topup": "Aufladung", "k_charge": "Abbuchung", "k_refund": "Erstattung", "k_adjust": "Korrektur", "t_order": "Bestellung {no}", "more": "Ältere Buchungen anzeigen", "sample_adjust": "Gutschrift für eine Netzwerkstörung", "sample_key": "CI-Build-Server", "api_apply": "Antrag senden", "api_rejected": "Dein letzter Antrag wurde nicht freigegeben. Du kannst ihn mit mehr Details erneut stellen.", "api_review_note": "Hinweis von uns: {note}", "vol_0": "1–5 Maschinen", "vol_1": "6–20 Maschinen", "vol_2": "21–100 Maschinen", "vol_3": "Über 100", "scope_read": "Lesen", "scope_read_sub": "Konto, Konfigurationen, Bestellungen und Geräte abfragen, ohne Passwörter", "scope_trade": "Bestellen", "scope_trade_sub": "Zusätzlich bestellen, verlängern und Verbindungsdaten lesen", "key_meta": "Angelegt am {created} · {used}", "key_used": "zuletzt genutzt am {time} von {ip}", "key_unused": "noch nicht genutzt", "key_ips": "IP-Freigabeliste: {ips}", "key_any_ip": "Jede IP-Adresse", "key_create": "Schlüssel anlegen", "key_revoke": "Widerrufen", "key_revoke_confirm": "Programme mit diesem Schlüssel funktionieren danach sofort nicht mehr. Widerrufen?", "key_done": "Ich habe ihn gespeichert", "keys_left": "Noch {n} möglich", "err_bad_amount": "Gib einen ganzen Dollarbetrag zwischen 10 und 10.000 ein.", "err_insufficient_funds": "Guthaben und verfügbarer Kreditrahmen reichen für diese Bestellung nicht. Lade auf oder wähl eine andere Zahlungsart.", "err_account_overdue": "Dein offener Betrag ist überfällig. Lade auf, um wieder Maschinen zu starten oder zu verlängern.", "err_use_case_short": "Beschreib bitte etwas genauer, wofür du die API nutzen willst (mindestens 20 Zeichen).", "err_already_applied": "Du hast schon einen Antrag gestellt. Wir melden uns per E-Mail.", "err_api_closed": "Im Moment nehmen wir keine neuen API-Anträge an.", "err_api_suspended": "Der API-Zugang deines Kontos ist gesperrt. Bitte wende dich an den Support.", "err_api_not_approved": "Der API-Zugang ist noch nicht freigegeben.", "err_too_many_keys": "Du hast die Höchstzahl an Schlüsseln erreicht. Widerrufe einen, den du nicht mehr brauchst.", "err_key_name": "Gib dem Schlüssel einen Namen.", "err_bad_ip": "Die IP-Freigabeliste enthält eine Adresse, die wir nicht lesen können. Prüf das Format.", "autorenew_on": "Automatische Verlängerung einschalten", "autorenew_off": "Automatische Verlängerung ausschalten", "autorenew_note": "Automatische Verlängerung ist an: 2 Tage vor Ablauf verlängern wir um 1 Monat aus deinem Guthaben. Reicht es nicht, schreiben wir dir.", "self_title": "Wartung", "self_reboot": "Neu starten", "self_reset": "Zurücksetzen", "self_reset_close": "Abbrechen", "self_idle": "Hängt der Mac oder kommst du nicht mehr drauf, kannst du ihn hier selbst neu starten.", "self_reboot_running": "Wird neu gestartet. In etwa 2 Minuten kannst du dich wieder verbinden.", "self_reset_running": "Wird zurückgesetzt, das dauert etwa 10 Minuten. Die Verbindungspasswörter ändern sich; wir schicken dir eine E-Mail, sobald es fertig ist.", "self_done_reboot": "Neu gestartet: {time}.", "self_done_reset": "Zurückgesetzt: {time}. Die Verbindungspasswörter sind neu.", "self_failed": "Was du am {time} gestartet hast, ist nicht fertig geworden. Wir sind informiert und kümmern uns darum.", "self_offline": "Dieser Mac ist gerade nicht erreichbar, wir sind bereits informiert. Sobald er wieder da ist, wird die Ausfallzeit automatisch deiner Miete gutgeschrieben.", "self_unavailable": "Neustart und Zurücksetzen in Eigenregie gehen bei diesem Mac noch nicht. Eröffne bei Bedarf ein Ticket.", "self_old": "Das Verwaltungsprogramm wird gerade aktualisiert. Versuch es in ein paar Minuten noch einmal.", "reset_warn": "Beim Zurücksetzen wird dein Benutzerkonto auf diesem Mac samt allen Dateien und App-Einstellungen gelöscht und durch ein ganz neues ersetzt. Auch Anmelde- und Fernzugriffspasswörter ändern sich. Das lässt sich nicht rückgängig machen – sichere vorher alles, was du brauchst. macOS und die vorinstallierten Apps bleiben erhalten.", "reset_erase": "Alles löschen und zurücksetzen", "reboot_confirm": "Diesen Mac jetzt neu starten? Alles, was gerade läuft, wird beendet.", "comp_line": "{time}: etwa {minutes} Minuten offline – deiner Miete wurden {hours} Stunden gutgeschrieben.", "comp_manual": "{time}: deiner Miete wurden {hours} Stunden gutgeschrieben.", "receipt": "Quittung", "bill_saved": "Gespeichert. Neue Quittungen zeigen diese Angaben.", "err_captcha_failed": "Die Sicherheitsprüfung hat nicht geklappt. Bitte versuch es noch einmal.", "err_machine_offline": "Dieser Mac ist gerade nicht erreichbar und kann den Befehl nicht ausführen. Wir sind bereits informiert.", "err_job_running": "Der letzte Neustart oder das letzte Zurücksetzen läuft noch. Bitte warte einen Moment.", "err_locked": "Diese Miete ist abgelaufen. Verlängere sie zuerst.", "err_inactive": "Dieses Gerät ist nicht aktiv.", "err_no_agent": "Dieser Mac unterstützt das nicht in Eigenregie. Bitte eröffne ein Ticket.", "err_agent_old": "Das Verwaltungsprogramm wird gerade aktualisiert. Versuch es in ein paar Minuten noch einmal.", "err_webhook_https_only": "Die Webhook-URL muss mit https:// beginnen.", "err_webhook_bad_url": "Diese URL kann nicht als Webhook verwendet werden.", "err_webhook_private_address": "Die Webhook-URL muss auf eine öffentliche Adresse zeigen, nicht auf eine private oder lokale.", "err_webhook_unresolvable": "Dieser Hostname lässt sich nicht auflösen. Prüfe die URL.", "err_webhook_limit": "Du kannst höchstens 5 Endpunkte haben. Lösche zuerst einen.", "wh_all": "Alle Ereignisse", "wh_all_sub": "Auch künftig hinzukommende", "wh_add": "Hinzufügen", "wh_test": "Test senden", "wh_delete": "Löschen", "wh_enable": "Wieder einschalten", "wh_last_ok": "Zuletzt zugestellt: {time}", "wh_never": "Noch nichts zugestellt", "wh_fail": "Letzter Fehler: {error}", "wh_off": "Ausgeschaltet: {why}", "wh_left": "Noch {n} möglich", "wh_test_sent": "Testereignis gesendet. Es kommt in wenigen Sekunden an.", "wh_delete_confirm": "Diesen Endpunkt löschen? Er bekommt dann keine Ereignisse mehr.", "wh_secret_title": "Signaturgeheimnis", "wh_secret_note": "Es wird nur dieses eine Mal vollständig angezeigt – kopiere es jetzt. Damit prüfst du den Header Macyun-Signature jeder Anfrage.", "ev_order_paid": "Bestellung bezahlt", "ev_device_ready": "Maschine bereit", "ev_device_renewed": "Miete verlängert", "ev_device_expiring": "Läuft bald ab (7, 3 und 1 Tag vorher)", "ev_device_expired": "Miete abgelaufen", "ev_device_released": "Maschine zurückgenommen", "ev_device_compensated": "Ausfall gutgeschrieben", "ev_device_reset": "Zurücksetzen fertig", "ev_order_refunded": "Bestellung erstattet", "otp_note": "Für dieses Konto ist die Zwei-Faktor-Anmeldung aktiv. Gib den 6-stelligen Code aus deiner Authenticator-App ein – oder einen deiner Wiederherstellungscodes, falls du dein Handy nicht zur Hand hast.", "err_otp_required": "Gib deinen Zwei-Faktor-Code ein.", "err_bad_otp": "Der Code stimmt nicht oder wurde schon verwendet. Gib den neuesten 6-stelligen Code aus deiner Authenticator-App ein oder einen Wiederherstellungscode, den du noch nicht benutzt hast."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/de/account/';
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
      if (!live) { location.href = '/de/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Hauptnavigation\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/de/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menü\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/de/mac-mini/\">Mac mini</a>\n<a href=\"/de/mac-studio/\">Mac Studio</a>\n<a href=\"/de/hosting/\">Colocation</a>\n<a href=\"/de/cards/\">Claude-Aktivierung<span class=\"gn-new\">Neu</span></a>\n<a href=\"/de/partners/\">Partner</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/de/account/\">Meine Geräte</a>\n<a class=\"gn-login\" href=\"/de/login/\">Anmelden</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Kontomenü\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/de/account/?tab=overview\">Kontoübersicht</a>\n<a href=\"/de/account/?tab=devices\">Meine Geräte</a>\n<a href=\"/de/account/?tab=orders\">Bestellverlauf</a>\n<a href=\"/de/account/?tab=orders#cards\">Bestellungen von Abos & Karten</a>\n<a href=\"/de/account/?tab=balance\">Saldo</a>\n<a href=\"/de/account/?tab=tickets\">Tickets</a>\n<a href=\"/de/account/?tab=settings\">Kontoeinstellungen</a>\n<button type=\"button\" class=\"gn-out\">Abmelden</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Deutsch <span class=\"vh\">Sprache wählen</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Support über Telegram kontaktieren\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Support</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Konto</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-Mail</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Passwort</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 Ziffern oder ein Wiederherstellungscode\">\n<label for=\"login-otp\">Zwei-Faktor-Code</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Auf diesem Gerät angemeldet bleiben</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">Passwort vergessen?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Gib die E-Mail-Adresse ein, mit der du dich registriert hast. Wir schicken dir einen Code, mit dem du ein neues Passwort festlegst.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-Mail</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 Ziffern\">\n<label for=\"reset-code\">Bestätigungscode</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Bestätigungscode</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"Mindestens 8 Zeichen, mit Buchstaben und Ziffern\">\n<label for=\"reset-pw\">Neues Passwort</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 Ziffern oder ein Wiederherstellungscode\">\n<label for=\"reset-otp\">Zwei-Faktor-Code</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Zurück zur Anmeldung</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">Noch kein Konto? <a href=\"/de/register/\">Jetzt erstellen ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Brotkrumen-Navigation\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/de/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Anmelden</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Mieten</p><a href=\"/de/mac-mini/\">Mac mini</a><a href=\"/de/mac-studio/\">Mac Studio</a><a href=\"/de/configure/mac-mini/\">Konfigurieren</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/de/hosting/\">Colocation</a><a href=\"/de/hosting/apply/\">Colocation anfragen</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Abos & Karten</p><a href=\"/de/cards/\">Alle Produkte</a><a href=\"/de/account/?tab=orders#cards\">Meine Bestellungen</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Konto</p><a href=\"/de/account/\">Meine Geräte</a><a href=\"/de/login/\">Anmelden</a><a href=\"/de/register/\">Konto erstellen</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Support</p><a href=\"/de/support/\">Support</a><a href=\"/de/support/\">Verbindungsanleitungen</a><a href=\"/de/support/\">Kontakt</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/de/developers/\">API-Dokumentation</a><a href=\"/de/partners/\">Partner</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Rechtliches</p><a href=\"/de/legal/terms/\">Nutzungsbedingungen</a><a href=\"/de/legal/privacy/\">Datenschutzerklärung</a><a href=\"/de/legal/refund/\">Erstattungsregeln</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun ist ein unabhängiges Unternehmen. Es besteht keine Verbindung zu Apple, OpenAI, Anthropic, Google oder anderen auf dieser Website genannten Marken; MacYun wird von ihnen weder unterstützt noch gesponsert. Produktnamen und Marken gehören ihren jeweiligen Inhabern.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Deutsch <span class=\"vh\">Sprache wählen</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();