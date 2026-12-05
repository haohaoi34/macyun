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
    const L = {"lang": "pt", "money": "US$ {n}", "sep": ".", "dec": ",", "tab1": "Meus dispositivos", "tab2": "Histórico de pedidos", "tab3": "Ajustes da conta", "st_delivered": "Entregue", "st_unpaid": "Aguardando pagamento", "st_cancelled": "Cancelado", "pay_none": "Não pago", "act_pay": "Pagar", "act_progress": "Ver andamento", "act_reorder": "Pedir de novo", "show": "Mostrar", "hide": "Ocultar", "copy": "Copiar", "copied": "Copiado", "code_get": "Enviar código", "err_generic": "Algo deu errado. Tente de novo daqui a pouco.", "err_network": "Não foi possível conectar. Verifique sua conexão e tente de novo.", "err_bad_request": "Algum dado está incorreto. Confira e tente de novo.", "err_bad_email": "Digite um e-mail válido.", "err_bad_login": "E-mail ou senha incorretos.", "err_disabled": "Esta conta foi desativada. Fale com o suporte.", "err_too_many": "Muitas tentativas. Espere alguns minutos e tente de novo.", "err_code_wrong": "Código incorreto.", "err_code_expired": "O código expirou. Peça um novo.", "err_code_format": "Digite o código de 6 dígitos que enviamos por e-mail.", "err_email_taken": "Este e-mail já está cadastrado. Você pode entrar direto.", "err_weak_password": "A senha precisa ter pelo menos 8 caracteres, com letras e números.", "err_pw_mismatch": "As senhas não são iguais.", "err_bad_password": "A senha atual está incorreta.", "err_agree": "Primeiro aceite os Termos de Serviço, a Política de Reembolso e a Política de Privacidade.", "err_agree_terms": "Primeiro aceite os Termos de Serviço e a Política de Privacidade.", "err_fill": "Preencha todos os campos.", "err_login_required": "Entre na sua conta primeiro.", "err_pay_unavailable": "O pagamento não está disponível agora. Tente mais tarde ou fale com o suporte.", "err_too_many_unpaid": "Você tem pedidos demais sem pagamento. Pague ou cancele alguns antes.", "err_bad_pay_method": "Esta forma de pagamento não está disponível agora. Escolha outra.", "err_not_unpaid": "Este pedido não está mais aguardando pagamento. Atualize a página.", "err_cannot_renew": "Não é possível renovar este dispositivo agora. Fale com o suporte.", "err_not_found": "Não encontramos isso. Atualize a página.", "submitting": "Enviando…", "loading": "Carregando…", "login_title": "Entre na sua conta", "login_sub": "Gerencie seus dispositivos e pedidos.", "sign_in": "Entrar", "register": "Criar conta", "renew": "Renovar", "reset_title": "Redefina sua senha", "reset_sub": "Use um código enviado para o seu e-mail para criar uma senha nova.", "signing_in": "Entrando…", "reset_go": "Redefinir senha e entrar", "code_again": "Reenviar ({n} s)", "code_sent_to": "Enviamos um código para {email}. Ele vale por 10 minutos.", "st_running": "Em uso", "st_preorder": "Reservado", "st_expired": "Vencido", "st_refunded": "Reembolsado", "act_view": "Ver", "row_ip": "Endereço IP dedicado", "row_ssh_user": "Usuário SSH", "row_ssh_password": "Senha SSH", "row_ssh": "Comando SSH", "row_uu_code": "Código do dispositivo no UU Remote", "row_uu_password": "Senha do UU Remote", "row_sun_id": "ID do Sunlogin", "row_sun_code": "Código de acesso do Sunlogin", "ai_active": "Ativa", "ai_pending": "Em ativação", "pending_note": "Recebemos seu pagamento. Esta configuração está sem estoque no momento, então ela vai estar ativada até {time}. Quando estiver pronta, os dados de conexão aparecem aqui e avisamos você por e-mail.", "expired_note": "O aluguel venceu em {date}. Se você renovar dentro do prazo de guarda dos dados, volta a usar tudo como estava.", "order_line": "Pedido {no}", "dates": "Entregue em {start} · Vence em {end}", "dc_tw": "Data center em Phnom Penh", "renew_close": "Fechar", "renew_go": "Pagar {total}", "renew_note": "Acrescenta {months} a partir do vencimento atual. A máquina e seus dados continuam iguais.", "renew_tag": "Renovação", "pw_saved": "Senha alterada. Você saiu da conta nos outros dispositivos.", "tab_tickets": "Chamados", "new_ticket": "Novo chamado", "cancel": "Cancelar", "no_device": "Não é sobre um equipamento específico", "no_device_sub": "Conta, pagamento ou outro assunto", "cat_connect": "Não consigo conectar", "cat_network": "Rede e velocidade", "cat_hardware": "Falha de hardware ou do sistema", "cat_ai": "Assinatura de IA", "cat_billing": "Cobrança e renovação", "cat_other": "Outro assunto", "st_t_open": "Em andamento", "st_t_answered": "Respondido", "st_t_closed": "Encerrado", "ticket_meta": "Chamado {no} · atualizado {time}", "who_me": "Você", "who_staff": "Suporte MacYun", "colon": ": ", "view_thread": "Ver conversa", "hide_thread": "Ocultar", "reply_label": "Resposta", "reply_hint": "Acrescente detalhes ou responda às perguntas do suporte", "reply_send": "Enviar resposta", "close_ticket": "Encerrar chamado", "closed_note": "Este chamado foi encerrado. Se o problema voltar, é só responder aqui embaixo que ele é reaberto.", "ticket_send": "Enviar chamado", "ticket_sent": "Recebemos seu chamado. Avisamos por e-mail quando respondermos, e você pode acompanhar por aqui a qualquer momento.", "err_ticket_short": "Descreva o problema com um pouco mais de detalhe.", "err_ticket_cat": "Escolha o tipo de problema.", "err_too_many_tickets": "Você tem muitos chamados em aberto. Encerre primeiro os que já foram resolvidos.", "sample_q1": "Desde hoje de manhã o SSH está lento e os downloads estão em mais ou menos metade da velocidade normal.", "sample_a1": "Encontramos a causa: um link de saída do data center ficou congestionado hoje de manhã e já voltou ao normal. Pode testar de novo? Se continuar lento, é só responder este chamado.", "sample_q2": "O Claude Max pede para verificar a conta quando eu entro. Vocês podem resolver?", "sample_a2": "Refizemos a verificação na sua máquina e já está funcionando normalmente. Vamos encerrar o chamado por enquanto; se precisar, é só responder.", "tab_balance": "Saldo", "tab_api": "API", "w_note_plain": "Escolha “Saldo da conta” ao contratar ou renovar e o valor sai daqui.", "w_note_credit": "Se o saldo não bastar, você pode ativar máquinas com o seu limite de crédito. O valor devido precisa ser quitado em até {days} dias.", "w_debt": "Você deve {amount}. Adicione saldo até {date}.", "w_overdue": "Os {amount} que você deve venceram em {date}. Até quitar, não é possível ativar nem renovar máquinas; as que você está usando continuam funcionando.", "w_topup": "Ir para o pagamento", "w_topup_go": "Pagar {amount}", "w_note_alipay": "O Alipay cobra em iuanes, com US$ 1 = ¥ {rate}.", "w_note_usdt": "Você paga em USDT o valor em dólares. A rede é escolhida na página de pagamento.", "w_custom": "Outro valor", "w_paid": "Sua recarga chegou e o saldo foi atualizado.", "w_waiting": "Estamos confirmando o pagamento. O saldo é atualizado sozinho quando ele chegar, então você já pode sair desta página.", "w_dev": "Simular pagamento (modo de desenvolvimento)", "k_topup": "Recarga", "k_charge": "Cobrança", "k_refund": "Reembolso", "k_adjust": "Ajuste", "t_order": "Pedido {no}", "more": "Ver movimentações anteriores", "sample_adjust": "Compensação por falha de rede", "sample_key": "Servidor de CI", "api_apply": "Enviar solicitação", "api_rejected": "Sua última solicitação não foi aprovada. Você pode enviar de novo com mais detalhes.", "api_review_note": "Observação da nossa equipe: {note}", "vol_0": "1–5 máquinas", "vol_1": "6–20 máquinas", "vol_2": "21–100 máquinas", "vol_3": "Mais de 100", "scope_read": "Somente leitura", "scope_read_sub": "Consulta conta, configurações, pedidos e dispositivos, sem senhas de máquinas", "scope_trade": "Pedidos", "scope_trade_sub": "Também contrata, renova e lê os dados de conexão", "key_meta": "Criada em {created} · {used}", "key_used": "último uso em {time}, de {ip}", "key_unused": "ainda não usada", "key_ips": "IPs permitidos: {ips}", "key_any_ip": "Qualquer IP", "key_create": "Criar chave", "key_revoke": "Revogar", "key_revoke_confirm": "Os programas que usam esta chave vão parar de funcionar na hora. Revogar?", "key_done": "Já guardei", "keys_left": "Ainda dá para criar {n}", "err_bad_amount": "Digite um valor inteiro entre 10 e 10.000 dólares.", "err_insufficient_funds": "O saldo e o crédito disponível não cobrem este pedido. Adicione saldo ou escolha outra forma de pagamento.", "err_account_overdue": "Sua dívida está vencida. Adicione saldo para voltar a ativar ou renovar máquinas.", "err_use_case_short": "Conte um pouco mais sobre como você vai usar (pelo menos 20 caracteres).", "err_already_applied": "Você já enviou uma solicitação. Vamos responder por e-mail.", "err_api_closed": "No momento, não estamos aceitando novas solicitações de API.", "err_api_suspended": "O acesso da sua conta à API está suspenso. Fale com o suporte.", "err_api_not_approved": "O acesso à API ainda não foi aprovado.", "err_too_many_keys": "Você chegou ao número máximo de chaves. Revogue uma que não usa mais.", "err_key_name": "Dê um nome para a chave.", "err_bad_ip": "A lista de IPs tem um endereço que não reconhecemos. Confira o formato.", "autorenew_on": "Ativar renovação automática", "autorenew_off": "Desativar renovação automática", "autorenew_note": "A renovação automática está ativada: 2 dias antes do fim, renovamos 1 mês com o seu saldo. Se o saldo não bastar, avisamos por e-mail.", "self_title": "Manutenção", "self_reboot": "Reiniciar", "self_reset": "Redefinir", "self_reset_close": "Cancelar", "self_idle": "Se o Mac travar ou você não conseguir se conectar, reinicie-o você mesmo por aqui.", "self_reboot_running": "Reiniciando. Você poderá se conectar de novo em cerca de 2 minutos.", "self_reset_running": "Redefinindo. Leva cerca de 10 minutos. As senhas de conexão vão mudar e avisaremos por e-mail quando terminar.", "self_done_reboot": "Reiniciado em {time}.", "self_done_reset": "Redefinido em {time}. As senhas de conexão são novas.", "self_failed": "O que você iniciou em {time} não terminou. Já fomos avisados e vamos resolver.", "self_offline": "Não é possível acessar este Mac agora, e já fomos avisados. Quando ele voltar, o tempo fora do ar será somado ao seu aluguel automaticamente.", "self_unavailable": "Este Mac ainda não permite reiniciar nem redefinir por aqui. Se precisar, abra um chamado.", "self_old": "O agente de gerenciamento está sendo atualizado. Tente de novo em alguns minutos.", "reset_warn": "A redefinição apaga sua conta de usuário neste Mac, com todos os arquivos e configurações de apps, e a substitui por uma conta nova. As senhas de login e de acesso remoto também mudam. Não dá para desfazer, então faça backup do que precisar antes. O macOS e os apps pré-instalados continuam.", "reset_erase": "Redefinir e apagar tudo", "reboot_confirm": "Reiniciar este Mac agora? Tudo o que estiver em execução será fechado.", "comp_line": "{time}: fora do ar por cerca de {minutes} minutos; adicionamos {hours} horas ao seu aluguel.", "comp_manual": "{time}: adicionamos {hours} horas ao seu aluguel.", "receipt": "Recibo", "bill_saved": "Salvo. Os novos recibos vão mostrar esses dados.", "err_captcha_failed": "A verificação de segurança não foi concluída. Tente de novo.", "err_machine_offline": "Não é possível acessar este Mac agora, então o comando não pode ser executado. Já fomos avisados.", "err_job_running": "A última reinicialização ou redefinição ainda não terminou. Aguarde um pouco.", "err_locked": "Este aluguel terminou. Renove primeiro.", "err_inactive": "Este dispositivo não está ativo.", "err_no_agent": "Este Mac não tem autoatendimento. Abra um chamado.", "err_agent_old": "O agente de gerenciamento está sendo atualizado. Tente de novo em alguns minutos.", "err_webhook_https_only": "A URL do webhook precisa começar com https://.", "err_webhook_bad_url": "Esta URL não pode ser usada como webhook.", "err_webhook_private_address": "A URL do webhook precisa apontar para um endereço público, não privado ou local.", "err_webhook_unresolvable": "Este nome de host não resolve. Verifique a URL.", "err_webhook_limit": "Você pode ter até 5 endpoints. Exclua um primeiro.", "wh_all": "Todos os eventos", "wh_all_sub": "Inclusive os que adicionarmos depois", "wh_add": "Adicionar", "wh_test": "Enviar teste", "wh_delete": "Excluir", "wh_enable": "Ativar de novo", "wh_last_ok": "Última entrega: {time}", "wh_never": "Nada entregue ainda", "wh_fail": "Último erro: {error}", "wh_off": "Desativado: {why}", "wh_left": "Você pode adicionar mais {n}", "wh_test_sent": "Evento de teste enviado. Ele chega em alguns segundos.", "wh_delete_confirm": "Excluir este endpoint? Ele não vai mais receber eventos.", "wh_secret_title": "Segredo de assinatura", "wh_secret_note": "É a única vez que ele aparece completo: copie agora. Use-o para conferir o cabeçalho Macyun-Signature de cada requisição.", "ev_order_paid": "Pedido pago", "ev_device_ready": "Máquina pronta", "ev_device_renewed": "Aluguel renovado", "ev_device_expiring": "Vence em breve (7, 3 e 1 dia antes)", "ev_device_expired": "Aluguel vencido", "ev_device_released": "Máquina recolhida", "ev_device_compensated": "Compensação por queda", "ev_device_reset": "Redefinição concluída", "ev_order_refunded": "Pedido reembolsado", "otp_note": "Esta conta usa verificação em duas etapas. Digite o código de 6 dígitos do seu app autenticador ou, se estiver sem o celular, um dos seus códigos de recuperação.", "err_otp_required": "Digite o código de verificação em duas etapas.", "err_bad_otp": "O código está errado ou já foi usado. Digite o código de 6 dígitos mais recente do seu app autenticador ou um código de recuperação que você ainda não usou."};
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
      return /^\/(?!\/)[\w\-./?=&%#]*$/.test(n) ? n : '/pt/account/';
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
      if (!live) { location.href = '/pt/account/'; return; }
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

MacyunRT.mount(Component, {"mode": "login", "live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Navegação principal\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/pt/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menu\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/pt/mac-mini/\">Mac mini</a>\n<a href=\"/pt/mac-studio/\">Mac Studio</a>\n<a href=\"/pt/hosting/\">Colocation</a>\n<a href=\"/pt/cards/\">Ativação do Claude<span class=\"gn-new\">Novo</span></a>\n<a href=\"/pt/partners/\">Parceiros</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/pt/account/\">Meus dispositivos</a>\n<a class=\"gn-login\" href=\"/pt/login/\">Entrar</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Menu da conta\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/pt/account/?tab=overview\">Visão geral da conta</a>\n<a href=\"/pt/account/?tab=devices\">Meus dispositivos</a>\n<a href=\"/pt/account/?tab=orders\">Histórico de pedidos</a>\n<a href=\"/pt/account/?tab=orders#cards\">Pedidos de planos e gift cards</a>\n<a href=\"/pt/account/?tab=balance\">Saldo</a>\n<a href=\"/pt/account/?tab=tickets\">Chamados</a>\n<a href=\"/pt/account/?tab=settings\">Ajustes da conta</a>\n<button type=\"button\" class=\"gn-out\">Sair</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#login/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Português <span class=\"vh\">Escolher idioma</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n<a class=\"cs-fab\" href=\"https://t.me/macyun666\" target=\"_blank\" rel=\"noopener\" aria-label=\"Falar com o suporte pelo Telegram\"><svg aria-hidden=\"true\" width=\"18\" height=\"18\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M21 3 3 10.4l7.3 2.9L13.6 21z\"/><path d=\"m21 3-10.7 10.3\"/></svg><span>Suporte</span></a>\n\n<section style=\"max-width: 420px; margin: 0 auto; padding: 64px 22px 104px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73; text-align: center\">Conta</p>\n<h1 style=\"margin-top: 6px; text-align: center; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">{{title}}</h1>\n<p style=\"margin-top: 14px; text-align: center; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{sub}}</p>\n<sc-if value=\"{{signIn}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{submit}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-mail</label>\n</div>\n<div class=\"ff has-btn\">\n<input id=\"login-pw\" type=\"{{pwType}}\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"login-pw\">Senha</label>\n<button type=\"button\" onClick=\"{{toggle}}\" disabled=\"{{authPending}}\">{{btn}}</button>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"login-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 dígitos ou um código de recuperação\">\n<label for=\"login-otp\">Código de verificação em duas etapas</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 16px\">\n<div style=\"display: flex; align-items: center; gap: 10px; min-height: 44px\">\n<input id=\"login-keep\" type=\"checkbox\" checked style=\"width: 20px; height: 20px; margin: 0; flex: none; accent-color: #0071e3\">\n<label for=\"login-keep\" style=\"font-size: 14px; color: #424245\">Manter a sessão iniciada neste dispositivo</label>\n</div>\n<button type=\"button\" onClick=\"{{toReset}}\" disabled=\"{{authPending}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 14px\">Esqueceu a senha?</button>\n</div>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{submitText}}</button>\n</form>\n</sc-if>\n<sc-if value=\"{{resetting}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{submitReset}}\" style=\"margin-top: 40px; display: flex; flex-direction: column; gap: 18px\">\n<p style=\"font-size: 17px; line-height: 1.47; color: #424245\">Digite o e-mail do seu cadastro. Vamos enviar um código para você criar uma senha nova.</p>\n<div class=\"ff\">\n<input id=\"login-email\" type=\"email\" autocomplete=\"email\" placeholder=\"name@example.com\">\n<label for=\"login-email\">E-mail</label>\n</div>\n<div class=\"ff-row\">\n<div class=\"ff fit\">\n<input id=\"reset-code\" type=\"text\" inputmode=\"numeric\" autocomplete=\"one-time-code\" maxlength=\"6\" placeholder=\"6 dígitos\">\n<label for=\"reset-code\">Código de verificação</label>\n<span class=\"ff-size\" aria-hidden=\"true\">Código de verificação</span>\n</div>\n<button type=\"button\" data-code-button onClick=\"{{sendCode}}\" disabled=\"{{codeWait}}\">{{codeBtn}}</button>\n</div>\n<div class=\"ff\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"new-password\" placeholder=\"Mínimo de 8 caracteres, com letras e números\">\n<label for=\"reset-pw\">Nova senha</label>\n</div>\n<sc-if value=\"{{otpOn}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\">\n<input id=\"reset-otp\" type=\"text\" inputmode=\"text\" autocomplete=\"one-time-code\" maxlength=\"12\" placeholder=\"6 dígitos ou um código de recuperação\">\n<label for=\"reset-otp\">Código de verificação em duas etapas</label>\n</div>\n<p style=\"margin-top: -8px; font-size: 14px; line-height: 1.43; color: #424245\">{{otpNote}}</p>\n</sc-if>\n<sc-if value=\"{{hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{err}}</p></sc-if>\n<sc-if value=\"{{hasInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: #1d7a36\">{{info}}</p></sc-if>\n<div data-auth-captcha hidden style=\"min-width: 0; text-align: center\"></div>\n<button type=\"submit\" class=\"btn lg\" disabled=\"{{busy}}\">{{resetText}}</button>\n<button type=\"button\" onClick=\"{{toLogin}}\" disabled=\"{{authPending}}\" style=\"align-self: center; min-height: 44px; padding: 0 8px; background: none; border: 0; color: #0066cc; font-size: 17px\">Voltar para o login</button>\n</form>\n</sc-if>\n<p style=\"margin-top: 32px; padding-top: 28px; border-top: 1px solid #d2d2d7; text-align: center; font-size: 17px; color: #6e6e73\">Ainda não tem conta? <a href=\"/pt/register/\">Crie agora ›</a></p>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Trilha de navegação\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/pt/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Entrar</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Alugar</p><a href=\"/pt/mac-mini/\">Mac mini</a><a href=\"/pt/mac-studio/\">Mac Studio</a><a href=\"/pt/configure/mac-mini/\">Configurar</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/pt/hosting/\">Colocation</a><a href=\"/pt/hosting/apply/\">Solicitar colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Planos e gift cards</p><a href=\"/pt/cards/\">Todos os produtos</a><a href=\"/pt/account/?tab=orders#cards\">Meus pedidos</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Conta</p><a href=\"/pt/account/\">Meus dispositivos</a><a href=\"/pt/login/\">Entrar</a><a href=\"/pt/register/\">Criar conta</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Suporte</p><a href=\"/pt/support/\">Suporte</a><a href=\"/pt/support/\">Guias de conexão</a><a href=\"/pt/support/\">Fale conosco</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/pt/developers/\">Documentação da API</a><a href=\"/pt/partners/\">Parceiros</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Termos legais</p><a href=\"/pt/legal/terms/\">Termos de Serviço</a><a href=\"/pt/legal/privacy/\">Política de Privacidade</a><a href=\"/pt/legal/refund/\">Política de Reembolso</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">A MacYun é uma empresa independente. Não tem vínculo com a Apple, a OpenAI, a Anthropic, o Google ou qualquer outra marca citada neste site, nem é endossada ou patrocinada por elas. Os nomes de produtos e as marcas pertencem aos respectivos proprietários.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#login/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Português <span class=\"vh\">Escolher idioma</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();