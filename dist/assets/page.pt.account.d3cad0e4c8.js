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
    location.href = '/pt/login/?next=' + encodeURIComponent(location.pathname + location.search);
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
    const L = {"lang": "pt", "money": "US$ {n}", "sep": ".", "dec": ",", "tab1": "Meus dispositivos", "tab2": "Histórico de pedidos", "tab3": "Ajustes da conta", "st_delivered": "Entregue", "st_unpaid": "Aguardando pagamento", "st_cancelled": "Cancelado", "pay_none": "Não pago", "act_pay": "Pagar", "act_progress": "Ver andamento", "act_reorder": "Pedir de novo", "show": "Mostrar", "hide": "Ocultar", "copy": "Copiar", "copied": "Copiado", "code_get": "Enviar código", "err_generic": "Algo deu errado. Tente de novo daqui a pouco.", "err_network": "Não foi possível conectar. Verifique sua conexão e tente de novo.", "err_bad_request": "Algum dado está incorreto. Confira e tente de novo.", "err_bad_email": "Digite um e-mail válido.", "err_bad_login": "E-mail ou senha incorretos.", "err_disabled": "Esta conta foi desativada. Fale com o suporte.", "err_too_many": "Muitas tentativas. Espere alguns minutos e tente de novo.", "err_code_wrong": "Código incorreto.", "err_code_expired": "O código expirou. Peça um novo.", "err_code_format": "Digite o código de 6 dígitos que enviamos por e-mail.", "err_email_taken": "Este e-mail já está cadastrado. Você pode entrar direto.", "err_weak_password": "A senha precisa ter pelo menos 8 caracteres, com letras e números.", "err_pw_mismatch": "As senhas não são iguais.", "err_bad_password": "A senha atual está incorreta.", "err_agree": "Primeiro aceite os Termos de Serviço, a Política de Reembolso e a Política de Privacidade.", "err_agree_terms": "Primeiro aceite os Termos de Serviço e a Política de Privacidade.", "err_fill": "Preencha todos os campos.", "err_login_required": "Entre na sua conta primeiro.", "err_pay_unavailable": "O pagamento não está disponível agora. Tente mais tarde ou fale com o suporte.", "err_too_many_unpaid": "Você tem pedidos demais sem pagamento. Pague ou cancele alguns antes.", "err_bad_pay_method": "Esta forma de pagamento não está disponível agora. Escolha outra.", "err_not_unpaid": "Este pedido não está mais aguardando pagamento. Atualize a página.", "err_cannot_renew": "Não é possível renovar este dispositivo agora. Fale com o suporte.", "err_not_found": "Não encontramos isso. Atualize a página.", "submitting": "Enviando…", "loading": "Carregando…", "login_title": "Entre na sua conta", "login_sub": "Gerencie seus dispositivos e pedidos.", "sign_in": "Entrar", "register": "Criar conta", "renew": "Renovar", "reset_title": "Redefina sua senha", "reset_sub": "Use um código enviado para o seu e-mail para criar uma senha nova.", "signing_in": "Entrando…", "reset_go": "Redefinir senha e entrar", "code_again": "Reenviar ({n} s)", "code_sent_to": "Enviamos um código para {email}. Ele vale por 10 minutos.", "st_running": "Em uso", "st_preorder": "Reservado", "st_expired": "Vencido", "st_refunded": "Reembolsado", "act_view": "Ver", "row_ip": "Endereço IP dedicado", "row_ssh_user": "Usuário SSH", "row_ssh_password": "Senha SSH", "row_ssh": "Comando SSH", "row_uu_code": "Código do dispositivo no UU Remote", "row_uu_password": "Senha do UU Remote", "row_sun_id": "ID do Sunlogin", "row_sun_code": "Código de acesso do Sunlogin", "ai_active": "Ativa", "ai_pending": "Em ativação", "pending_note": "Recebemos seu pagamento. Esta configuração está sem estoque no momento, então ela vai estar ativada até {time}. Quando estiver pronta, os dados de conexão aparecem aqui e avisamos você por e-mail.", "expired_note": "O aluguel venceu em {date}. Se você renovar dentro do prazo de guarda dos dados, volta a usar tudo como estava.", "order_line": "Pedido {no}", "dates": "Entregue em {start} · Vence em {end}", "dc_tw": "Data center em Phnom Penh", "renew_close": "Fechar", "renew_go": "Pagar {total}", "renew_note": "Acrescenta {months} a partir do vencimento atual. A máquina e seus dados continuam iguais.", "renew_tag": "Renovação", "pw_saved": "Senha alterada. Você saiu da conta nos outros dispositivos.", "tab_tickets": "Chamados", "new_ticket": "Novo chamado", "cancel": "Cancelar", "no_device": "Não é sobre um equipamento específico", "no_device_sub": "Conta, pagamento ou outro assunto", "cat_connect": "Não consigo conectar", "cat_network": "Rede e velocidade", "cat_hardware": "Falha de hardware ou do sistema", "cat_ai": "Assinatura de IA", "cat_billing": "Cobrança e renovação", "cat_other": "Outro assunto", "st_t_open": "Em andamento", "st_t_answered": "Respondido", "st_t_closed": "Encerrado", "ticket_meta": "Chamado {no} · atualizado {time}", "who_me": "Você", "who_staff": "Suporte MacYun", "colon": ": ", "view_thread": "Ver conversa", "hide_thread": "Ocultar", "reply_label": "Resposta", "reply_hint": "Acrescente detalhes ou responda às perguntas do suporte", "reply_send": "Enviar resposta", "close_ticket": "Encerrar chamado", "closed_note": "Este chamado foi encerrado. Se o problema voltar, é só responder aqui embaixo que ele é reaberto.", "ticket_send": "Enviar chamado", "ticket_sent": "Recebemos seu chamado. Avisamos por e-mail quando respondermos, e você pode acompanhar por aqui a qualquer momento.", "err_ticket_short": "Descreva o problema com um pouco mais de detalhe.", "err_ticket_cat": "Escolha o tipo de problema.", "err_too_many_tickets": "Você tem muitos chamados em aberto. Encerre primeiro os que já foram resolvidos.", "sample_q1": "Desde hoje de manhã o SSH está lento e os downloads estão em mais ou menos metade da velocidade normal.", "sample_a1": "Encontramos a causa: um link de saída do data center ficou congestionado hoje de manhã e já voltou ao normal. Pode testar de novo? Se continuar lento, é só responder este chamado.", "sample_q2": "O ChatGPT Pro pede para verificar a conta quando eu entro. Vocês podem resolver?", "sample_a2": "Refizemos a verificação na sua máquina e já está funcionando normalmente. Vamos encerrar o chamado por enquanto; se precisar, é só responder.", "tab_balance": "Saldo", "tab_api": "API", "w_note_plain": "Escolha “Saldo da conta” ao contratar ou renovar e o valor sai daqui.", "w_note_credit": "Se o saldo não bastar, você pode ativar máquinas com o seu limite de crédito. O valor devido precisa ser quitado em até {days} dias.", "w_debt": "Você deve {amount}. Adicione saldo até {date}.", "w_overdue": "Os {amount} que você deve venceram em {date}. Até quitar, não é possível ativar nem renovar máquinas; as que você está usando continuam funcionando.", "w_topup": "Ir para o pagamento", "w_topup_go": "Pagar {amount}", "w_note_alipay": "O Alipay cobra em iuanes, com US$ 1 = ¥ {rate}.", "w_note_usdt": "Você paga em USDT o valor em dólares. A rede é escolhida na página de pagamento.", "w_custom": "Outro valor", "w_paid": "Sua recarga chegou e o saldo foi atualizado.", "w_waiting": "Estamos confirmando o pagamento. O saldo é atualizado sozinho quando ele chegar, então você já pode sair desta página.", "w_dev": "Simular pagamento (modo de desenvolvimento)", "k_topup": "Recarga", "k_charge": "Cobrança", "k_refund": "Reembolso", "k_adjust": "Ajuste", "t_order": "Pedido {no}", "more": "Ver movimentações anteriores", "sample_adjust": "Compensação por falha de rede", "sample_key": "Servidor de CI", "api_apply": "Enviar solicitação", "api_rejected": "Sua última solicitação não foi aprovada. Você pode enviar de novo com mais detalhes.", "api_review_note": "Observação da nossa equipe: {note}", "vol_0": "1–5 máquinas", "vol_1": "6–20 máquinas", "vol_2": "21–100 máquinas", "vol_3": "Mais de 100", "scope_read": "Somente leitura", "scope_read_sub": "Consulta conta, configurações, pedidos e dispositivos, sem senhas de máquinas", "scope_trade": "Pedidos", "scope_trade_sub": "Também contrata, renova e lê os dados de conexão", "key_meta": "Criada em {created} · {used}", "key_used": "último uso em {time}, de {ip}", "key_unused": "ainda não usada", "key_ips": "IPs permitidos: {ips}", "key_any_ip": "Qualquer IP", "key_create": "Criar chave", "key_revoke": "Revogar", "key_revoke_confirm": "Os programas que usam esta chave vão parar de funcionar na hora. Revogar?", "key_done": "Já guardei", "keys_left": "Ainda dá para criar {n}", "err_bad_amount": "Digite um valor inteiro entre 10 e 10.000 dólares.", "err_insufficient_funds": "O saldo e o crédito disponível não cobrem este pedido. Adicione saldo ou escolha outra forma de pagamento.", "err_account_overdue": "Sua dívida está vencida. Adicione saldo para voltar a ativar ou renovar máquinas.", "err_use_case_short": "Conte um pouco mais sobre como você vai usar (pelo menos 20 caracteres).", "err_already_applied": "Você já enviou uma solicitação. Vamos responder por e-mail.", "err_api_closed": "No momento, não estamos aceitando novas solicitações de API.", "err_api_suspended": "O acesso da sua conta à API está suspenso. Fale com o suporte.", "err_api_not_approved": "O acesso à API ainda não foi aprovado.", "err_too_many_keys": "Você chegou ao número máximo de chaves. Revogue uma que não usa mais.", "err_key_name": "Dê um nome para a chave.", "err_bad_ip": "A lista de IPs tem um endereço que não reconhecemos. Confira o formato.", "autorenew_on": "Ativar renovação automática", "autorenew_off": "Desativar renovação automática", "autorenew_note": "A renovação automática está ativada: 2 dias antes do fim, renovamos 1 mês com o seu saldo. Se o saldo não bastar, avisamos por e-mail.", "self_title": "Manutenção", "self_reboot": "Reiniciar", "self_reset": "Redefinir", "self_reset_close": "Cancelar", "self_idle": "Se o Mac travar ou você não conseguir se conectar, reinicie-o você mesmo por aqui.", "self_reboot_running": "Reiniciando. Você poderá se conectar de novo em cerca de 2 minutos.", "self_reset_running": "Redefinindo. Leva cerca de 10 minutos. As senhas de conexão vão mudar e avisaremos por e-mail quando terminar.", "self_done_reboot": "Reiniciado em {time}.", "self_done_reset": "Redefinido em {time}. As senhas de conexão são novas.", "self_failed": "O que você iniciou em {time} não terminou. Já fomos avisados e vamos resolver.", "self_offline": "Não é possível acessar este Mac agora, e já fomos avisados. Quando ele voltar, o tempo fora do ar será somado ao seu aluguel automaticamente.", "self_unavailable": "Este Mac ainda não permite reiniciar nem redefinir por aqui. Se precisar, abra um chamado.", "self_old": "O agente de gerenciamento está sendo atualizado. Tente de novo em alguns minutos.", "reset_warn": "A redefinição apaga sua conta de usuário neste Mac, com todos os arquivos e configurações de apps, e a substitui por uma conta nova. As senhas de login e de acesso remoto também mudam. Não dá para desfazer, então faça backup do que precisar antes. O macOS e os apps pré-instalados continuam.", "reset_erase": "Redefinir e apagar tudo", "reboot_confirm": "Reiniciar este Mac agora? Tudo o que estiver em execução será fechado.", "comp_line": "{time}: fora do ar por cerca de {minutes} minutos; adicionamos {hours} horas ao seu aluguel.", "comp_manual": "{time}: adicionamos {hours} horas ao seu aluguel.", "receipt": "Recibo", "bill_saved": "Salvo. Os novos recibos vão mostrar esses dados.", "err_captcha_failed": "A verificação de segurança não foi concluída. Tente de novo.", "err_machine_offline": "Não é possível acessar este Mac agora, então o comando não pode ser executado. Já fomos avisados.", "err_job_running": "A última reinicialização ou redefinição ainda não terminou. Aguarde um pouco.", "err_locked": "Este aluguel terminou. Renove primeiro.", "err_inactive": "Este dispositivo não está ativo.", "err_no_agent": "Este Mac não tem autoatendimento. Abra um chamado.", "err_agent_old": "O agente de gerenciamento está sendo atualizado. Tente de novo em alguns minutos.", "err_webhook_https_only": "A URL do webhook precisa começar com https://.", "err_webhook_bad_url": "Esta URL não pode ser usada como webhook.", "err_webhook_private_address": "A URL do webhook precisa apontar para um endereço público, não privado ou local.", "err_webhook_unresolvable": "Este nome de host não resolve. Verifique a URL.", "err_webhook_limit": "Você pode ter até 5 endpoints. Exclua um primeiro.", "wh_all": "Todos os eventos", "wh_all_sub": "Inclusive os que adicionarmos depois", "wh_add": "Adicionar", "wh_test": "Enviar teste", "wh_delete": "Excluir", "wh_enable": "Ativar de novo", "wh_last_ok": "Última entrega: {time}", "wh_never": "Nada entregue ainda", "wh_fail": "Último erro: {error}", "wh_off": "Desativado: {why}", "wh_left": "Você pode adicionar mais {n}", "wh_test_sent": "Evento de teste enviado. Ele chega em alguns segundos.", "wh_delete_confirm": "Excluir este endpoint? Ele não vai mais receber eventos.", "wh_secret_title": "Segredo de assinatura", "wh_secret_note": "É a única vez que ele aparece completo: copie agora. Use-o para conferir o cabeçalho Macyun-Signature de cada requisição.", "ev_order_paid": "Pedido pago", "ev_device_ready": "Máquina pronta", "ev_device_renewed": "Aluguel renovado", "ev_device_expiring": "Vence em breve (7, 3 e 1 dia antes)", "ev_device_expired": "Aluguel vencido", "ev_device_released": "Máquina recolhida", "ev_device_compensated": "Compensação por queda", "ev_device_reset": "Redefinição concluída", "ev_order_refunded": "Pedido reembolsado", "otp_note": "Esta conta usa verificação em duas etapas. Digite o código de 6 dígitos do seu app autenticador ou, se estiver sem o celular, um dos seus códigos de recuperação.", "err_otp_required": "Digite o código de verificação em duas etapas.", "err_bad_otp": "O código está errado ou já foi usado. Digite o código de 6 dígitos mais recente do seu app autenticador ou um código de recuperação que você ainda não usou.", "blurb_mini": "Com chip M4, M6 ou M5 Pro", "blurb_studio": "Com chip M5 Max ou M5 Ultra", "chip": "chip {c}", "tier": "{name} · plano de US$ {usd}", "tier_full": "{name} (plano de US$ {usd})", "term1": "Mensal", "term3": "Trimestral", "term6": "Semestral", "term12": "Anual", "off": "{p}% de desconto", "pay_alipay": "Alipay", "pay_alipay_sub": "Escaneie o QR code ou pague pelo app", "pay_wechat": "WeChat Pay", "pay_wechat_sub": "Escaneie o QR code com o WeChat", "cpu": "CPU de {n} núcleos", "gpu": "GPU de {n} núcleos", "mem": "{n} GB de memória unificada", "ssd": "SSD de {s}", "size_gb": "{n} GB", "size_tb": "{n} TB", "months": "one={n} mês|other={n} meses", "delta_plus": "+ {p}/mês", "delta_minus": "− {p}/mês", "from": "A partir de {p}/mês", "chip_sub": "{cpu} · {gpu}", "chip_sub_from": "{cpu} · {gpu} ou mais", "variant": "{cpu}, {gpu}", "needs": "Requer a {gpu}", "none": "Nenhuma", "none_sub": "Sem assinatura", "official": "Preço oficial: {p}/mês", "term_sub": "{months} · {tag}", "per_month_eq": "Equivale a {p}/mês", "short": "{chip} · {mem} · {ssd}", "line": "{chip}, {cpu}, {gpu}, {mem}, {ssd}. Hospedado no nosso data center em Phnom Penh, com banda larga residencial dedicada e IP dedicado.", "list_sep": ", ", "term_line": "{label} · {months}", "guard_title": "Garantia contra suspensão", "guard_sub": "Se o fornecedor suspender a conta durante a assinatura, enviamos outra do mesmo plano sem custo em até 48 horas. Só para programar neste equipamento.", "guard_name": "{name} com garantia contra suspensão", "stock_in": "Em estoque · ativação automática após o pagamento", "stock_pre": "Reserva · pronto em até 72 horas", "stock_unknown": "Em estoque: na hora · Reserva: em até 72 horas", "cny": "CN¥ {n}", "pay_cny": "Você paga {cny} com {method} · US$ 1 = CN¥ {rate}", "pay_via": "Pagamento com {method}", "notify_to": "Avisos e faturas vão para o e-mail da sua conta, {email}.", "notify_account": "Avisos e faturas vão para o e-mail da sua conta.", "promo_apply": "Aplicar", "promo_checking": "Verificando…", "promo_applied": "Cupom {code} aplicado", "promo_remove": "Remover", "promo_row": "Cupom {code}", "promo_invalid": "Este cupom não é válido. Confira e tente de novo.", "promo_expired": "Este cupom expirou.", "promo_not_started": "Este cupom ainda não pode ser usado.", "promo_used_up": "Este cupom já atingiu o limite de usos.", "promo_wrong_model": "Este cupom não vale para este modelo.", "promo_min_months": "Para usar este cupom, escolha um prazo de aluguel mais longo.", "promo_new_only": "Este cupom vale só para aluguéis novos, não para renovações.", "promo_already_used": "Você já usou este cupom.", "submit": "Fazer o pedido e pagar", "pay_usdt": "Criptomoeda", "pay_usdt_sub": "Pague em USDT na rede que preferir", "pay_balance": "Saldo da conta", "pay_balance_sub": "{n} disponíveis", "pay_usdt_line": "Pague {usd} em USDT", "pay_balance_line": "{usd} descontados do saldo da conta", "member_row": "Seu desconto de cliente", "member_ai_row": "Seu desconto em assinaturas de IA", "err_email_unavailable": "Este e-mail não pode ser usado para comprar sem conta. Use outro e-mail ou entre na sua conta e faça o pedido.", "err_guest_unpaid": "Este e-mail tem muitos pedidos sem pagamento. Pague-os primeiro ou espere até que sejam cancelados automaticamente.", "err_signed_in": "Você já entrou na sua conta. Atualize a página e faça o pedido de novo.", "load_failed": "Não foi possível carregar os produtos. Atualize a página e tente de novo.", "empty": "Nenhum produto cadastrado no momento", "st_in": "Em estoque", "st_pre": "Reserva", "st_out": "Esgotado", "cta_buy": "Comprar ›", "cta_view": "Ver ›", "sample_steam": "Steam Wallet Card (US)", "sample_steam_eu": "Steam Wallet Card (EU)", "sample_apple": "Apple Gift Card (US)", "sample_play": "Google Play Gift Card (US)", "sample_region": "Só para contas dos EUA", "sample_region_eu": "Só para contas da zona do euro", "sample_intro": "Claude Pro para uma pessoa, comprado por mês.", "sample_how1": "Depois de pagar, veja o seu código na página do pedido.", "sample_how2": "Siga as instruções da página do pedido para ativar.", "sample_how3": "Algum problema? Fale com o suporte informando o número do pedido.", "eyebrow": "Planos e gift cards", "eyebrow_no": "Pedido {no}", "p_title_loading": "Carregando o produto.", "p_title_missing": "Não encontramos este produto.", "p_not_found": "Talvez ele não esteja mais à venda ou o link esteja incompleto.", "back_all": "Ver todos os produtos ›", "balance_signin": "Disponível depois de entrar", "left_n": "Em estoque, restam {n}", "st_in_long": "Em estoque, entrega na hora do pagamento", "st_pre_long": "Reserva, entrega em até {h} horas", "ship_now": "Entrega na hora do pagamento", "ship_pre": "Reserva, entrega em até {h} horas", "qty_hint": "Até {n} unidades por pedido.", "submit_login": "Entrar para comprar", "err_not_for_sale": "Este produto não está à venda agora. Atualize a página para ver as outras opções.", "err_bad_quantity": "Essa quantidade não é válida. Escolha de novo.", "err_over_limit": "Este produto tem um limite diário de compra e você já chegou a ele. Tente de novo amanhã.", "err_out_of_stock": "Esta opção acabou de esgotar. Escolha outra.", "err_not_delivered": "Este pedido ainda não foi entregue.", "step_ship": "Entrega", "step_view": "Ver códigos", "state_wait": "Reservado, entrega até {time}", "state_ready": "Prontos para ver", "state_shown": "Vistos", "title_sent": "Seu pedido foi entregue.", "sub_sent": "Seus códigos estão prontos; veja abaixo.", "sub_shown": "Seus códigos estão abaixo. Use-os logo.", "title_wait": "Pagamento recebido: seu pedido está reservado.", "sub_wait": "{item} está sem estoque no momento e será entregue até {time}. Avisamos você por e-mail assim que estiver pronto.", "foot_wait": "Até a entrega, você pode pedir o reembolso integral ao suporte quando quiser.", "sub_card_refunded": "Seu dinheiro foi devolvido. No e-mail que enviamos, você vê para onde.", "copy_all": "Copiar tudo", "download": "Baixar como arquivo de texto", "codes_note": "Se algum código não funcionar, fale com o suporte e informe o número do pedido.", "reveal": "Mostrar códigos", "card_view_codes": "Ver códigos", "badge_new": "Novo", "badge_hot": "Popular", "badge_sale": "Oferta", "badge_pick": "Recomendado", "sample_pro": "Plano individual, comprado por mês", "sample_max5": "5 vezes o uso do Pro, a cada 5 horas e por semana", "sample_max20": "10 vezes o uso semanal do Pro", "sample_m1": "1 mês", "sample_m3": "3 meses", "sample_m6": "6 meses", "sample_m12": "12 meses", "hl_label": "Destaques", "sample_hl1": "Em estoque, entregue assim que você paga", "sample_hl2": "Por mês, pelo tempo que você precisar", "sample_hl3": "Pague com Alipay ou USDT", "sample_body": "Claude Pro para uma pessoa, ideal para quem usa o Claude todos os dias. Depois de pagar, veja o código na página do pedido e resgate na sua própria conta seguindo os passos mostrados ali.", "sample_note1": "Somente para contas pessoais. Antes de resgatar, confira se você entrou na conta que quer atualizar.", "sample_note2": "Um código mostrado conta como entregue e não é reembolsado por desistência.", "skip_content": "Saltar para o conteúdo principal", "code_example": "Exemplo de código", "script_unavailable": "Esta funcionalidade precisa de JavaScript. Atualiza a página ou contacta o suporte.", "retry": "Tentar novamente", "status_unavailable": "O estado atual está temporariamente indisponível.", "checking_payment": "Estamos a verificar o pagamento. Se já pagaste, consulta o estado novamente daqui a pouco.", "confirm_payment": "Confirma o montante a pagar agora: {amount}.", "price_changed": "O orçamento mudou. Envia de novo o pedido para rever e confirmar o montante atualizado.", "billing_duplicate_unknown": "Não foi possível confirmar o resultado. Repete a operação ou verifica primeiro as encomendas e o saldo."};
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
        orderHref: '/pt/orders/?no=' + encodeURIComponent(d.order_no || ''),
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
          if (!live) { location.href = '/pt/orders/'; return; }
          if (s.rbusy || !pays[payIdx]) return;
          const pk = pays[payIdx].key;
          const path = '/api/devices/' + d.id + '/renew';
          this.setState({ rbusy: true, rerr: '' });
          MacyunRT.checkout(path, path + '/quote', { months, pay_method: pk, lang: L.lang }, { months }, me.id, approve(pk)).then((r) => {
            if (r.status === 401) { this.signIn(); return; }
            if (!r.ok) { this.setState({ rbusy: false, rerr: r.cancelled ? '' : checkoutError(r) }); return; }
            location.href = r.data.pay_url || ('/pt/orders/?no=' + encodeURIComponent(r.data.no));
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
      const view = '/pt/cards/order/?no=' + encodeURIComponent(o.no);
      const act = { unpaid: L.act_pay, preorder: L.act_progress, delivered: L.card_view_codes }[o.status] || L.act_view;
      return { no: o.no, item: o.product + ' · ' + o.label, qty: o.qty, amount: usd(o.total), ...(opill[o.status] || opill.unpaid), action: act, href: view,
               hasReceipt: !!receipts['c:' + o.no], receiptHref: receipts['c:' + o.no] ? receiptHref(receipts['c:' + o.no]) : '', receiptText: L.receipt };
    });
    const orderRows = (orders || []).map((o) => {
      const view = '/pt/orders/?no=' + encodeURIComponent(o.no);
      const act = {
        unpaid: [L.act_pay, view], preorder: [L.act_progress, view], delivered: [L.act_view, view], refunded: [L.act_view, view],
        cancelled: [L.act_reorder, o.model === 'Mac Studio' ? '/pt/configure/mac-studio/' : '/pt/configure/mac-mini/']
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
        if (!live) { location.href = '/pt/login/'; return; }
        MacyunRT.api('POST', '/api/auth/logout').then(() => {
          if (window.MacyunNav) window.MacyunNav.signedOut();
          location.href = '/pt/login/';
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

MacyunRT.mount(Component, {"live": true}, "<div>\n\n<nav class=\"gn\" aria-label=\"Navegação principal\">\n<div class=\"gn-in\" style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box\">\n<a class=\"gn-logo\" href=\"/pt/\"><img src=\"/assets/brand-mark.png?v=ff7ec5f02d\" width=\"30\" height=\"30\" alt=\"\">MacYun</a>\n<button type=\"button\" class=\"gn-menu\" aria-expanded=\"false\" aria-controls=\"gn-list\" aria-label=\"Menu\"><span></span></button>\n<div class=\"gn-list\" id=\"gn-list\">\n<div class=\"gn-links\">\n<a href=\"/pt/mac-mini/\">Mac mini</a>\n<a href=\"/pt/mac-studio/\">Mac Studio</a>\n<a href=\"/pt/hosting/\">Colocation</a>\n<a href=\"/pt/cards/\">Planos e gift cards<span class=\"gn-new\">Novo</span></a>\n<a href=\"/pt/support/\">Suporte</a>\n</div>\n<div class=\"gn-acct\">\n<a class=\"gn-dev\" href=\"/pt/account/\">Meus dispositivos</a>\n<a class=\"gn-login\" href=\"/pt/login/\">Entrar</a>\n<div class=\"gn-me\">\n<button type=\"button\" class=\"gn-me-btn\" aria-expanded=\"false\" aria-controls=\"gn-me-menu\" aria-label=\"Menu da conta\"><span class=\"gn-av\" aria-hidden=\"true\"></span><svg aria-hidden=\"true\" width=\"12\" height=\"12\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m6 9 6 6 6-6\"/></svg></button>\n<div class=\"gn-me-menu\" id=\"gn-me-menu\">\n<p class=\"gn-me-mail\"></p>\n<a href=\"/pt/account/?tab=overview\">Visão geral da conta</a>\n<a href=\"/pt/account/?tab=devices\">Meus dispositivos</a>\n<a href=\"/pt/account/?tab=orders\">Histórico de pedidos</a>\n<a href=\"/pt/account/?tab=orders#cards\">Pedidos de planos e gift cards</a>\n<a href=\"/pt/account/?tab=balance\">Saldo</a>\n<a href=\"/pt/account/?tab=tickets\">Chamados</a>\n<a href=\"/pt/account/?tab=settings\">Ajustes da conta</a>\n<button type=\"button\" class=\"gn-out\">Sair</button>\n</div>\n</div>\n<a class=\"gn-lang\" href=\"/choose-language/#account/\"><svg aria-hidden=\"true\" width=\"15\" height=\"15\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Português <span class=\"vh\">Escolher idioma</span></a>\n</div>\n</div>\n</div>\n</nav>\n<main id=\"main\" tabindex=\"-1\">\n\n<header style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 64px\">\n<p style=\"font-size: 17px; font-weight: 600; line-height: 1.24; color: #6e6e73\">Conta</p>\n<h1 style=\"margin-top: 6px; font-size: clamp(34px, 4.4vw, 48px); font-weight: 600; letter-spacing: -0.015em; line-height: 1.08\">Meus dispositivos</h1>\n<p style=\"margin-top: 14px; max-width: 720px; font-size: 21px; line-height: 1.38; color: #6e6e73\">{{email}} · <button type=\"button\" onClick=\"{{logout}}\" style=\"padding: 0; background: none; border: 0; color: #0066cc; font-size: inherit\">Sair</button></p>\n</header>\n\n<section style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 32px; padding-bottom: 104px\">\n<sc-if value=\"{{loading}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; color: #6e6e73\">{{loadingText}}</p></sc-if>\n<sc-if value=\"{{loadFailed}}\"><p role=\"alert\" style=\"margin-top: 16px\">{{loadError}}</p><button type=\"button\" class=\"btn2\" onClick=\"{{retry}}\">{{retryText}}</button></sc-if>\n<sc-if value=\"{{showTabs}}\" hint-placeholder-val=\"{{ true }}\">\n<div class=\"acct-tabs\" style=\"display: flex; flex-wrap: wrap; gap: 0 36px; border-bottom: 1px solid #d2d2d7\">\n<sc-for list=\"{{tabs}}\" as=\"t\" hint-placeholder-count=\"6\">\n<button id=\"account-tab-{{t.index}}\" type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 48px; padding: 0; background: none; border: 0; border-bottom: 2px solid {{t.line}}; margin-bottom: -1px; font-size: 17px; font-weight: {{t.weight}}; color: {{t.ink}}\">{{t.name}}</button>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{ready}}\" hint-placeholder-val=\"{{ true }}\">\n<sc-if value=\"{{showMac}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{noDevices}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Você ainda não alugou nenhum dispositivo</h2>\n<p style=\"margin-top: 8px; font-size: 17px; line-height: 1.47; color: #424245\">Escolha uma configuração e pague. Se houver estoque, a máquina é ativada na hora e os dados de conexão aparecem aqui.</p>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; gap: 12px\"><a class=\"btn\" href=\"/pt/configure/mac-mini/\">Configurar Mac mini</a><a class=\"btn2\" href=\"/pt/configure/mac-studio/\">Configurar Mac Studio</a></div>\n</div>\n</sc-if>\n<sc-for list=\"{{devices}}\" as=\"d\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 16px\">\n<div style=\"display: flex; align-items: center; gap: 18px\">\n<div aria-hidden=\"true\" style=\"flex: none; width: 64px; height: 64px; border-radius: 16px; background: #fff; display: flex; align-items: center; justify-content: center\"><svg aria-hidden=\"true\" width=\"30\" height=\"30\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"#1d1d1f\" stroke-width=\"1.2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><rect x=\"3\" y=\"8\" width=\"18\" height=\"8\" rx=\"2.5\"/><path d=\"M7 12h.01M17 12h.01\"/></svg></div>\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">{{d.name}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.spec}}</p>\n</div>\n</div>\n<span style=\"display: inline-flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{d.pillBg}}; color: {{d.pillInk}}; font-size: 13px; font-weight: 600\"><span aria-hidden=\"true\" style=\"width: 8px; height: 8px; border-radius: 50%; box-sizing: border-box; {{d.pillDot}}\"></span>{{d.pillText}}</span>\n</div>\n<sc-if value=\"{{d.active}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 24px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">Dados de conexão <span style=\"font-weight: 400; color: #6e6e73\">· SSH, UU Remote, Sunlogin</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.rows}}\" as=\"r\" hint-placeholder-count=\"8\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt style=\"color: #6e6e73\">{{r.label}}</dt><dd style=\"display: flex; align-items: center; gap: 12px; min-width: 0\"><span style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; overflow-wrap: anywhere\">{{r.value}}</span><sc-if value=\"{{r.secret}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{r.toggle}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.toggleText}}</button></sc-if><button type=\"button\" onClick=\"{{r.copy}}\" style=\"min-height: 44px; padding: 0 4px; background: none; border: 0; color: #0066cc; font-size: 14px\">{{r.copyText}}</button></dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasAi}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 8px 24px\">\n<h3 style=\"padding: 16px 0 12px; font-size: 14px; font-weight: 600; line-height: 1.43\">Assinaturas de IA <span style=\"font-weight: 400; color: #6e6e73\">· Ativadas por nós nesta máquina</span></h3>\n<dl style=\"font-size: 14px; line-height: 1.43\">\n<sc-for list=\"{{d.ai}}\" as=\"a\" hint-placeholder-count=\"2\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 16px; min-height: 52px; border-top: 1px solid #e8e8ed\"><dt>{{a.name}}</dt><dd style=\"color: {{a.ink}}; font-weight: 600\">{{a.status}}</dd></div>\n</sc-for>\n</dl>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasSelf}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 16px; background: #fff; border-radius: 12px; padding: 16px 24px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px 24px\">\n<div style=\"min-width: 0; max-width: 640px\">\n<h3 style=\"font-size: 14px; font-weight: 600; line-height: 1.43\">{{d.selfTitle}}</h3>\n<p role=\"status\" style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{d.selfInk}}\">{{d.selfText}}</p>\n</div>\n<sc-if value=\"{{d.selfButtons}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 4px 24px\">\n<button type=\"button\" onClick=\"{{d.reboot}}\" disabled=\"{{d.selfBusy}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.rebootText}}</button>\n<sc-if value=\"{{d.canReset}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.toggleReset}}\" disabled=\"{{d.selfBusy}}\" aria-expanded=\"{{d.resetOpen}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e\">{{d.resetText}}</button></sc-if>\n</div>\n</sc-if>\n</div>\n<sc-if value=\"{{d.resetOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{d.resetGo}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 14px\">\n<p role=\"alert\" style=\"max-width: 680px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.resetWarn}}</p>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"reset-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"reset-pw\">Senha atual</label>\n</div>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{d.selfBusy}}\" style=\"background: #b3261e\">{{d.resetGoText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{d.hasSelfErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; line-height: 1.43; color: #b3261e\">{{d.selfErr}}</p></sc-if>\n<sc-for list=\"{{d.comps}}\" as=\"c\" hint-placeholder-count=\"1\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{c.text}}</p>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{d.hasNote}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 20px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{d.note}}</p>\n</sc-if>\n<div style=\"margin-top: 20px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 28px\">\n<p style=\"font-size: 14px; line-height: 1.43; color: #6e6e73\">{{d.dates}}</p>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 8px 28px\">\n<a href=\"/pt/support/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Guias de conexão ›</a>\n<sc-if value=\"{{d.canReport}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{d.report}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">Relatar um problema ›</button></sc-if>\n<sc-if value=\"{{d.pending}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{d.orderHref}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Ver andamento ›</a></sc-if>\n<sc-if value=\"{{d.canAuto}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{d.toggleAuto}}\" aria-pressed=\"{{d.autoOn}}\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc\">{{d.autoText}}</button></sc-if>\n<sc-if value=\"{{d.canRenew}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" class=\"btn\" onClick=\"{{d.toggleRenew}}\">{{d.renewBtn}}</button></sc-if>\n</div>\n</div>\n<sc-if value=\"{{d.autoOn}}\" hint-placeholder-val=\"{{ false }}\">\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #1d7a36\">{{d.autoNote}}</p>\n</sc-if>\n<sc-if value=\"{{d.renewOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 20px; background: #fff; border-radius: 12px; padding: 24px\">\n<h3 style=\"font-size: 17px; font-weight: 600; line-height: 1.24\">Renovar {{d.name}}</h3>\n<div style=\"margin-top: 14px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.terms}}\" as=\"t\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{t.on}}\" onClick=\"{{t.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{t.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{t.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{t.sub}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px\">\n<sc-for list=\"{{d.pays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span></button>\n</sc-for>\n</div>\n<div style=\"margin-top: 16px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"button\" class=\"btn\" onClick=\"{{d.renewGo}}\" disabled=\"{{d.renewBusy}}\">{{d.renewGoText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{d.renewNote}}</span>\n</div>\n<sc-if value=\"{{d.hasRenewErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 10px; font-size: 14px; color: #b3261e\">{{d.renewErr}}</p></sc-if>\n</div>\n</sc-if>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showOrders}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 16px; overflow-x: auto\">\n<sc-if value=\"{{noOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 24px 0; font-size: 17px; color: #6e6e73\">Ainda não há pedidos.</p></sc-if>\n<div role=\"table\" aria-label=\"Histórico de pedidos\" style=\"min-width: 900px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">Nº do pedido</span><span role=\"columnheader\">Configuração</span><span role=\"columnheader\">Prazo</span><span role=\"columnheader\">Valor</span><span role=\"columnheader\">Forma de pagamento</span><span role=\"columnheader\">Status</span><span role=\"columnheader\">Ação</span>\n</div>\n<sc-for list=\"{{orders}}\" as=\"o\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.8fr 0.7fr 0.8fr 0.9fr 0.8fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.spec}}</span><span role=\"cell\">{{o.term}}</span><span role=\"cell\">{{o.amount}}</span><span role=\"cell\">{{o.pay}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n<section id=\"cards\" aria-labelledby=\"cards-h\" style=\"margin-top: 48px\">\n<h2 id=\"cards-h\" style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Pedidos de planos e gift cards</h2>\n<sc-if value=\"{{noCardOrders}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 16px 0 8px; font-size: 17px; color: #6e6e73\">Ainda não há pedidos.<a href=\"/pt/cards/\">Comprar agora ›</a></p></sc-if>\n<sc-if value=\"{{hasCardOrders}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"margin-top: 8px; overflow-x: auto\">\n<div role=\"table\" aria-labelledby=\"cards-h\" style=\"min-width: 760px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">Nº do pedido</span><span role=\"columnheader\">Produto</span><span role=\"columnheader\">Quantidade</span><span role=\"columnheader\">Valor</span><span role=\"columnheader\">Status</span><span role=\"columnheader\">Ação</span>\n</div>\n<sc-for list=\"{{cardOrders}}\" as=\"o\" hint-placeholder-count=\"2\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.3fr 2.2fr 0.6fr 0.8fr 0.9fr 1.3fr; gap: 16px; align-items: center; min-height: 64px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{o.no}}</span><span role=\"cell\">{{o.item}}</span><span role=\"cell\">{{o.qty}}</span><span role=\"cell\">{{o.amount}}</span>\n<span role=\"cell\"><span style=\"display: inline-flex; align-items: center; min-height: 26px; padding: 0 12px; border-radius: 980px; background: {{o.bg}}; color: {{o.ink}}; font-size: 12px; font-weight: 600\">{{o.status}}</span></span>\n<span role=\"cell\" style=\"display: flex; flex-wrap: wrap; gap: 0 14px\"><a href=\"{{o.href}}\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.action}}</a><sc-if value=\"{{o.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"><a href=\"{{o.receiptHref}}\" target=\"_blank\" rel=\"noopener\" style=\"display: inline-flex; align-items: center; min-height: 44px\">{{o.receiptText}}</a></sc-if></span>\n</div>\n</sc-for>\n</div>\n</div>\n</sc-if>\n</section>\n</sc-if>\n<sc-if value=\"{{showWallet}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{hasWInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: {{wInfoInk}}\">{{wInfo}}</p></sc-if>\n<sc-if value=\"{{retryTopup}}\"><button class=\"btn2\" type=\"button\" onClick=\"{{checkTopup}}\" style=\"margin-top: 12px\">{{retryText}}</button></sc-if>\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-end; gap: 24px 64px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Saldo da conta</p><p style=\"margin-top: 4px; font-size: 48px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: {{wBalInk}}\">{{wBalance}}</p></div>\n<sc-if value=\"{{wHasCredit}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; gap: 24px 48px\">\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Limite de crédito</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wCredit}}</p></div>\n<div><p style=\"font-size: 14px; font-weight: 600; color: #6e6e73\">Disponível</p><p style=\"margin-top: 4px; font-size: 28px; font-weight: 600; letter-spacing: -0.01em; line-height: 1.1; font-variant-numeric: tabular-nums; color: #1d1d1f\">{{wAvail}}</p></div>\n</div>\n</sc-if>\n</div>\n<p style=\"margin-top: 16px; max-width: 680px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{wNote}}</p>\n<sc-if value=\"{{wHasDebt}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"margin-top: 12px; max-width: 680px; font-size: 17px; line-height: 1.47; font-weight: 600; color: {{wDebtInk}}\">{{wDebt}}</p></sc-if>\n</div>\n<form onSubmit=\"{{topupGo}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Adicione saldo</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Com o saldo na conta, é só escolher “Saldo da conta” ao contratar ou renovar e o valor é descontado na hora, sem precisar pagar toda vez. O saldo fica em dólares americanos.</p>\n</div>\n<div role=\"group\" aria-labelledby=\"w-amt-h\">\n<p id=\"w-amt-h\" style=\"font-size: 14px; font-weight: 600\">Valor</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(130px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{amounts}}\" as=\"m\" hint-placeholder-count=\"5\">\n<button type=\"button\" aria-pressed=\"{{m.on}}\" onClick=\"{{m.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{m.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 56px\"><span style=\"font-size: 17px; font-weight: 600\">{{m.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{wCustom}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 320px\">\n<input id=\"w-amount\" type=\"text\" inputmode=\"numeric\" maxlength=\"5\" placeholder=\"10 – 10000\">\n<label for=\"w-amount\">Outro valor (USD)</label>\n</div>\n</sc-if>\n<div role=\"group\" aria-labelledby=\"w-pay-h\">\n<p id=\"w-pay-h\" style=\"font-size: 14px; font-weight: 600\">Forma de pagamento</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tpays}}\" as=\"p\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{p.on}}\" onClick=\"{{p.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{p.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{p.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{p.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{topupBusy}}\">{{topupText}}</button>\n<span style=\"font-size: 12px; line-height: 1.5; color: #6e6e73\">{{topupNote}}</span>\n</div>\n<sc-if value=\"{{hasTopupErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{topupErr}}</p></sc-if>\n<sc-if value=\"{{showDevTopup}}\" hint-placeholder-val=\"{{ false }}\"><div><button type=\"button\" class=\"btn2\" onClick=\"{{devTopup}}\">{{devTopupText}}</button></div></sc-if>\n</form>\n<div>\n<h2 style=\"margin-top: 20px; font-size: 24px; font-weight: 600; line-height: 1.17\">Extrato do saldo</h2>\n<sc-if value=\"{{noTxns}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 20px 0; font-size: 17px; color: #6e6e73\">Ainda não há movimentações.</p></sc-if>\n<div style=\"margin-top: 12px; overflow-x: auto\">\n<div role=\"table\" aria-label=\"Extrato do saldo\" style=\"min-width: 640px; font-size: 14px; line-height: 1.43; font-variant-numeric: tabular-nums\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; padding: 14px 0; font-size: 12px; color: #6e6e73\">\n<span role=\"columnheader\">Data e hora</span><span role=\"columnheader\">Descrição</span><span role=\"columnheader\" style=\"text-align: right\">Valor</span><span role=\"columnheader\" style=\"text-align: right\">Saldo</span>\n</div>\n<sc-for list=\"{{txns}}\" as=\"x\" hint-placeholder-count=\"4\">\n<div role=\"row\" style=\"display: grid; grid-template-columns: 1.4fr 3fr 1fr 1fr; gap: 16px; align-items: center; min-height: 60px; border-top: 1px solid #d2d2d7\">\n<span role=\"cell\">{{x.at}}</span><span role=\"cell\"><span style=\"font-weight: 600\">{{x.kind}}</span> <span style=\"color: #6e6e73\">{{x.detail}}</span><sc-if value=\"{{x.hasReceipt}}\" hint-placeholder-val=\"{{ false }}\"> · <a href=\"{{x.receiptHref}}\" target=\"_blank\" rel=\"noopener\">{{x.receiptText}}</a></sc-if></span><span role=\"cell\" style=\"text-align: right; font-weight: 600; color: {{x.ink}}\">{{x.amount}}</span><span role=\"cell\" style=\"text-align: right\">{{x.after}}</span>\n</div>\n</sc-for>\n</div>\n</div>\n<sc-if value=\"{{moreTxns}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{loadMore}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{moreText}}</button></sc-if>\n</div>\n</div>\n</sc-if>\n<sc-if value=\"{{showTickets}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px 24px\">\n<p style=\"max-width: 640px; font-size: 17px; line-height: 1.47; color: #424245\">Problemas de conexão, de rede ou de hardware? Conte para a gente aqui. Atendemos por ordem de chegada e avisamos por e-mail quando respondermos.</p>\n<button type=\"button\" class=\"{{composeClass}}\" onClick=\"{{toggleCompose}}\">{{composeText}}</button>\n</div>\n<sc-if value=\"{{composeOpen}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{sendTicket}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Novo chamado</h2>\n<div role=\"group\" aria-labelledby=\"t-dev-h\">\n<p id=\"t-dev-h\" style=\"font-size: 14px; font-weight: 600\">Equipamento afetado</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tdevices}}\" as=\"x\" hint-placeholder-count=\"3\">\n<button type=\"button\" aria-pressed=\"{{x.on}}\" onClick=\"{{x.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{x.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{x.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{x.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div role=\"group\" aria-labelledby=\"t-cat-h\">\n<p id=\"t-cat-h\" style=\"font-size: 14px; font-weight: 600\">Tipo de problema</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(160px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{tcats}}\" as=\"c\" hint-placeholder-count=\"6\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{c.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"t-body\" rows=\"5\" placeholder=\"Por exemplo: desde quando acontece, o que você já tentou e qual mensagem aparece\"></textarea>\n<label for=\"t-body\">Descrição do problema</label>\n</div>\n<sc-if value=\"{{hasTicketErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{ticketErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{ticketBusy}}\">{{sendTicketText}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{hasTicketInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{ticketInfo}}</p></sc-if>\n<sc-if value=\"{{noTickets}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">Você ainda não abriu nenhum chamado.</p></sc-if>\n<sc-for list=\"{{tickets}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 20px\">\n<div style=\"min-width: 0\">\n<h2 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.title}}</h2>\n<p style=\"margin-top: 4px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n</div>\n<span style=\"display: inline-flex; align-items: center; min-height: 30px; padding: 0 14px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 13px; font-weight: 600\">{{k.statusText}}</span>\n</div>\n<sc-if value=\"{{k.showPreview}}\" hint-placeholder-val=\"{{ true }}\"><p style=\"margin-top: 14px; font-size: 17px; line-height: 1.47; color: #424245; overflow-wrap: anywhere\">{{k.preview}}</p></sc-if>\n<sc-if value=\"{{k.open}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 18px; display: flex; flex-direction: column; gap: 10px\">\n<sc-for list=\"{{k.messages}}\" as=\"m\" hint-placeholder-count=\"2\">\n<div style=\"background: {{m.bg}}; border-radius: 12px; padding: 14px 18px\">\n<p style=\"font-size: 12px; line-height: 1.33; color: #6e6e73\">{{m.who}} · {{m.at}}</p>\n<p style=\"margin-top: 6px; font-size: 17px; line-height: 1.47; white-space: pre-wrap; overflow-wrap: anywhere\">{{m.body}}</p>\n</div>\n</sc-for>\n</div>\n<sc-if value=\"{{k.isClosed}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"margin-top: 14px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.closedNote}}</p></sc-if>\n<form onSubmit=\"{{k.send}}\" style=\"margin-top: 16px; display: flex; flex-direction: column; gap: 12px\">\n<div class=\"ff\">\n<textarea id=\"{{k.replyId}}\" rows=\"3\" placeholder=\"{{k.replyHint}}\"></textarea>\n<label for=\"{{k.replyId}}\">{{k.replyLabel}}</label>\n</div>\n<sc-if value=\"{{k.hasErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{k.err}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 24px\">\n<button type=\"submit\" class=\"btn\" disabled=\"{{k.busy}}\">{{k.sendText}}</button>\n<sc-if value=\"{{k.canClose}}\" hint-placeholder-val=\"{{ true }}\"><button type=\"button\" onClick=\"{{k.close}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.closeText}}</button></sc-if>\n</div>\n</form>\n</sc-if>\n<button type=\"button\" onClick=\"{{k.toggle}}\" aria-expanded=\"{{k.open}}\" style=\"margin-top: 12px; min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{k.toggleText}}</button>\n</article>\n</sc-for>\n</div>\n</sc-if>\n<sc-if value=\"{{showApi}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"margin-top: 32px; display: flex; flex-direction: column; gap: 20px\">\n<sc-if value=\"{{apiIntro}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Ative máquinas pela API</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Para equipes que ativam Macs em lote ou de forma automática: seu código consulta configurações e estoque, contrata e renova com o saldo da conta e lê os dados de conexão. O acesso à API é solicitado à parte; depois da aprovação, você já pode criar chaves.</p>\n<a href=\"/pt/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Leia a documentação da API ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiRejected}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #b64400\">{{apiRejectedText}}</p></sc-if>\n<sc-if value=\"{{apiForm}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{applyApi}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Solicite acesso à API</h2>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); gap: 16px\">\n<div class=\"ff\">\n<input id=\"a-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"a-company\">Empresa ou equipe (opcional)</label>\n</div>\n<div class=\"ff\">\n<input id=\"a-site\" type=\"text\" maxlength=\"255\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"a-site\">Site (opcional)</label>\n</div>\n</div>\n<div class=\"ff\">\n<textarea id=\"a-use\" rows=\"4\" placeholder=\"Por exemplo: nosso CI ativa 3 Mac mini por dia para compilar apps iOS e depois renova ou deixa vencer\"></textarea>\n<label for=\"a-use\">Finalidade</label>\n</div>\n<div role=\"group\" aria-labelledby=\"a-vol-h\">\n<p id=\"a-vol-h\" style=\"font-size: 14px; font-weight: 600\">Máquinas por mês (estimativa)</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(140px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{volumes}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600\">{{v.title}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"a-contact\" type=\"text\" maxlength=\"120\" placeholder=\"ID do WeChat ou Telegram\">\n<label for=\"a-contact\">Contato (opcional)</label>\n</div>\n<sc-if value=\"{{hasApplyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{applyErr}}</p></sc-if>\n<div><button type=\"submit\" class=\"btn\" disabled=\"{{applyBusy}}\">{{applyBtn}}</button></div>\n</form>\n</sc-if>\n<sc-if value=\"{{apiPending}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Solicitação recebida</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Vamos analisar o quanto antes e mandar a resposta por e-mail. Enquanto isso, dê uma olhada na documentação da API.</p>\n<a href=\"/pt/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Leia a documentação da API ›</a>\n</div>\n</sc-if>\n<sc-if value=\"{{apiClosed}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">No momento, não estamos aceitando novas solicitações de API</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Se você precisa de máquinas em lote, abra um chamado e conte para a gente.</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiSuspended}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">O acesso à API está suspenso</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Nenhuma das suas chaves funciona no momento. Se tiver dúvidas, abra um chamado.</p>\n</div>\n</sc-if>\n<sc-if value=\"{{apiOn}}\" hint-placeholder-val=\"{{ true }}\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<p style=\"max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Seu código só precisa enviar a chave no cabeçalho da requisição. Chaves somente leitura apenas consultam; chaves de pedidos contratam, renovam e leem os dados de conexão das máquinas, então entregue-as só a código de confiança.</p>\n<a href=\"/pt/developers/\" style=\"font-size: 17px; display: inline-flex; align-items: center; min-height: 44px\">Documentação da API ›</a>\n</div>\n<sc-if value=\"{{hasNewKey}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Sua nova chave está pronta</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Esta é a única vez que a chave completa aparece. Copie agora e guarde em um lugar seguro.</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newKey}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copyKey}}\">{{copyKeyText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneKey}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{noKeys}}\" hint-placeholder-val=\"{{ false }}\"><p style=\"padding: 8px 0; font-size: 17px; color: #6e6e73\">Ainda não há chaves.</p></sc-if>\n<sc-for list=\"{{keys}}\" as=\"k\" hint-placeholder-count=\"2\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{k.name}} <span style=\"display: inline-flex; align-items: center; min-height: 26px; margin-left: 8px; padding: 0 12px; border-radius: 980px; background: {{k.pillBg}}; color: {{k.pillInk}}; font-size: 12px; font-weight: 600; vertical-align: middle\">{{k.scope}}</span></h3>\n<p style=\"margin-top: 6px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 14px; color: #424245\">{{k.hint}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.meta}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{k.ips}}</p>\n</div>\n<button type=\"button\" onClick=\"{{k.revoke}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{k.revokeText}}</button>\n</article>\n</sc-for>\n<form onSubmit=\"{{makeKey}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Crie uma chave</h3>\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-name\" type=\"text\" maxlength=\"60\" placeholder=\"Por exemplo: servidor de CI\">\n<label for=\"k-name\">Nome</label>\n</div>\n<div role=\"group\" aria-labelledby=\"k-scope-h\">\n<p id=\"k-scope-h\" style=\"font-size: 14px; font-weight: 600\">Permissão</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(260px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{scopes}}\" as=\"c\" hint-placeholder-count=\"2\">\n<button type=\"button\" aria-pressed=\"{{c.on}}\" onClick=\"{{c.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{c.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f\"><span style=\"font-size: 17px; font-weight: 600\">{{c.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{c.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 460px\">\n<textarea id=\"k-ips\" rows=\"2\" placeholder=\"203.0.113.10\"></textarea>\n<label for=\"k-ips\">IPs permitidos (opcional)</label>\n</div>\n<p style=\"margin-top: -12px; font-size: 12px; line-height: 1.5; color: #6e6e73\">Um endereço IP ou faixa por linha, por exemplo 203.0.113.10 ou 203.0.113.0/24. Deixe em branco para não limitar.</p>\n<sc-if value=\"{{needPw}}\" hint-placeholder-val=\"{{ false }}\">\n<div class=\"ff\" style=\"max-width: 460px\">\n<input id=\"k-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"k-pw\">Senha atual</label>\n</div>\n<p style=\"margin-top: 8px; font-size: 12px; line-height: 1.5; color: #6e6e73\">Uma chave de pedidos pode gastar seu saldo, por isso pedimos sua senha de novo para criá-la.</p>\n</sc-if>\n<sc-if value=\"{{hasKeyErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{keyErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{keyBusy}}\">{{keyBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{keysLeft}}</span></div>\n</form>\n<div style=\"margin-top: 36px; display: flex; flex-direction: column; gap: 20px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Webhook</h2>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">Nada de consultar toda hora: quando uma máquina é entregue, renovada, está perto de vencer ou recebe compensação por uma queda, enviamos o evento em JSON para o seu servidor, com assinatura. A documentação da API explica o formato e como verificar a assinatura.</p>\n</div>\n<sc-if value=\"{{hasNewSecret}}\" hint-placeholder-val=\"{{ false }}\">\n<div style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; background: #e8f2fd\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">{{whSecretTitle}}</h3>\n<p style=\"margin-top: 8px; max-width: 680px; font-size: 17px; line-height: 1.47; color: #424245\">{{whSecretNote}}</p>\n<p style=\"margin-top: 16px; padding: 14px 16px; background: #fff; border-radius: 12px; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere; user-select: all\">{{newSecret}}</p>\n<div style=\"margin-top: 14px; display: flex; flex-wrap: wrap; gap: 12px\"><button type=\"button\" class=\"btn\" onClick=\"{{copySecret}}\">{{copySecretText}}</button><button type=\"button\" class=\"btn2\" onClick=\"{{doneSecret}}\">{{doneKeyText}}</button></div>\n</div>\n</sc-if>\n<sc-if value=\"{{hasWhInfo}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 17px; line-height: 1.47; color: #1d7a36\">{{whInfo}}</p></sc-if>\n<sc-for list=\"{{hooks}}\" as=\"h\" hint-placeholder-count=\"1\">\n<article style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box\">\n<div style=\"display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 12px 24px\">\n<div style=\"min-width: 0\">\n<p style=\"font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; font-size: 15px; overflow-wrap: anywhere\">{{h.url}}</p>\n<p style=\"margin-top: 6px; font-size: 14px; line-height: 1.43; color: #6e6e73\">{{h.events}}</p>\n<p style=\"margin-top: 2px; font-size: 14px; line-height: 1.43; color: {{h.ink}}\">{{h.state}}</p>\n</div>\n<div style=\"display: flex; flex-wrap: wrap; gap: 4px 24px\">\n<sc-if value=\"{{h.canEnable}}\" hint-placeholder-val=\"{{ false }}\"><button type=\"button\" onClick=\"{{h.enable}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.enableText}}</button></sc-if>\n<button type=\"button\" onClick=\"{{h.test}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #0066cc; font-size: 17px\">{{h.testText}}</button>\n<button type=\"button\" onClick=\"{{h.remove}}\" style=\"min-height: 44px; padding: 0; background: none; border: 0; color: #b3261e; font-size: 17px\">{{h.removeText}}</button>\n</div>\n</div>\n</article>\n</sc-for>\n<sc-if value=\"{{canAddHook}}\" hint-placeholder-val=\"{{ true }}\">\n<form onSubmit=\"{{addHook}}\" style=\"background: #f5f5f7; border-radius: 18px; padding: 32px; box-sizing: border-box; display: flex; flex-direction: column; gap: 22px\">\n<h3 style=\"font-size: 21px; font-weight: 600; line-height: 1.19\">Adicionar um endpoint</h3>\n<div class=\"ff\" style=\"max-width: 560px\">\n<input id=\"w-url\" type=\"text\" maxlength=\"500\" inputmode=\"url\" placeholder=\"https://\">\n<label for=\"w-url\">URL do webhook</label>\n</div>\n<div role=\"group\" aria-labelledby=\"w-ev-h\">\n<p id=\"w-ev-h\" style=\"font-size: 14px; font-weight: 600\">Eventos enviados</p>\n<div style=\"margin-top: 10px; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr)); gap: 10px\">\n<sc-for list=\"{{whEvents}}\" as=\"v\" hint-placeholder-count=\"4\">\n<button type=\"button\" aria-pressed=\"{{v.on}}\" onClick=\"{{v.pick}}\" style=\"min-height: 64px; padding: 10px 14px; background: #fff; border: 0; border-radius: 12px; box-shadow: {{v.ring}}; display: flex; flex-direction: column; justify-content: center; gap: 2px; text-align: left; color: #1d1d1f; min-height: 52px\"><span style=\"font-size: 14px; font-weight: 600; font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace\">{{v.title}}</span><span style=\"font-size: 12px; color: #6e6e73\">{{v.sub}}</span></button>\n</sc-for>\n</div>\n</div>\n<div class=\"ff\" style=\"max-width: 360px\">\n<input id=\"w-pw\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"w-pw\">Senha atual</label>\n</div>\n<sc-if value=\"{{hasHookErr}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"alert\" style=\"font-size: 14px; line-height: 1.43; color: #b3261e\">{{hookErr}}</p></sc-if>\n<div style=\"display: flex; flex-wrap: wrap; align-items: center; gap: 12px 20px\"><button type=\"submit\" class=\"btn\" disabled=\"{{hookBusy}}\">{{hookBtn}}</button><span style=\"font-size: 12px; color: #6e6e73\">{{hooksLeft}}</span></div>\n</form>\n</sc-if>\n</div>\n</sc-if>\n</div>\n</sc-if>\n<sc-if value=\"{{showSettings}}\" hint-placeholder-val=\"{{ false }}\">\n<form onSubmit=\"{{savePw}}\" style=\"margin-top: 32px; max-width: 460px; display: flex; flex-direction: column; gap: 20px\">\n<div style=\"display: flex; flex-direction: column; gap: 8px\"><span style=\"font-size: 14px; font-weight: 600\">E-mail de acesso</span><span style=\"font-size: 17px; line-height: 1.47\">{{email}}</span></div>\n<div class=\"ff\">\n<input id=\"acc-old\" type=\"password\" autocomplete=\"current-password\" placeholder=\" \">\n<label for=\"acc-old\">Senha atual</label>\n</div>\n<div class=\"ff\">\n<input id=\"acc-new\" type=\"password\" autocomplete=\"new-password\" placeholder=\"Mínimo de 8 caracteres, com letras e números\">\n<label for=\"acc-new\">Nova senha</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{pwBusy}}\" style=\"align-self: flex-start\">Alterar senha</button>\n<sc-if value=\"{{hasPwMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{pwInk}}\">{{pwMsg}}</p></sc-if>\n</form>\n<form onSubmit=\"{{saveBill}}\" style=\"margin-top: 56px; max-width: 560px; display: flex; flex-direction: column; gap: 18px\">\n<div>\n<h2 style=\"font-size: 24px; font-weight: 600; line-height: 1.17\">Dados de cobrança</h2>\n<p style=\"margin-top: 8px; font-size: 14px; line-height: 1.43; color: #6e6e73\">Aparecem nos recibos emitidos daqui em diante; os já emitidos não mudam. Abra um recibo em Pedidos para imprimir ou salvar como PDF.</p>\n</div>\n<div class=\"ff\">\n<input id=\"bill-name\" type=\"text\" maxlength=\"120\" autocomplete=\"name\" placeholder=\" \">\n<label for=\"bill-name\">Nome (opcional)</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-company\" type=\"text\" maxlength=\"160\" autocomplete=\"organization\" placeholder=\" \">\n<label for=\"bill-company\">Empresa (opcional)</label>\n</div>\n<div class=\"ff\">\n<input id=\"bill-tax\" type=\"text\" maxlength=\"64\" placeholder=\" \">\n<label for=\"bill-tax\">CPF / CNPJ (opcional)</label>\n</div>\n<div class=\"ff\">\n<textarea id=\"bill-addr\" rows=\"3\" placeholder=\" \"></textarea>\n<label for=\"bill-addr\">Endereço (opcional)</label>\n</div>\n<button type=\"submit\" class=\"btn\" disabled=\"{{billBusy}}\" style=\"align-self: flex-start\">Salvar dados de cobrança</button>\n<sc-if value=\"{{hasBillMsg}}\" hint-placeholder-val=\"{{ false }}\"><p role=\"status\" style=\"font-size: 14px; line-height: 1.43; color: {{billInk}}\">{{billMsg}}</p></sc-if>\n</form>\n</sc-if>\n</sc-if>\n</section>\n\n</main>\n<footer style=\"background: #f5f5f7; font-size: 12px; line-height: 1.5; color: #6e6e73\">\n<div style=\"max-width: 1080px; margin: 0 auto; padding-left: 22px; padding-right: 22px; box-sizing: border-box; padding-top: 22px; padding-bottom: 26px\">\n<ol aria-label=\"Trilha de navegação\" style=\"list-style: none; display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; min-height: 44px; border-top: 1px solid #d2d2d7; border-bottom: 1px solid #d2d2d7; margin-bottom: 22px\"><li><a href=\"/pt/\" style=\"display: inline-flex; align-items: center; min-height: 44px\">MacYun</a></li><li aria-hidden=\"true\" style=\"color: #86868b\">›</li><li aria-current=\"page\" style=\"color: #1d1d1f\">Meus dispositivos</li></ol>\n<div style=\"display: grid; grid-template-columns: repeat(auto-fit, minmax(min(150px, 100%), 1fr)); gap: 26px 24px\">\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Alugar</p><a href=\"/pt/mac-mini/\">Mac mini</a><a href=\"/pt/mac-studio/\">Mac Studio</a><a href=\"/pt/configure/mac-mini/\">Configurar</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Colocation</p><a href=\"/pt/hosting/\">Colocation</a><a href=\"/pt/hosting/apply/\">Solicitar colocation</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Planos e gift cards</p><a href=\"/pt/cards/\">Todos os produtos</a><a href=\"/pt/account/?tab=orders#cards\">Meus pedidos</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Conta</p><a href=\"/pt/account/\">Meus dispositivos</a><a href=\"/pt/login/\">Entrar</a><a href=\"/pt/register/\">Criar conta</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Suporte</p><a href=\"/pt/support/\">Suporte</a><a href=\"/pt/support/\">Guias de conexão</a><a href=\"/pt/support/\">Fale conosco</a><a href=\"mailto:support@macyun.top\">support@macyun.top</a><a href=\"/pt/developers/\">Documentação da API</a></div>\n<div style=\"display: flex; flex-direction: column; gap: 0\"><p style=\"font-weight: 600; color: #1d1d1f; margin-bottom: 4px\">Termos legais</p><a href=\"/pt/legal/terms/\">Termos de Serviço</a><a href=\"/pt/legal/privacy/\">Política de Privacidade</a><a href=\"/pt/legal/refund/\">Política de Reembolso</a></div>\n</div>\n<p style=\"margin-top: 24px; padding-top: 18px; border-top: 1px solid #d2d2d7\">A MacYun é uma empresa independente. Não tem vínculo com a Apple, a OpenAI, a Anthropic, o Google ou qualquer outra marca citada neste site, nem é endossada ou patrocinada por elas. Os nomes de produtos e as marcas pertencem aos respectivos proprietários.</p>\n<div style=\"margin-top: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 4px 24px\">\n<p>© 2026 MacYun</p>\n<a href=\"/choose-language/#account/\" style=\"display: inline-flex; align-items: center; gap: 6px; min-height: 44px\"><svg aria-hidden=\"true\" width=\"14\" height=\"14\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.6\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"8.5\"/><path d=\"M3.5 12h17M12 3.5c2.6 2.4 3.9 5.2 3.9 8.5s-1.3 6.1-3.9 8.5c-2.6-2.4-3.9-5.2-3.9-8.5s1.3-6.1 3.9-8.5z\"/></svg>Português <span class=\"vh\">Escolher idioma</span></a>\n</div>\n</div>\n</footer>\n\n</div>", document.getElementById("app"));
document.documentElement.classList.add("mb-page-ready");
})();