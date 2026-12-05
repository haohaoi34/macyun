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
    const L = {"lang": "fr", "money": "{n} $ US", "sep": " ", "dec": ",", "tab1": "Mes appareils", "tab2": "Historique des commandes", "tab3": "Réglages du compte", "st_delivered": "Livré", "st_unpaid": "À payer", "st_cancelled": "Annulée", "pay_none": "Non payée", "act_pay": "Payer", "act_progress": "Voir le suivi", "act_reorder": "Commander à nouveau", "show": "Afficher", "hide": "Masquer", "copy": "Copier", "copied": "Copié", "code_get": "Recevoir le code", "err_generic": "Un problème est survenu. Réessayez dans quelques instants.", "err_network": "Connexion impossible. Vérifiez votre réseau et réessayez.", "err_bad_request": "Certaines informations sont incorrectes. Vérifiez-les et réessayez.", "err_bad_email": "Saisissez une adresse e-mail valide.", "err_bad_login": "Adresse e-mail ou mot de passe incorrect.", "err_disabled": "Ce compte a été désactivé. Contactez le support.", "err_too_many": "Trop de tentatives. Patientez quelques minutes avant de réessayer.", "err_code_wrong": "Ce code n’est pas le bon.", "err_code_expired": "Ce code a expiré. Demandez-en un nouveau.", "err_code_format": "Saisissez le code à 6 chiffres reçu par e-mail.", "err_email_taken": "Cette adresse e-mail est déjà inscrite. Vous pouvez vous connecter.", "err_weak_password": "Le mot de passe doit comporter au moins 8 caractères, avec des lettres et des chiffres.", "err_pw_mismatch": "Les deux mots de passe ne correspondent pas.", "err_bad_password": "Le mot de passe actuel est incorrect.", "err_agree": "Veuillez d’abord accepter les Conditions d’utilisation, la Politique de remboursement et la Politique de confidentialité.", "err_agree_terms": "Veuillez d’abord accepter les Conditions d’utilisation et la Politique de confidentialité.", "err_fill": "Merci de remplir tous les champs.", "err_login_required": "Connectez-vous d’abord.", "err_pay_unavailable": "Le paiement est momentanément indisponible. Réessayez plus tard ou contactez le support.", "err_too_many_unpaid": "Vous avez trop de commandes impayées. Réglez-en ou annulez-en d’abord quelques-unes.", "err_bad_pay_method": "Ce moyen de paiement est momentanément indisponible. Choisissez-en un autre.", "err_not_unpaid": "Cette commande n’est plus en attente de paiement. Actualisez la page.", "err_cannot_renew": "Cet appareil ne peut pas être renouvelé pour le moment. Contactez le support.", "err_not_found": "Élément introuvable. Actualisez la page.", "submitting": "Envoi…", "loading": "Chargement…", "login_title": "Connexion", "login_sub": "Gérez vos appareils et vos commandes.", "sign_in": "Se connecter", "register": "Créer un compte", "renew": "Renouveler", "reset_title": "Réinitialiser le mot de passe", "reset_sub": "Choisissez un nouveau mot de passe grâce à un code envoyé par e-mail.", "signing_in": "Connexion…", "reset_go": "Réinitialiser et se connecter", "code_again": "Renvoyer ({n} s)", "code_sent_to": "Un code a été envoyé à {email}. Il est valable 10 minutes.", "st_running": "En service", "st_preorder": "Précommandé", "st_expired": "Expiré", "st_refunded": "Remboursé", "act_view": "Voir", "row_ip": "Adresse IP dédiée", "row_ssh_user": "Identifiant SSH", "row_ssh_password": "Mot de passe SSH", "row_ssh": "Commande SSH", "row_uu_code": "Code de l’appareil UU Remote", "row_uu_password": "Mot de passe UU Remote", "row_sun_id": "Identifiant Sunlogin", "row_sun_code": "Code d’accès Sunlogin", "ai_active": "Actif", "ai_pending": "Activation en cours", "pending_note": "Paiement reçu. Cette configuration n’est pas en stock pour le moment : elle sera mise en service au plus tard le {time}. Ses informations de connexion s’afficheront alors ici, et nous vous préviendrons par e-mail.", "expired_note": "Votre location a pris fin le {date}. Renouvelez pendant la période de conservation des données pour tout retrouver tel quel.", "order_line": "Commande {no}", "dates": "Livré le {start} · Expire le {end}", "dc_tw": "Centre de données à Phnom Penh", "renew_close": "Fermer", "renew_go": "Payer {total}", "renew_note": "Ajoute {months} à partir de la date d’échéance actuelle. La machine et vos données restent inchangées.", "renew_tag": "Renouvellement", "pw_saved": "Mot de passe modifié. Vous avez été déconnecté de vos autres appareils.", "tab_tickets": "Tickets", "new_ticket": "Nouveau ticket", "cancel": "Annuler", "no_device": "Ne concerne pas un appareil précis", "no_device_sub": "Compte, paiement ou autre", "cat_connect": "Connexion impossible", "cat_network": "Réseau et débit", "cat_hardware": "Panne matérielle ou système", "cat_ai": "Abonnement IA", "cat_billing": "Facturation et renouvellement", "cat_other": "Autre sujet", "st_t_open": "En cours", "st_t_answered": "Répondu", "st_t_closed": "Fermé", "ticket_meta": "Ticket {no} · mis à jour {time}", "who_me": "Vous", "who_staff": "Assistance MacYun", "colon": " : ", "view_thread": "Voir l’échange", "hide_thread": "Masquer", "reply_label": "Réponse", "reply_hint": "Ajoutez des précisions ou répondez aux questions de l’assistance", "reply_send": "Envoyer la réponse", "close_ticket": "Fermer le ticket", "closed_note": "Ce ticket est fermé. Si le problème revient, répondez simplement ci-dessous : le ticket sera rouvert.", "ticket_send": "Envoyer le ticket", "ticket_sent": "Votre ticket est bien envoyé. Nous vous préviendrons par e-mail dès que nous aurons répondu ; vous pouvez aussi revenir ici à tout moment.", "err_ticket_short": "Décrivez le problème un peu plus précisément.", "err_ticket_cat": "Choisissez le type de problème.", "err_too_many_tickets": "Vous avez trop de tickets ouverts. Fermez d’abord ceux qui sont résolus.", "sample_q1": "Depuis ce matin, SSH est lent et les téléchargements plafonnent à environ la moitié du débit habituel.", "sample_a1": "Nous avons trouvé : une liaison en amont du datacenter était saturée ce matin, tout est rentré dans l’ordre. Pouvez-vous refaire un test ? Si c’est encore lent, répondez simplement à ce ticket.", "sample_q2": "Claude Max me demande de vérifier mon compte à la connexion. Pouvez-vous vous en occuper ?", "sample_a2": "Nous avons refait la vérification sur votre machine, tout fonctionne de nouveau. Nous fermons ce ticket pour l’instant ; répondez quand vous voulez en cas de besoin.", "tab_balance": "Solde", "tab_api": "API", "w_note_plain": "Choisissez « Solde du compte » au moment de commander ou de renouveler : le montant est débité d’ici.", "w_note_credit": "Si votre solde ne suffit pas, vous pouvez lancer des machines grâce à votre découvert autorisé. Le montant dû doit être réglé sous {days} jours.", "w_debt": "Vous devez {amount}. Merci de recharger avant le {date}.", "w_overdue": "Les {amount} que vous devez étaient à régler le {date}. Tant qu’ils ne sont pas réglés, vous ne pouvez ni lancer ni renouveler de machines ; celles que vous utilisez continuent de fonctionner.", "w_topup": "Passer au paiement", "w_topup_go": "Payer {amount}", "w_note_alipay": "Alipay débite en yuans au taux de 1 $ US = {rate} ¥.", "w_note_usdt": "Vous réglez en USDT le montant en dollars. Le réseau se choisit sur la page de paiement.", "w_custom": "Autre montant", "w_paid": "Votre recharge est arrivée et votre solde est à jour.", "w_waiting": "Paiement en cours de confirmation. Le solde se mettra à jour tout seul à réception, vous pouvez quitter cette page.", "w_dev": "Simuler le paiement (développement)", "k_topup": "Recharge", "k_charge": "Débit", "k_refund": "Remboursement", "k_adjust": "Ajustement", "t_order": "Commande {no}", "more": "Afficher les mouvements précédents", "sample_adjust": "Geste commercial après une panne réseau", "sample_key": "Serveur de CI", "api_apply": "Envoyer la demande", "api_rejected": "Votre dernière demande n’a pas été acceptée. Vous pouvez la renouveler en donnant plus de détails.", "api_review_note": "Le mot de notre équipe : {note}", "vol_0": "1 à 5 machines", "vol_1": "6 à 20 machines", "vol_2": "21 à 100 machines", "vol_3": "Plus de 100", "scope_read": "Lecture seule", "scope_read_sub": "Consulte le compte, les configurations, les commandes et les appareils, sans les mots de passe", "scope_trade": "Commande", "scope_trade_sub": "Peut aussi commander, renouveler et lire les informations de connexion", "key_meta": "Créée le {created} · {used}", "key_used": "dernière utilisation le {time} depuis {ip}", "key_unused": "jamais utilisée", "key_ips": "IP autorisées : {ips}", "key_any_ip": "Toutes les IP", "key_create": "Créer la clé", "key_revoke": "Révoquer", "key_revoke_confirm": "Les programmes qui utilisent cette clé cesseront de fonctionner immédiatement. La révoquer ?", "key_done": "Je l’ai enregistrée", "keys_left": "Encore {n} possibles", "err_bad_amount": "Saisissez un montant entier entre 10 et 10 000 dollars.", "err_insufficient_funds": "Votre solde et votre crédit disponible ne couvrent pas cette commande. Rechargez ou choisissez un autre mode de paiement.", "err_account_overdue": "Votre impayé a dépassé son échéance. Rechargez pour pouvoir à nouveau lancer ou renouveler des machines.", "err_use_case_short": "Précisez un peu plus l’usage prévu (20 caractères au moins).", "err_already_applied": "Vous avez déjà envoyé une demande. Nous vous répondrons par e-mail.", "err_api_closed": "Nous n’acceptons pas de nouvelles demandes d’accès API pour le moment.", "err_api_suspended": "L’accès API de votre compte est suspendu. Contactez l’assistance.", "err_api_not_approved": "L’accès à l’API n’est pas encore validé.", "err_too_many_keys": "Vous avez atteint le nombre maximal de clés. Révoquez-en une que vous n’utilisez plus.", "err_key_name": "Donnez un nom à la clé.", "err_bad_ip": "La liste d’IP contient une adresse illisible. Vérifiez le format.", "autorenew_on": "Activer le renouvellement automatique", "autorenew_off": "Désactiver le renouvellement automatique", "autorenew_note": "Le renouvellement automatique est activé : 2 jours avant la fin, nous renouvelons 1 mois avec votre solde. S’il ne suffit pas, nous vous prévenons par e-mail.", "self_title": "Maintenance", "self_reboot": "Redémarrer", "self_reset": "Réinitialiser", "self_reset_close": "Annuler", "self_idle": "Si le Mac se fige ou si vous ne parvenez plus à vous connecter, redémarrez-le vous-même ici.", "self_reboot_running": "Redémarrage en cours. Vous pourrez vous reconnecter dans 2 minutes environ.", "self_reset_running": "Réinitialisation en cours, environ 10 minutes. Les mots de passe de connexion vont changer ; nous vous préviendrons par e-mail une fois terminé.", "self_done_reboot": "Redémarré le {time}.", "self_done_reset": "Réinitialisé le {time}. Les mots de passe de connexion sont nouveaux.", "self_failed": "L’opération lancée le {time} n’a pas abouti. Nous avons été prévenus et nous nous en occupons.", "self_offline": "Ce Mac est injoignable pour le moment et nous avons été prévenus. Dès son retour, la durée d’interruption sera ajoutée automatiquement à votre location.", "self_unavailable": "Le redémarrage et la réinitialisation en libre-service ne sont pas encore disponibles sur ce Mac. Ouvrez un ticket si besoin.", "self_old": "L’agent de gestion est en cours de mise à jour. Réessayez dans quelques minutes.", "reset_warn": "La réinitialisation supprime votre compte utilisateur sur ce Mac, avec tous ses fichiers et réglages d’apps, et le remplace par un compte entièrement neuf. Les mots de passe de connexion et d’accès à distance changent aussi. C’est irréversible : sauvegardez d’abord ce dont vous avez besoin. macOS et les apps préinstallées sont conservés.", "reset_erase": "Tout effacer et réinitialiser", "reboot_confirm": "Redémarrer ce Mac maintenant ? Tout ce qui est en cours sera fermé.", "comp_line": "{time} : hors ligne environ {minutes} minutes ; {hours} heures ajoutées à votre location.", "comp_manual": "{time} : {hours} heures ajoutées à votre location.", "receipt": "Reçu", "bill_saved": "Enregistré. Les prochains reçus afficheront ces coordonnées.", "err_captcha_failed": "La vérification de sécurité a échoué. Veuillez réessayer.", "err_machine_offline": "Ce Mac est injoignable pour le moment et ne peut pas exécuter la commande. Nous avons été prévenus.", "err_job_running": "Le dernier redémarrage ou la dernière réinitialisation n’est pas encore terminé. Patientez un instant.", "err_locked": "Cette location est terminée. Renouvelez-la d’abord.", "err_inactive": "Cet appareil n’est pas actif.", "err_no_agent": "Ce Mac ne propose pas le libre-service. Ouvrez un ticket.", "err_agent_old": "L’agent de gestion est en cours de mise à jour. Réessayez dans quelques minutes.", "err_webhook_https_only": "L’URL du webhook doit commencer par https://.", "err_webhook_bad_url": "Cette URL ne peut pas servir de webhook.", "err_webhook_private_address": "L’URL du webhook doit pointer vers une adresse publique, pas une adresse privée ou locale.", "err_webhook_unresolvable": "Ce nom d’hôte ne se résout pas. Vérifiez l’URL.", "err_webhook_limit": "Vous pouvez avoir jusqu’à 5 endpoints. Supprimez-en un d’abord.", "wh_all": "Tous les événements", "wh_all_sub": "Y compris ceux ajoutés plus tard", "wh_add": "Ajouter", "wh_test": "Envoyer un test", "wh_delete": "Supprimer", "wh_enable": "Réactiver", "wh_last_ok": "Dernière livraison : {time}", "wh_never": "Rien de livré pour l’instant", "wh_fail": "Dernière erreur : {error}", "wh_off": "Désactivé : {why}", "wh_left": "Encore {n} possible(s)", "wh_test_sent": "Événement de test envoyé. Il arrive d’ici quelques secondes.", "wh_delete_confirm": "Supprimer cet endpoint ? Il ne recevra plus d’événements.", "wh_secret_title": "Secret de signature", "wh_secret_note": "C’est la seule fois où il s’affiche en entier : copiez-le maintenant. Il sert à vérifier l’en-tête Macyun-Signature de chaque requête.", "ev_order_paid": "Commande payée", "ev_device_ready": "Machine prête", "ev_device_renewed": "Location renouvelée", "ev_device_expiring": "Échéance proche (7, 3 et 1 jour avant)", "ev_device_expired": "Location terminée", "ev_device_released": "Machine reprise", "ev_device_compensated": "Compensation de panne", "ev_device_reset": "Réinitialisation terminée", "ev_order_refunded": "Commande remboursée", "otp_note": "Ce compte utilise la validation en deux étapes. Saisissez le code à 6 chiffres de votre application d'authentification, ou l'un de vos codes de secours si vous n'avez pas votre téléphone.", "err_otp_required": "Saisissez votre code de validation en deux étapes.", "err_bad_otp": "Ce code est incorrect ou a déjà été utilisé. Saisissez le dernier code à 6 chiffres de votre application d'authentification, ou un code de secours encore inutilisé."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/fr/account/';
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
      if (!live) { location.href = '/fr/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Navigation principale\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/fr/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menu\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/fr/mac-mini/\">Mac mini</a>\n<a href=\"/fr/mac-studio/\">Mac Studio</a>\n<a href=\"/fr/hosting/\">Colocation</a>\n<a href=\"/fr/cards/\">Activation Claude<span class=\"gn-new\">Nouveau</span></a>\n<a href=\"/fr/partners/\">Partenaires</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/fr/account/\">Mes appareils</a>\n<a class=\"gn-login\" href=\"/fr/login/\">Se connecter</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Menu du compte\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/fr/account/?tab=overview\">Vue d'ensemble du compte</a>\n<a href=\"/fr/account/?tab=devices\">Mes appareils</a>\n<a href=\"/fr/account/?tab=orders\">Historique des commandes</a>\n<a href=\"/fr/account/?tab=orders#cards\">Commandes d’abonnements et de cartes</a>\n<a href=\"/fr/account/?tab=balance\">Solde</a>\n<a href=\"/fr/account/?tab=tickets\">Tickets</a>\n<a href=\"/fr/account/?tab=settings\">Réglages du compte</a>\n<button type=\"button\" class=\"gn-out\">Se déconnecter</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Français <span class=\"vh\">Choisir la langue</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Contacter l’assistance sur Telegram\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Assistance</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Compte</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-mail</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Mot de passe</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 chiffres ou un code de secours\">\n<label for=\"login-otp\">Code de validation en deux étapes</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Rester connecté sur cet appareil</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">Mot de passe oublié ?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Saisissez l’adresse e-mail de votre compte : nous vous enverrons un code pour choisir un nouveau mot de passe.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-mail</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 chiffres\">\n<label for=\"reset-code\">Code de vérification</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Code de vérification</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"8 caractères minimum, avec des lettres et des chiffres\">\n<label for=\"reset-pw\">Nouveau mot de passe</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 chiffres ou un code de secours\">\n<label for=\"reset-otp\">Code de validation en deux étapes</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Retour à la connexion</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">Pas encore de compte ? <a href=\"/fr/register/\">Créez-en un ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Fil d’Ariane\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/fr/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Se connecter</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Louer</p><a href=\"/fr/mac-mini/\">Mac mini</a><a href=\"/fr/mac-studio/\">Mac Studio</a><a href=\"/fr/configure/mac-mini/\">Configurer</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/fr/hosting/\">Colocation</a><a href=\"/fr/hosting/apply/\">Demander une colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Abonnements et cartes</p><a href=\"/fr/cards/\">Tous les produits</a><a href=\"/fr/account/?tab=orders#cards\">Mes commandes</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Compte</p><a href=\"/fr/account/\">Mes appareils</a><a href=\"/fr/login/\">Se connecter</a><a href=\"/fr/register/\">Créer un compte</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Assistance</p><a href=\"/fr/support/\">Assistance</a><a href=\"/fr/support/\">Guides de connexion</a><a href=\"/fr/support/\">Nous contacter</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/fr/developers/\">Documentation de l’API</a><a href=\"/fr/partners/\">Partenaires</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Mentions légales</p><a href=\"/fr/legal/terms/\">Conditions d’utilisation</a><a href=\"/fr/legal/privacy/\">Politique de confidentialité</a><a href=\"/fr/legal/refund/\">Politique de remboursement</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun est une entreprise indépendante. Elle n’est ni affiliée à Apple, OpenAI, Anthropic, Google ou toute autre marque citée sur ce site, ni approuvée ou sponsorisée par celles-ci. Les noms de produits et les marques appartiennent à leurs propriétaires respectifs.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Français <span class=\"vh\">Choisir la langue</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();