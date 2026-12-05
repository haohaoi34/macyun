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
    location.href = '/fr/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
    const L = {"lang": "fr", "money": "{n} $ US", "sep": " ", "dec": ",", "tab1": "Mes appareils", "tab2": "Historique des commandes", "tab3": "Réglages du compte", "st_delivered": "Livré", "st_unpaid": "À payer", "st_cancelled": "Annulée", "pay_none": "Non payée", "act_pay": "Payer", "act_progress": "Voir le suivi", "act_reorder": "Commander à nouveau", "show": "Afficher", "hide": "Masquer", "copy": "Copier", "copied": "Copié", "code_get": "Recevoir le code", "err_generic": "Un problème est survenu. Réessayez dans quelques instants.", "err_network": "Connexion impossible. Vérifiez votre réseau et réessayez.", "err_bad_request": "Certaines informations sont incorrectes. Vérifiez-les et réessayez.", "err_bad_email": "Saisissez une adresse e-mail valide.", "err_bad_login": "Adresse e-mail ou mot de passe incorrect.", "err_disabled": "Ce compte a été désactivé. Contactez le support.", "err_too_many": "Trop de tentatives. Patientez quelques minutes avant de réessayer.", "err_code_wrong": "Ce code n’est pas le bon.", "err_code_expired": "Ce code a expiré. Demandez-en un nouveau.", "err_code_format": "Saisissez le code à 6 chiffres reçu par e-mail.", "err_email_taken": "Cette adresse e-mail est déjà inscrite. Vous pouvez vous connecter.", "err_weak_password": "Le mot de passe doit comporter au moins 8 caractères, avec des lettres et des chiffres.", "err_pw_mismatch": "Les deux mots de passe ne correspondent pas.", "err_bad_password": "Le mot de passe actuel est incorrect.", "err_agree": "Veuillez d’abord accepter les Conditions d’utilisation, la Politique de remboursement et la Politique de confidentialité.", "err_agree_terms": "Veuillez d’abord accepter les Conditions d’utilisation et la Politique de confidentialité.", "err_fill": "Merci de remplir tous les champs.", "err_login_required": "Connectez-vous d’abord.", "err_pay_unavailable": "Le paiement est momentanément indisponible. Réessayez plus tard ou contactez le support.", "err_too_many_unpaid": "Vous avez trop de commandes impayées. Réglez-en ou annulez-en d’abord quelques-unes.", "err_bad_pay_method": "Ce moyen de paiement est momentanément indisponible. Choisissez-en un autre.", "err_not_unpaid": "Cette commande n’est plus en attente de paiement. Actualisez la page.", "err_cannot_renew": "Cet appareil ne peut pas être renouvelé pour le moment. Contactez le support.", "err_not_found": "Élément introuvable. Actualisez la page.", "submitting": "Envoi…", "loading": "Chargement…", "login_title": "Connexion", "login_sub": "Gérez vos appareils et vos commandes.", "sign_in": "Se connecter", "register": "Créer un compte", "renew": "Renouveler", "reset_title": "Réinitialiser le mot de passe", "reset_sub": "Choisissez un nouveau mot de passe grâce à un code envoyé par e-mail.", "signing_in": "Connexion…", "reset_go": "Réinitialiser et se connecter", "code_again": "Renvoyer ({n} s)", "code_sent_to": "Un code a été envoyé à {email}. Il est valable 10 minutes.", "st_running": "En service", "st_preorder": "Précommandé", "st_expired": "Expiré", "st_refunded": "Remboursé", "act_view": "Voir", "row_ip": "Adresse IP dédiée", "row_ssh_user": "Identifiant SSH", "row_ssh_password": "Mot de passe SSH", "row_ssh": "Commande SSH", "row_uu_code": "Code de l’appareil UU Remote", "row_uu_password": "Mot de passe UU Remote", "row_sun_id": "Identifiant Sunlogin", "row_sun_code": "Code d’accès Sunlogin", "ai_active": "Actif", "ai_pending": "Activation en cours", "pending_note": "Paiement reçu. Cette configuration n’est pas en stock pour le moment : elle sera mise en service au plus tard le {time}. Ses informations de connexion s’afficheront alors ici, et nous vous préviendrons par e-mail.", "expired_note": "Votre location a pris fin le {date}. Renouvelez pendant la période de conservation des données pour tout retrouver tel quel.", "order_line": "Commande {no}", "dates": "Livré le {start} · Expire le {end}", "dc_tw": "Centre de données à Phnom Penh", "renew_close": "Fermer", "renew_go": "Payer {total}", "renew_note": "Ajoute {months} à partir de la date d’échéance actuelle. La machine et vos données restent inchangées.", "renew_tag": "Renouvellement", "pw_saved": "Mot de passe modifié. Vous avez été déconnecté de vos autres appareils.", "tab_tickets": "Tickets", "new_ticket": "Nouveau ticket", "cancel": "Annuler", "no_device": "Ne concerne pas un appareil précis", "no_device_sub": "Compte, paiement ou autre", "cat_connect": "Connexion impossible", "cat_network": "Réseau et débit", "cat_hardware": "Panne matérielle ou système", "cat_ai": "Abonnement IA", "cat_billing": "Facturation et renouvellement", "cat_other": "Autre sujet", "st_t_open": "En cours", "st_t_answered": "Répondu", "st_t_closed": "Fermé", "ticket_meta": "Ticket {no} · mis à jour {time}", "who_me": "Vous", "who_staff": "Assistance MacYun", "colon": " : ", "view_thread": "Voir l’échange", "hide_thread": "Masquer", "reply_label": "Réponse", "reply_hint": "Ajoutez des précisions ou répondez aux questions de l’assistance", "reply_send": "Envoyer la réponse", "close_ticket": "Fermer le ticket", "closed_note": "Ce ticket est fermé. Si le problème revient, répondez simplement ci-dessous : le ticket sera rouvert.", "ticket_send": "Envoyer le ticket", "ticket_sent": "Votre ticket est bien envoyé. Nous vous préviendrons par e-mail dès que nous aurons répondu ; vous pouvez aussi revenir ici à tout moment.", "err_ticket_short": "Décrivez le problème un peu plus précisément.", "err_ticket_cat": "Choisissez le type de problème.", "err_too_many_tickets": "Vous avez trop de tickets ouverts. Fermez d’abord ceux qui sont résolus.", "sample_q1": "Depuis ce matin, SSH est lent et les téléchargements plafonnent à environ la moitié du débit habituel.", "sample_a1": "Nous avons trouvé : une liaison en amont du datacenter était saturée ce matin, tout est rentré dans l’ordre. Pouvez-vous refaire un test ? Si c’est encore lent, répondez simplement à ce ticket.", "sample_q2": "ChatGPT Pro me demande de vérifier mon compte à la connexion. Pouvez-vous vous en occuper ?", "sample_a2": "Nous avons refait la vérification sur votre machine, tout fonctionne de nouveau. Nous fermons ce ticket pour l’instant ; répondez quand vous voulez en cas de besoin.", "tab_balance": "Solde", "tab_api": "API", "w_note_plain": "Choisissez « Solde du compte » au moment de commander ou de renouveler : le montant est débité d’ici.", "w_note_credit": "Si votre solde ne suffit pas, vous pouvez lancer des machines grâce à votre découvert autorisé. Le montant dû doit être réglé sous {days} jours.", "w_debt": "Vous devez {amount}. Merci de recharger avant le {date}.", "w_overdue": "Les {amount} que vous devez étaient à régler le {date}. Tant qu’ils ne sont pas réglés, vous ne pouvez ni lancer ni renouveler de machines ; celles que vous utilisez continuent de fonctionner.", "w_topup": "Passer au paiement", "w_topup_go": "Payer {amount}", "w_note_alipay": "Alipay débite en yuans au taux de 1 $ US = {rate} ¥.", "w_note_usdt": "Vous réglez en USDT le montant en dollars. Le réseau se choisit sur la page de paiement.", "w_custom": "Autre montant", "w_paid": "Votre recharge est arrivée et votre solde est à jour.", "w_waiting": "Paiement en cours de confirmation. Le solde se mettra à jour tout seul à réception, vous pouvez quitter cette page.", "w_dev": "Simuler le paiement (développement)", "k_topup": "Recharge", "k_charge": "Débit", "k_refund": "Remboursement", "k_adjust": "Ajustement", "t_order": "Commande {no}", "more": "Afficher les mouvements précédents", "sample_adjust": "Geste commercial après une panne réseau", "sample_key": "Serveur de CI", "api_apply": "Envoyer la demande", "api_rejected": "Votre dernière demande n’a pas été acceptée. Vous pouvez la renouveler en donnant plus de détails.", "api_review_note": "Le mot de notre équipe : {note}", "vol_0": "1 à 5 machines", "vol_1": "6 à 20 machines", "vol_2": "21 à 100 machines", "vol_3": "Plus de 100", "scope_read": "Lecture seule", "scope_read_sub": "Consulte le compte, les configurations, les commandes et les appareils, sans les mots de passe", "scope_trade": "Commande", "scope_trade_sub": "Peut aussi commander, renouveler et lire les informations de connexion", "key_meta": "Créée le {created} · {used}", "key_used": "dernière utilisation le {time} depuis {ip}", "key_unused": "jamais utilisée", "key_ips": "IP autorisées : {ips}", "key_any_ip": "Toutes les IP", "key_create": "Créer la clé", "key_revoke": "Révoquer", "key_revoke_confirm": "Les programmes qui utilisent cette clé cesseront de fonctionner immédiatement. La révoquer ?", "key_done": "Je l’ai enregistrée", "keys_left": "Encore {n} possibles", "err_bad_amount": "Saisissez un montant entier entre 10 et 10 000 dollars.", "err_insufficient_funds": "Votre solde et votre crédit disponible ne couvrent pas cette commande. Rechargez ou choisissez un autre mode de paiement.", "err_account_overdue": "Votre impayé a dépassé son échéance. Rechargez pour pouvoir à nouveau lancer ou renouveler des machines.", "err_use_case_short": "Précisez un peu plus l’usage prévu (20 caractères au moins).", "err_already_applied": "Vous avez déjà envoyé une demande. Nous vous répondrons par e-mail.", "err_api_closed": "Nous n’acceptons pas de nouvelles demandes d’accès API pour le moment.", "err_api_suspended": "L’accès API de votre compte est suspendu. Contactez l’assistance.", "err_api_not_approved": "L’accès à l’API n’est pas encore validé.", "err_too_many_keys": "Vous avez atteint le nombre maximal de clés. Révoquez-en une que vous n’utilisez plus.", "err_key_name": "Donnez un nom à la clé.", "err_bad_ip": "La liste d’IP contient une adresse illisible. Vérifiez le format.", "autorenew_on": "Activer le renouvellement automatique", "autorenew_off": "Désactiver le renouvellement automatique", "autorenew_note": "Le renouvellement automatique est activé : 2 jours avant la fin, nous renouvelons 1 mois avec votre solde. S’il ne suffit pas, nous vous prévenons par e-mail.", "self_title": "Maintenance", "self_reboot": "Redémarrer", "self_reset": "Réinitialiser", "self_reset_close": "Annuler", "self_idle": "Si le Mac se fige ou si vous ne parvenez plus à vous connecter, redémarrez-le vous-même ici.", "self_reboot_running": "Redémarrage en cours. Vous pourrez vous reconnecter dans 2 minutes environ.", "self_reset_running": "Réinitialisation en cours, environ 10 minutes. Les mots de passe de connexion vont changer ; nous vous préviendrons par e-mail une fois terminé.", "self_done_reboot": "Redémarré le {time}.", "self_done_reset": "Réinitialisé le {time}. Les mots de passe de connexion sont nouveaux.", "self_failed": "L’opération lancée le {time} n’a pas abouti. Nous avons été prévenus et nous nous en occupons.", "self_offline": "Ce Mac est injoignable pour le moment et nous avons été prévenus. Dès son retour, la durée d’interruption sera ajoutée automatiquement à votre location.", "self_unavailable": "Le redémarrage et la réinitialisation en libre-service ne sont pas encore disponibles sur ce Mac. Ouvrez un ticket si besoin.", "self_old": "L’agent de gestion est en cours de mise à jour. Réessayez dans quelques minutes.", "reset_warn": "La réinitialisation supprime votre compte utilisateur sur ce Mac, avec tous ses fichiers et réglages d’apps, et le remplace par un compte entièrement neuf. Les mots de passe de connexion et d’accès à distance changent aussi. C’est irréversible : sauvegardez d’abord ce dont vous avez besoin. macOS et les apps préinstallées sont conservés.", "reset_erase": "Tout effacer et réinitialiser", "reboot_confirm": "Redémarrer ce Mac maintenant ? Tout ce qui est en cours sera fermé.", "comp_line": "{time} : hors ligne environ {minutes} minutes ; {hours} heures ajoutées à votre location.", "comp_manual": "{time} : {hours} heures ajoutées à votre location.", "receipt": "Reçu", "bill_saved": "Enregistré. Les prochains reçus afficheront ces coordonnées.", "err_captcha_failed": "La vérification de sécurité a échoué. Veuillez réessayer.", "err_machine_offline": "Ce Mac est injoignable pour le moment et ne peut pas exécuter la commande. Nous avons été prévenus.", "err_job_running": "Le dernier redémarrage ou la dernière réinitialisation n’est pas encore terminé. Patientez un instant.", "err_locked": "Cette location est terminée. Renouvelez-la d’abord.", "err_inactive": "Cet appareil n’est pas actif.", "err_no_agent": "Ce Mac ne propose pas le libre-service. Ouvrez un ticket.", "err_agent_old": "L’agent de gestion est en cours de mise à jour. Réessayez dans quelques minutes.", "err_webhook_https_only": "L’URL du webhook doit commencer par https://.", "err_webhook_bad_url": "Cette URL ne peut pas servir de webhook.", "err_webhook_private_address": "L’URL du webhook doit pointer vers une adresse publique, pas une adresse privée ou locale.", "err_webhook_unresolvable": "Ce nom d’hôte ne se résout pas. Vérifiez l’URL.", "err_webhook_limit": "Vous pouvez avoir jusqu’à 5 endpoints. Supprimez-en un d’abord.", "wh_all": "Tous les événements", "wh_all_sub": "Y compris ceux ajoutés plus tard", "wh_add": "Ajouter", "wh_test": "Envoyer un test", "wh_delete": "Supprimer", "wh_enable": "Réactiver", "wh_last_ok": "Dernière livraison : {time}", "wh_never": "Rien de livré pour l’instant", "wh_fail": "Dernière erreur : {error}", "wh_off": "Désactivé : {why}", "wh_left": "Encore {n} possible(s)", "wh_test_sent": "Événement de test envoyé. Il arrive d’ici quelques secondes.", "wh_delete_confirm": "Supprimer cet endpoint ? Il ne recevra plus d’événements.", "wh_secret_title": "Secret de signature", "wh_secret_note": "C’est la seule fois où il s’affiche en entier : copiez-le maintenant. Il sert à vérifier l’en-tête Macyun-Signature de chaque requête.", "ev_order_paid": "Commande payée", "ev_device_ready": "Machine prête", "ev_device_renewed": "Location renouvelée", "ev_device_expiring": "Échéance proche (7, 3 et 1 jour avant)", "ev_device_expired": "Location terminée", "ev_device_released": "Machine reprise", "ev_device_compensated": "Compensation de panne", "ev_device_reset": "Réinitialisation terminée", "ev_order_refunded": "Commande remboursée", "otp_note": "Ce compte utilise la validation en deux étapes. Saisissez le code à 6 chiffres de votre application d'authentification, ou l'un de vos codes de secours si vous n'avez pas votre téléphone.", "err_otp_required": "Saisissez votre code de validation en deux étapes.", "err_bad_otp": "Ce code est incorrect ou a déjà été utilisé. Saisissez le dernier code à 6 chiffres de votre application d'authentification, ou un code de secours encore inutilisé.", "blurb_mini": "Puce M4, M6 ou M5 Pro au choix", "blurb_studio": "Puce M5 Max ou M5 Ultra au choix", "chip": "puce {c}", "tier": "{name} · formule à {usd} $", "tier_full": "{name} (formule à {usd} $)", "term1": "Mensuel", "term3": "Trimestriel", "term6": "Semestriel", "term12": "Annuel", "off": "−{p} %", "pay_alipay": "Alipay", "pay_alipay_sub": "Scannez le QR code ou payez dans l’app", "pay_wechat": "WeChat Pay", "pay_wechat_sub": "Scannez le QR code avec WeChat", "cpu": "CPU {n} cœurs", "gpu": "GPU {n} cœurs", "mem": "{n} Go de mémoire unifiée", "ssd": "SSD de {s}", "size_gb": "{n} Go", "size_tb": "{n} To", "months": "other={n} mois", "delta_plus": "+ {p}/mois", "delta_minus": "− {p}/mois", "from": "À partir de {p}/mois", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu}, ou plus", "variant": "{cpu}, {gpu}", "needs": "Nécessite le {gpu}", "none": "Aucun", "none_sub": "Sans option", "official": "Prix officiel : {p}/mois", "term_sub": "{months} · {tag}", "per_month_eq": "Soit {p}/mois", "short": "{chip} · {mem} · {ssd}", "line": "{chip}, {cpu}, {gpu}, {mem}, {ssd}. Hébergé dans notre datacenter à Phnom Penh, avec une ligne haut débit résidentielle et une IP dédiées.", "list_sep": ", ", "term_line": "{label} · {months}", "guard_title": "Garantie contre la suspension", "guard_sub": "Réservée à la programmation sur cette machine. En cas de suspension pendant l’abonnement, nous fournissons gratuitement un compte de même formule sous 48 heures.", "guard_name": "{name} avec garantie contre la suspension", "stock_in": "En stock · mise en service automatique après paiement", "stock_pre": "Précommande · prête sous 72 heures", "stock_unknown": "En stock : immédiat · Précommande : sous 72 heures", "cny": "{n} CNY", "pay_cny": "Vous payez {cny} par {method} · 1 USD = {rate} CNY", "pay_via": "Paiement par {method}", "notify_to": "Les avis et factures sont envoyés à l’adresse e-mail de votre compte, {email}.", "notify_account": "Les avis et factures sont envoyés à l’adresse e-mail de votre compte.", "promo_apply": "Appliquer", "promo_checking": "Vérification…", "promo_applied": "Code promo {code} appliqué", "promo_remove": "Retirer", "promo_row": "Code promo {code}", "promo_invalid": "Ce code n’est pas valide. Vérifiez-le et réessayez.", "promo_expired": "Ce code a expiré.", "promo_not_started": "Ce code n’est pas encore utilisable.", "promo_used_up": "Ce code a atteint son nombre maximal d’utilisations.", "promo_wrong_model": "Ce code ne s’applique pas à ce modèle.", "promo_min_months": "Ce code nécessite une durée de location plus longue.", "promo_new_only": "Ce code est réservé aux nouvelles locations, pas aux renouvellements.", "promo_already_used": "Vous avez déjà utilisé ce code.", "submit": "Commander et payer", "pay_usdt": "Cryptomonnaie", "pay_usdt_sub": "Payez en USDT sur le réseau de votre choix", "pay_balance": "Solde du compte", "pay_balance_sub": "{n} disponibles", "pay_usdt_line": "Réglez {usd} en USDT", "pay_balance_line": "{usd} débités du solde de votre compte", "member_row": "Votre remise client", "member_ai_row": "Votre remise sur les abonnements IA", "err_email_unavailable": "Cette adresse e-mail ne peut pas servir à acheter sans compte. Utilisez une autre adresse, ou connectez-vous pour commander.", "err_guest_unpaid": "Cette adresse e-mail a trop de commandes non payées. Réglez-les d’abord, ou attendez qu’elles soient annulées automatiquement.", "err_signed_in": "Vous êtes déjà connecté. Actualisez la page, puis commandez à nouveau.", "load_failed": "Impossible de charger les produits. Actualisez la page pour réessayer.", "empty": "Aucun produit disponible pour le moment", "st_in": "En stock", "st_pre": "Précommande", "st_out": "Épuisé", "cta_buy": "Acheter ›", "cta_view": "Voir ›", "sample_steam": "Steam Wallet Card (US)", "sample_steam_eu": "Steam Wallet Card (EU)", "sample_apple": "Apple Gift Card (US)", "sample_play": "Google Play Gift Card (US)", "sample_region": "Comptes américains uniquement", "sample_region_eu": "Comptes de la zone euro uniquement", "sample_intro": "Claude Pro pour une personne, acheté au mois.", "sample_how1": "Après le paiement, consultez votre code sur la page de la commande.", "sample_how2": "Suivez les indications de la page de la commande pour l’activer.", "sample_how3": "Un problème ? Contactez l’assistance en indiquant votre numéro de commande.", "eyebrow": "Abonnements et cartes", "eyebrow_no": "Commande {no}", "p_title_loading": "Chargement du produit.", "p_title_missing": "Produit introuvable.", "p_not_found": "Elle n’est peut-être plus en vente, ou le lien est incomplet.", "back_all": "Voir tous les produits ›", "balance_signin": "Disponible une fois connecté", "left_n": "En stock, plus que {n}", "st_in_long": "En stock, livrée dès le paiement", "st_pre_long": "Précommande, livrée sous {h} heures", "ship_now": "Livrée dès le paiement", "ship_pre": "Précommande, livrée sous {h} heures", "qty_hint": "Jusqu’à {n} unités par commande.", "submit_login": "Se connecter pour acheter", "err_not_for_sale": "Ce produit n’est plus en vente pour le moment. Actualisez la page pour voir les autres options.", "err_bad_quantity": "Cette quantité n’est pas possible. Faites un nouveau choix.", "err_over_limit": "Ce produit a une limite d’achat quotidienne et vous l’avez atteinte. Réessayez demain.", "err_out_of_stock": "Cette option vient d’être épuisée. Choisissez-en une autre.", "err_not_delivered": "Cette commande n’a pas encore été livrée.", "step_ship": "Livraison", "step_view": "Voir les codes", "state_wait": "Précommandée, livrée au plus tard le {time}", "state_ready": "Prêts à afficher", "state_shown": "Affichés", "title_sent": "Votre commande est disponible.", "sub_sent": "Vos codes sont prêts ; vous pouvez les afficher ci-dessous.", "sub_shown": "Vos codes sont ci-dessous. Utilisez-les rapidement.", "title_wait": "Paiement reçu : votre précommande est enregistrée.", "sub_wait": "{item} est en rupture de stock pour le moment et sera livré au plus tard le {time}. Nous vous préviendrons par e-mail dès que ce sera prêt.", "foot_wait": "Jusqu’à la livraison, vous pouvez demander à tout moment un remboursement intégral à l’assistance.", "sub_card_refunded": "Votre argent vous a été rendu. Notre e-mail indique où il a été reversé.", "copy_all": "Tout copier", "download": "Télécharger en fichier texte", "codes_note": "Si un code ne fonctionne pas, contactez l’assistance en indiquant le numéro de commande.", "reveal": "Afficher les codes", "card_view_codes": "Voir les codes", "badge_new": "Nouveau", "badge_hot": "Populaire", "badge_sale": "Offre", "badge_pick": "Recommandé", "sample_pro": "Abonnement individuel, acheté au mois", "sample_max5": "5 fois l’usage de Pro, par tranche de 5 heures et par semaine", "sample_max20": "10 fois l’usage hebdomadaire de Pro", "sample_m1": "1 mois", "sample_m3": "3 mois", "sample_m6": "6 mois", "sample_m12": "12 mois", "hl_label": "Points forts", "sample_hl1": "En stock, livré dès le paiement", "sample_hl2": "Au mois, aussi longtemps que nécessaire", "sample_hl3": "Paiement par Alipay ou USDT", "sample_body": "Claude Pro pour une personne, idéal si vous utilisez Claude tous les jours. Après le paiement, affichez votre code sur la page de la commande et utilisez-le sur votre propre compte en suivant les étapes indiquées.", "sample_note1": "Réservé aux comptes personnels. Avant d’utiliser le code, vérifiez que vous êtes connecté au compte à mettre à niveau.", "sample_note2": "Un code affiché vaut livraison et n’est pas remboursable pour un simple changement d’avis.", "skip_content": "Aller au contenu principal", "code_example": "Exemple de code", "script_unavailable": "Cette fonctionnalité nécessite JavaScript. Actualise la page ou contacte l’assistance.", "retry": "Réessayer", "status_unavailable": "Le statut actuel est temporairement indisponible.", "checking_payment": "Nous vérifions ton paiement. Si tu as déjà payé, vérifie de nouveau dans un instant.", "confirm_payment": "Confirme le montant à payer maintenant : {amount}.", "price_changed": "Le devis a changé. Soumets à nouveau la demande pour vérifier et confirmer le nouveau montant.", "billing_duplicate_unknown": "Nous n’avons pas pu confirmer le résultat. Réessaie ou vérifie d’abord tes commandes et ton solde."};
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
        orderHref: '/fr/orders/?no=' + encodeURIComponent(d.order_no || ''),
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
          if (!live) { location.href = '/fr/orders/'; return; }
          if (s.rbusy || !pays[payIdx]) return;
          const pk = pays[payIdx].key;
          const path = '/api/devices/' + d.id + '/renew';
          this.setState({ rbusy: true, rerr: '' });
          MacyunRT.checkout(path, path + '/quote', { months, pay_method: pk, lang: L.lang }, { months }, me.id, approve(pk)).then((r) => {
            if (r.status === 401) { this.signIn(); return; }
            if (!r.ok) { this.setState({ rbusy: false, rerr: r.cancelled ? '' : checkoutError(r) }); return; }
            location.href = r.data.pay_url || ('/fr/orders/?no=' + encodeURIComponent(r.data.no));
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
      const view = '/fr/cards/order/?no=' + encodeURIComponent(o.no);
      const act = { unpaid: L.act_pay, preorder: L.act_progress, delivered: L.card_view_codes }[o.status] || L.act_view;
      return { no: o.no, item: o.product + ' · ' + o.label, qty: o.qty, amount: usd(o.total), ...(opill[o.status] || opill.unpaid), action: act, href: view,
               hasReceipt: !!receipts['c:' + o.no], receiptHref: receipts['c:' + o.no] ? receiptHref(receipts['c:' + o.no]) : '', receiptText: L.receipt };
    });
    const orderRows = (orders || []).map((o) => {
      const view = '/fr/orders/?no=' + encodeURIComponent(o.no);
      const act = {
        unpaid: [L.act_pay, view], preorder: [L.act_progress, view], delivered: [L.act_view, view], refunded: [L.act_view, view],
        cancelled: [L.act_reorder, o.model === 'Mac Studio' ? '/fr/configure/mac-studio/' : '/fr/configure/mac-mini/']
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
        if (!live) { location.href = '/fr/login/'; return; }
        MacyunRT.api('POST', '/api/auth/logout').then(() => {
          if (window.MacyunNav) window.MacyunNav.signedOut();
          location.href = '/fr/login/';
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

MacyunRT.mount(Component, {"live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Navigation principale\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/fr/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menu\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/fr/mac-mini/\">Mac mini</a>\n<a href=\"/fr/mac-studio/\">Mac Studio</a>\n<a href=\"/fr/hosting/\">Colocation</a>\n<a href=\"/fr/cards/\">Abonnements et cartes<span class=\"gn-new\">Nouveau</span></a>\n<a href=\"/fr/support/\">Assistance</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/fr/account/\">Mes appareils</a>\n<a class=\"gn-login\" href=\"/fr/login/\">Se connecter</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Menu du compte\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/fr/account/?tab=overview\">Vue d'ensemble du compte</a>\n<a href=\"/fr/account/?tab=devices\">Mes appareils</a>\n<a href=\"/fr/account/?tab=orders\">Historique des commandes</a>\n<a href=\"/fr/account/?tab=orders#cards\">Commandes d’abonnements et de cartes</a>\n<a href=\"/fr/account/?tab=balance\">Solde</a>\n<a href=\"/fr/account/?tab=tickets\">Tickets</a>\n<a href=\"/fr/account/?tab=settings\">Réglages du compte</a>\n<button type=\"button\" class=\"gn-out\">Se déconnecter</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#account/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Français <span class=\"vh\">Choisir la langue</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">Compte</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">Mes appareils</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{email}} · <button type=\"button\" onClick=\"{{logout}}\" style=\"padding: 0; background: none; border: 0; color: #0066cc; font-size: inherit\">Se déconnecter</button></p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 32px; padding-bottom: 104px\">\n<sc-if value=\"{{loading}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; color: #6e6e73\">{{loadingText}}</p></sc-if>\n<sc-if value=\"{{loadFailed}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{loadError}}</p><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n<sc-if value=\"{{showTabs}}\" hint-placeholder-val=\"{{ true }}\">\n<div class=\"acct-tabs\" style=\"display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7\">\n<sc-for list=\"{{tabs}}\" as=\"t\" hint-placeholder-count=\"6\">\n<button id=\"account-tab-{{t.index}}\" type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}\">{{t.name}}</button>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<sc-if value=\"{{showMac}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{noDevices}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Vous ne louez encore aucun appareil</h2>\n<p style=\"margin-top: 8px; font-size: 17px; line-height: 1.47; color: #424245\">Choisissez une configuration et payez : si elle est en stock, la machine est mise en service aussitôt et ses informations de connexion s’affichent ici.</p>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; gap: 12px\"><a class=\"btn\" href=\"/fr/configure/mac-mini/\">Configurer un Mac mini</a><a class=\"btn2\" href=\"/fr/configure/mac-studio/\">Configurer un Mac Studio</a></div>\n</div>\n</sc-if>\n<sc-for list=\"{{devices}}\" as=\"d\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px\">\n<div style=\"display: flex; align-items: center; gap: 18px\">\n<div aria-hidden=\"true\" style=\"flex: none; width: 64px; height: 64px; border-radius: 16px; background: #fff; display: flex; align-items: center; justify-content: center\"><svg aria-hidden=\"true\" width=\"30\" height=\"30\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg></div>\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">{{d.name}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.spec}}</p>\n</div>\n</div>\n<span style=\"display: inline-flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{d.pillBg}}; color: {{d.pillInk}}; font-size: 13px; font-weight: 600\"><span aria-hidden=\"true\" style=\"width: 8px; height: 8px; border-radius: 50%; box-sizing: border-box; {{d.pillDot}}\"></span>{{d.pillText}}</span>\n</div>\n<sc-if value=\"{{d.active}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 24px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">Informations de connexion <span style=\"font-weight: 400; color: #6e6e73\">· SSH, UU Remote, Sunlogin</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.rows}}\" as=\"r\" hint-placeholder-count=\"8\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt style=\"color: #6e6e73\">{{r.label}}</dt><dd style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; overflow-wrap: anywhere\">{{r.value}}</span><sc-if value=\"{{r.secret}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{r.toggle}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.toggleText}}</button></sc-if><button type=\"button\" onClick=\"{{r.copy}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.copyText}}</button></dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">Abonnements IA <span style=\"font-weight: 400; color: #6e6e73\">· Activés par nos soins sur cette machine</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.ai}}\" as=\"a\" hint-placeholder-count=\"2\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt>{{a.name}}</dt><dd style=\"color: {{a.ink}}; font-weight: 600\">{{a.status}}</dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasSelf}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 16px 24px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px\">\n<div style=\"min-width: 0; max-width: 640px\">\n<h3 style=\"font-size: 14px; font-weight: 600; line-height: 1.43\">{{d.selfTitle}}</h3>\n<p role=\"status\" style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{d.selfInk}}\">{{d.selfText}}</p>\n</div>\n<sc-if value=\"{{d.selfButtons}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px\">\n<button type=\"button\" onClick=\"{{d.reboot}}\" disabled=\"{{d.selfBusy}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.rebootText}}</button>\n<sc-if value=\"{{d.canReset}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.toggleReset}}\" disabled=\"{{d.selfBusy}}\" aria-expanded=\"{{d.resetOpen}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e\">{{d.resetText}}</button></sc-if>\n</div>\n</sc-if>\n</div>\n<sc-if value=\"{{d.resetOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{d.resetGo}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 14px\">\n<p role=\"alert\" style=\"max-width: 680px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.resetWarn}}</p>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"reset-pw\">Mot de passe actuel</label>\n</div>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{d.selfBusy}}\" style=\"background: #b3261e\">{{d.resetGoText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{d.hasSelfErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.selfErr}}</p></sc-if>\n<sc-for list=\"{{d.comps}}\" as=\"c\" hint-placeholder-count=\"1\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{c.text}}</p>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 20px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{d.note}}</p>\n</sc-if>\n<div style=\"margin-top: 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 28px\">\n<p style=\"font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.dates}}</p>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px\">\n<a href=\"/fr/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Guides de connexion ›</a>\n<sc-if value=\"{{d.canReport}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.report}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">Signaler un problème ›</button></sc-if>\n<sc-if value=\"{{d.pending}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{d.orderHref}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Voir le suivi ›</a></sc-if>\n<sc-if value=\"{{d.canAuto}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{d.toggleAuto}}\" aria-pressed=\"{{d.autoOn}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.autoText}}</button></sc-if>\n<sc-if value=\"{{d.canRenew}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" class=\"btn\" onClick=\"{{d.toggleRenew}}\">{{d.renewBtn}}</button></sc-if>\n</div>\n</div>\n<sc-if value=\"{{d.autoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{d.autoNote}}</p>\n</sc-if>\n<sc-if value=\"{{d.renewOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 20px; background: #fff; border-radius: 12px; padding: 24px\">\n<h3 style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Renouveler le {{d.name}}</h3>\n<div style=\"margin-top: 14px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.terms}}\" as=\"t\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{t.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{t.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{t.sub}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.pays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"button\" class=\"btn\" onClick=\"{{d.renewGo}}\" disabled=\"{{d.renewBusy}}\">{{d.renewGoText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{d.renewNote}}</span>\n</div>\n<sc-if value=\"{{d.hasRenewErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; color: #b3261e\">{{d.renewErr}}</p></sc-if>\n</div>\n</sc-if>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showOrders}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 16px; overflow-x: auto\">\n<sc-if value=\"{{noOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 24px 0; font-size: 17px; color: #6e6e73\">Aucune commande pour le moment.</p></sc-if>\n<div role=\"table\" aria-label=\"Historique des commandes\" style=\"min-width: 900px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">N° de commande</span><span role=\"columnheader\">Configuration</span><span role=\"columnheader\">Durée</span><span role=\"columnheader\">Montant</span><span role=\"columnheader\">Mode de paiement</span><span role=\"columnheader\">État</span><span role=\"columnheader\">Action</span>\n</div>\n<sc-for list=\"{{orders}}\" as=\"o\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.spec}}</span><span role=\"cell\">{{o.term}}</span><span role=\"cell\">{{o.amount}}</span><span role=\"cell\">{{o.pay}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n<section id=\"cards\" aria-labelledby=\"cards-h\" style=\"margin-top: 48px\">\n<h2 id=\"cards-h\" style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Commandes d’abonnements et de cartes</h2>\n<sc-if value=\"{{noCardOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 16px 0 8px; font-size: 17px; color: #6e6e73\">Aucune commande pour le moment.<a href=\"/fr/cards/\">Voir la boutique ›</a></p></sc-if>\n<sc-if value=\"{{hasCardOrders}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 8px; overflow-x: auto\">\n<div role=\"table\" aria-labelledby=\"cards-h\" style=\"min-width: 760px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">N° de commande</span><span role=\"columnheader\">Produit</span><span role=\"columnheader\">Quantité</span><span role=\"columnheader\">Montant</span><span role=\"columnheader\">État</span><span role=\"columnheader\">Action</span>\n</div>\n<sc-for list=\"{{cardOrders}}\" as=\"o\" hint-placeholder-count=\"2\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.item}}</span><span role=\"cell\">{{o.qty}}</span><span role=\"cell\">{{o.amount}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n</sc-if>\n</section>\n</sc-if>\n<sc-if value=\"{{showWallet}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{hasWInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: {{wInfoInk}}\">{{wInfo}}</p></sc-if>\n<sc-if value=\"{{retryTopup}}\"><button class=\"btn2\" type=\"button\" onClick=\"{{checkTopup}}\" style=\"margin-top: 12px\">{{retryText}}</button></sc-if>\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-end; gap: 24px 64px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Solde du compte</p><p style=\"margin-top: 4px; font-size: 48px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: {{wBalInk}}\">{{wBalance}}</p></div>\n<sc-if value=\"{{wHasCredit}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; gap: 24px 48px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Découvert autorisé</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wCredit}}</p></div>\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Disponible</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wAvail}}</p></div>\n</div>\n</sc-if>\n</div>\n<p style=\"margin-top: 16px; max-width: 680px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{wNote}}</p>\n<sc-if value=\"{{wHasDebt}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; max-width: 680px; font-size: 17px; line-height: 1.47; font-weight: 600; color: {{wDebtInk}}\">{{wDebt}}</p></sc-if>\n</div>\n<form onSubmit=\"{{topupGo}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Recharger</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Une fois la recharge reçue, choisissez « Solde du compte » au moment de commander ou de renouveler : le montant est débité aussitôt, sans paiement à faire à chaque fois. Le solde est tenu en dollars américains.</p>\n</div>\n<div role=\"group\" aria-labelledby=\"w-amt-h\">\n<p id=\"w-amt-h\" style=\"font-size: 14px; font-weight: 600\">Montant</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{amounts}}\" as=\"m\" hint-placeholder-count=\"5\">\n<button type=\"button\" aria-pressed=\"{{m.on}}\" onClick=\"{{m.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{m.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 56px\"><span style=\"font-size: 17px; font-weight: 600\">{{m.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{wCustom}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 320px\">\n<input id=\"w-amount\" type=\"text\" inputmode=\"numeric\" maxlength=\"5\" placeholder=\"10 – 10000\">\n<label for=\"w-amount\">Autre montant (USD)</label>\n</div>\n</sc-if>\n<div role=\"group\" aria-labelledby=\"w-pay-h\">\n<p id=\"w-pay-h\" style=\"font-size: 14px; font-weight: 600\">Mode de paiement</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tpays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{p.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{topupBusy}}\">{{topupText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{topupNote}}</span>\n</div>\n<sc-if value=\"{{hasTopupErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{topupErr}}</p></sc-if>\n<sc-if value=\"{{showDevTopup}}\" hint-placeholder-val=\"{{ false }}\"><div><button type=\"button\" class=\"btn2\" onClick=\"{{devTopup}}\">{{devTopupText}}</button></div></sc-if>\n</form>\n<div>\n<h2 style=\"margin-top: 20px; font-size: 24px; font-weight: 600; line-height: 1.17\">Historique du solde</h2>\n<sc-if value=\"{{noTxns}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 20px 0; font-size: 17px; color: #6e6e73\">Aucun mouvement pour l’instant.</p></sc-if>\n<div style=\"margin-top: 12px; overflow-x: auto\">\n<div role=\"table\" aria-label=\"Historique du solde\" style=\"min-width: 640px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">Date et heure</span><span role=\"columnheader\">Libellé</span><span role=\"columnheader\" style=\"text-align: right\">Montant</span><span role=\"columnheader\" style=\"text-align: right\">Solde</span>\n</div>\n<sc-for list=\"{{txns}}\" as=\"x\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; align-items: center; min-height: 60px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{x.at}}</span><span role=\"cell\"><span style=\"font-weight: 600\">{{x.kind}}</span> <span style=\"color: #6e6e73\">{{x.detail}}</span><sc-if value=\"{{x.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"> · <a href=\"{{x.receiptHref}}\" target=\"_blank\" rel=\"noopener\">{{x.receiptText}}</a></sc-if></span><span role=\"cell\" style=\"text-align: right; font-weight: 600; color: {{x.ink}}\">{{x.amount}}</span><span role=\"cell\" style=\"text-align: right\">{{x.after}}</span>\n</div>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{moreTxns}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{loadMore}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{moreText}}</button></sc-if>\n</div>\n</div>\n</sc-if>\n<sc-if value=\"{{showTickets}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px\">\n<p style=\"max-width: 640px; font-size: 17px; line-height: 1.47; color: #424245\">Un souci de connexion, de réseau ou de matériel ? Dites-le-nous ici. Nous traitons les tickets dans l’ordre d’arrivée et vous prévenons par e-mail dès que nous avons répondu.</p>\n<button type=\"button\" class=\"{{composeClass}}\" onClick=\"{{toggleCompose}}\">{{composeText}}</button>\n</div>\n<sc-if value=\"{{composeOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{sendTicket}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Nouveau ticket</h2>\n<div role=\"group\" aria-labelledby=\"t-dev-h\">\n<p id=\"t-dev-h\" style=\"font-size: 14px; font-weight: 600\">Appareil concerné</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tdevices}}\" as=\"x\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{x.on}}\" onClick=\"{{x.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{x.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{x.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{x.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div role=\"group\" aria-labelledby=\"t-cat-h\">\n<p id=\"t-cat-h\" style=\"font-size: 14px; font-weight: 600\">Type de problème</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tcats}}\" as=\"c\" hint-placeholder-count=\"6\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{c.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"t-body\" rows=\"5\" placeholder=\"Par exemple : depuis quand, ce que vous avez essayé, le message affiché\"></textarea>\n<label for=\"t-body\">Description du problème</label>\n</div>\n<sc-if value=\"{{hasTicketErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{ticketErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{ticketBusy}}\">{{sendTicketText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{hasTicketInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{ticketInfo}}</p></sc-if>\n<sc-if value=\"{{noTickets}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">Vous n’avez encore ouvert aucun ticket.</p></sc-if>\n<sc-for list=\"{{tickets}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 20px\">\n<div style=\"min-width: 0\">\n<h2 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.title}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n</div>\n<span style=\"display: inline-flex; align-items: center; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 13px; font-weight: 600\">{{k.statusText}}</span>\n</div>\n<sc-if value=\"{{k.showPreview}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"margin-top: 14px; font-size: 17px; line-height: 1.47; color: #424245; overflow-wrap: anywhere\">{{k.preview}}</p></sc-if>\n<sc-if value=\"{{k.open}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 10px\">\n<sc-for list=\"{{k.messages}}\" as=\"m\" hint-placeholder-count=\"2\">\n<div style=\"background: {{m.bg}}; border-radius: 12px; padding: 14px 18px\">\n<p style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{m.who}} · {{m.at}}</p>\n<p style=\"margin-top: 6px; font-size: 17px; line-height: 1.47; white-space: pre-wrap; overflow-wrap: anywhere\">{{m.body}}</p>\n</div>\n</sc-for>\n</div>\n<sc-if value=\"{{k.isClosed}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.closedNote}}</p></sc-if>\n<form onSubmit=\"{{k.send}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 12px\">\n<div class=\"ff\">\n<textarea id=\"{{k.replyId}}\" rows=\"3\" placeholder=\"{{k.replyHint}}\"></textarea>\n<label for=\"{{k.replyId}}\">{{k.replyLabel}}</label>\n</div>\n<sc-if value=\"{{k.hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{k.err}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{k.busy}}\">{{k.sendText}}</button>\n<sc-if value=\"{{k.canClose}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{k.close}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.closeText}}</button></sc-if>\n</div>\n</form>\n</sc-if>\n<button type=\"button\" onClick=\"{{k.toggle}}\" aria-expanded=\"{{k.open}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.toggleText}}</button>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showApi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{apiIntro}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Mettre des machines en service avec l’API</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Pour les équipes qui lancent des Mac en série ou automatiquement : votre code peut consulter configurations et stock, commander et renouveler avec le solde du compte, et lire les informations de connexion. L’accès à l’API se demande à part ; une fois la demande acceptée, vous pouvez créer des clés.</p>\n<a href=\"/fr/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Lire la documentation de l’API ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiRejected}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #b64400\">{{apiRejectedText}}</p></sc-if>\n<sc-if value=\"{{apiForm}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{applyApi}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Demander l’accès à l’API</h2>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px\">\n<div class=\"ff\">\n<input id=\"a-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"a-company\">Société ou équipe (facultatif)</label>\n</div>\n<div class=\"ff\">\n<input id=\"a-site\" type=\"text\" maxlength=\"255\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"a-site\">Site web (facultatif)</label>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"a-use\" rows=\"4\" placeholder=\"Par exemple : notre CI lance 3 Mac mini par jour pour compiler des apps iOS, puis les renouvelle ou les laisse expirer\"></textarea>\n<label for=\"a-use\">Usage prévu</label>\n</div>\n<div role=\"group\" aria-labelledby=\"a-vol-h\">\n<p id=\"a-vol-h\" style=\"font-size: 14px; font-weight: 600\">Machines par mois (estimation)</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{volumes}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{v.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"a-contact\" type=\"text\" maxlength=\"120\" placeholder=\"Identifiant WeChat ou Telegram\">\n<label for=\"a-contact\">Contact (facultatif)</label>\n</div>\n<sc-if value=\"{{hasApplyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{applyErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{applyBusy}}\">{{applyBtn}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{apiPending}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Demande reçue</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Nous l’examinons au plus vite et vous envoyons la réponse par e-mail. En attendant, découvrez la documentation de l’API.</p>\n<a href=\"/fr/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Lire la documentation de l’API ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiClosed}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Nous n’acceptons pas de nouvelles demandes d’accès API pour le moment</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Si vous avez besoin de machines en série, ouvrez un ticket pour nous le dire.</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiSuspended}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">L’accès à l’API est suspendu</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Aucune de vos clés ne fonctionne pour le moment. Pour toute question, ouvrez un ticket.</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiOn}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<p style=\"max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Votre code envoie une clé dans l’en-tête de la requête pour appeler l’API. Les clés en lecture seule ne font que consulter ; les clés de commande peuvent commander, renouveler et lire les informations de connexion des machines : ne les confiez qu’à du code de confiance.</p>\n<a href=\"/fr/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Documentation de l’API ›</a>\n</div>\n<sc-if value=\"{{hasNewKey}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Votre nouvelle clé est prête</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">C’est la seule fois que la clé complète s’affiche. Copiez-la maintenant et conservez-la en lieu sûr.</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newKey}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copyKey}}\">{{copyKeyText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneKey}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{noKeys}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">Aucune clé pour l’instant.</p></sc-if>\n<sc-for list=\"{{keys}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.name}} <span style=\"display: inline-flex; align-items: center; min-height: 26px; margin-left: 8px; padding: 0 12px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 12px; font-weight: 600; vertical-align: middle\">{{k.scope}}</span></h3>\n<p style=\"margin-top: 6px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px; color: #424245\">{{k.hint}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.ips}}</p>\n</div>\n<button type=\"button\" onClick=\"{{k.revoke}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{k.revokeText}}</button>\n</article>\n</sc-for>\n<form onSubmit=\"{{makeKey}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Créer une clé</h3>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-name\" type=\"text\" maxlength=\"60\" placeholder=\"Par exemple : serveur de CI\">\n<label for=\"k-name\">Nom</label>\n</div>\n<div role=\"group\" aria-labelledby=\"k-scope-h\">\n<p id=\"k-scope-h\" style=\"font-size: 14px; font-weight: 600\">Droits</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{scopes}}\" as=\"c\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{c.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{c.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<textarea id=\"k-ips\" rows=\"2\" placeholder=\"203.0.113.10\"></textarea>\n<label for=\"k-ips\">IP autorisées (facultatif)</label>\n</div>\n<p style=\"margin-top: -12px; font-size: 12px; line-height: 1.5; color: #6e6e73\">Une adresse IP ou une plage par ligne, par exemple 203.0.113.10 ou 203.0.113.0/24. Laissez vide pour ne pas limiter.</p>\n<sc-if value=\"{{needPw}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"k-pw\">Mot de passe actuel</label>\n</div>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.5; color: #6e6e73\">Une clé de commande peut dépenser votre solde : confirmez votre mot de passe pour la créer.</p>\n</sc-if>\n<sc-if value=\"{{hasKeyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{keyErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{keyBusy}}\">{{keyBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{keysLeft}}</span></div>\n</form>\n<div style=\"margin-top: 36px; display: flex; flex-direction: column; gap: 20px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Webhook</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Plus besoin d’interroger l’API en boucle : quand une machine est livrée, renouvelée, arrive à échéance ou fait l’objet d’une compensation après une panne, nous envoyons l’événement en JSON signé à votre serveur. La documentation de l’API décrit le format et la vérification de la signature.</p>\n</div>\n<sc-if value=\"{{hasNewSecret}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{whSecretTitle}}</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{whSecretNote}}</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newSecret}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copySecret}}\">{{copySecretText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneSecret}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{hasWhInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{whInfo}}</p></sc-if>\n<sc-for list=\"{{hooks}}\" as=\"h\" hint-placeholder-count=\"1\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<p style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere\">{{h.url}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{h.events}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{h.ink}}\">{{h.state}}</p>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; gap: 4px 24px\">\n<sc-if value=\"{{h.canEnable}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{h.enable}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.enableText}}</button></sc-if>\n<button type=\"button\" onClick=\"{{h.test}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.testText}}</button>\n<button type=\"button\" onClick=\"{{h.remove}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{h.removeText}}</button>\n</div>\n</div>\n</article>\n</sc-for>\n<sc-if value=\"{{canAddHook}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{addHook}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Ajouter un endpoint</h3>\n<div class=\"ff\" style=\"max-width: 560px\">\n<input id=\"w-url\" type=\"text\" maxlength=\"500\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"w-url\">URL du webhook</label>\n</div>\n<div role=\"group\" aria-labelledby=\"w-ev-h\">\n<p id=\"w-ev-h\" style=\"font-size: 14px; font-weight: 600\">Événements envoyés</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{whEvents}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace\">{{v.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{v.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"w-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"w-pw\">Mot de passe actuel</label>\n</div>\n<sc-if value=\"{{hasHookErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{hookErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{hookBusy}}\">{{hookBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{hooksLeft}}</span></div>\n</form>\n</sc-if>\n</div>\n</sc-if>\n</div>\n</sc-if>\n<sc-if value=\"{{showSettings}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{savePw}}\" style=\"margin-top: 32px; max-width: 460px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-direction: column; gap: 8px\"><span style=\"font-size: 14px; font-weight: 600\">E-mail de connexion</span><span style=\"font-size: 17px; line-height: 1.47\">{{email}}</span></div>\n<div class=\"ff\">\n<input id=\"acc-old\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"acc-old\">Mot de passe actuel</label>\n</div>\n<div class=\"ff\">\n<input id=\"acc-new\" type=\"password\" autocomplete=\"new-password\" placeholder=\"8 caractères minimum, avec des lettres et des chiffres\">\n<label for=\"acc-new\">Nouveau mot de passe</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{pwBusy}}\" style=\"align-self: flex-start\">Modifier le mot de passe</button>\n<sc-if value=\"{{hasPwMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{pwInk}}\">{{pwMsg}}</p></sc-if>\n</form>\n<form onSubmit=\"{{saveBill}}\" style=\"margin-top: 56px; max-width: 560px; display: flex; flex-direction: column; gap: 18px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Coordonnées de facturation</h2>\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #6e6e73\">Elles figureront sur les reçus émis à partir de maintenant ; les reçus déjà émis ne changent pas. Ouvrez un reçu dans Commandes pour l’imprimer ou l’enregistrer en PDF.</p>\n</div>\n<div class=\"ff\">\n<input id=\"bill-name\" type=\"text\" maxlength=\"120\" autocomplete=\"name\" placeholder=\" \">\n<label for=\"bill-name\">Nom (facultatif)</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"bill-company\">Société (facultatif)</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-tax\" type=\"text\" maxlength=\"64\" placeholder=\" \">\n<label for=\"bill-tax\">N° de TVA (facultatif)</label>\n</div>\n<div class=\"ff\">\n<textarea id=\"bill-addr\" rows=\"3\" placeholder=\" \"></textarea>\n<label for=\"bill-addr\">Adresse (facultatif)</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{billBusy}}\" style=\"align-self: flex-start\">Enregistrer</button>\n<sc-if value=\"{{hasBillMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{billInk}}\">{{billMsg}}</p></sc-if>\n</form>\n</sc-if>\n</sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Fil d’Ariane\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/fr/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Mes appareils</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Louer</p><a href=\"/fr/mac-mini/\">Mac mini</a><a href=\"/fr/mac-studio/\">Mac Studio</a><a href=\"/fr/configure/mac-mini/\">Configurer</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/fr/hosting/\">Colocation</a><a href=\"/fr/hosting/apply/\">Demander une colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Abonnements et cartes</p><a href=\"/fr/cards/\">Tous les produits</a><a href=\"/fr/account/?tab=orders#cards\">Mes commandes</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Compte</p><a href=\"/fr/account/\">Mes appareils</a><a href=\"/fr/login/\">Se connecter</a><a href=\"/fr/register/\">Créer un compte</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Assistance</p><a href=\"/fr/support/\">Assistance</a><a href=\"/fr/support/\">Guides de connexion</a><a href=\"/fr/support/\">Nous contacter</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/fr/developers/\">Documentation de l’API</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Mentions légales</p><a href=\"/fr/legal/terms/\">Conditions d’utilisation</a><a href=\"/fr/legal/privacy/\">Politique de confidentialité</a><a href=\"/fr/legal/refund/\">Politique de remboursement</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">MacYun est une entreprise indépendante. Elle n’est ni affiliée à Apple, OpenAI, Anthropic, Google ou toute autre marque citée sur ce site, ni approuvée ou sponsorisée par celles-ci. Les noms de produits et les marques appartiennent à leurs propriétaires respectifs.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#account/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Français <span class=\"vh\">Choisir la langue</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();