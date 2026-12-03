"""Customer emails in the ten site languages, written for each language (not translated word for word).
Placeholders: {code} {minutes} {no} {spec} {until} {deadline} {hours} {link} {ai} {support} {amount}.
Registers follow the website: tú (es), du (de), vous (fr), você (pt-BR), вы (ru)."""

T = {
    'zh-CN': {
        'hello': '你好，',
        'code_subject_register': 'macyun 注册验证码：{code}',
        'code_subject_reset': 'macyun 重置密码验证码：{code}',
        'code_body': '你的验证码是 {code}，{minutes} 分钟内有效。\n\n如果不是你本人操作，忽略这封邮件即可，你的账户不会有任何变化。',
        'delivered_subject': '你的 Mac 已开通（订单 {no}）',
        'delivered_body': '付款已确认，你租用的 {spec} 已经开通，租期到 {until}。\n\n'
                          '登录「我的设备」即可查看 IP 地址、SSH 账号，以及 UU 远程和向日葵的连接信息：\n{link}\n\n'
                          '{ai}为了安全，连接信息不会通过邮件发送。',
        'ai_note': '你订购的 AI 订阅由我们直接在这台机器上开通，开通进度可以在「我的设备」里查看。\n\n',
        'preorder_subject': '付款成功，你的 Mac 将在 {hours} 小时内开通（订单 {no}）',
        'preorder_body': '付款已确认。你选的 {spec} 目前没有现货，订单已转为预定。我们最晚会在 {deadline} 前为你开通，开通后会第一时间发邮件通知你。\n\n'
                         '租期从开通当天开始计算，等待的这段时间不占用租期。\n\n查看订单进度：\n{link}',
        'renewed_subject': '续费成功（订单 {no}）',
        'renewed_body': '续费已到账，{spec} 的租期已延长到 {until}。机器和数据都保持原样，你不需要做任何操作。\n\n{link}',
        'paid_line': '实付金额：{amount}',
        'footer': '这是一封自动发送的邮件，请不要直接回复。需要帮助请联系技术支持：{support}',
        'ticket_subject': '工单 {no} 有新回复',
        'ticket_body': '我们回复了你的工单 {no}：\n\n{reply}\n\n查看完整记录或继续回复：\n{link}',
    },
    'zh-TW': {
        'hello': '你好，',
        'code_subject_register': 'macyun 註冊驗證碼：{code}',
        'code_subject_reset': 'macyun 重設密碼驗證碼：{code}',
        'code_body': '你的驗證碼是 {code}，{minutes} 分鐘內有效。\n\n如果不是你本人操作，請直接忽略這封信，你的帳號不會有任何變動。',
        'delivered_subject': '你的 Mac 已開通（訂單 {no}）',
        'delivered_body': '已確認收到款項，你租用的 {spec} 已經開通，租期到 {until}。\n\n'
                          '登入「我的設備」就能查看 IP 位址、SSH 帳號，以及 UU 遠程和向日葵的連線資訊：\n{link}\n\n'
                          '{ai}基於安全考量，連線資訊不會透過電子郵件寄送。',
        'ai_note': '你訂購的 AI 訂閱會由我們直接在這台機器上開通，進度可以在「我的設備」裡查看。\n\n',
        'preorder_subject': '付款成功，你的 Mac 將在 {hours} 小時內開通（訂單 {no}）',
        'preorder_body': '已確認收到款項。你選的 {spec} 目前沒有現貨，訂單已轉為預訂。我們最晚會在 {deadline} 前為你開通，一開通就會寄信通知你。\n\n'
                         '租期從開通當天起算，等待期間不會扣除租期。\n\n查看訂單進度：\n{link}',
        'renewed_subject': '續約成功（訂單 {no}）',
        'renewed_body': '已收到續約款項，{spec} 的租期已延長到 {until}。機器和資料都維持原狀，你不需要做任何設定。\n\n{link}',
        'paid_line': '實付金額：{amount}',
        'footer': '這是系統自動寄出的信件，請勿直接回覆。如需協助，請聯絡技術支援：{support}',
        'ticket_subject': '工單 {no} 有新回覆',
        'ticket_body': '我們回覆了你的工單 {no}：\n\n{reply}\n\n查看完整紀錄或繼續回覆：\n{link}',
    },
    'en': {
        'hello': 'Hi,',
        'code_subject_register': 'Your macyun sign-up code: {code}',
        'code_subject_reset': 'Your macyun password reset code: {code}',
        'code_body': 'Your verification code is {code}. It expires in {minutes} minutes.\n\n'
                     "If you didn't ask for this code, you can ignore this email. Nothing on your account will change.",
        'delivered_subject': 'Your Mac is ready (order {no})',
        'delivered_body': "We've received your payment and your {spec} is ready. Your rental runs until {until}.\n\n"
                          'Sign in to My Devices to find the IP address, your SSH login, and the connection details for '
                          'UU Remote (UU远程) and Sunlogin (向日葵):\n{link}\n\n'
                          '{ai}For your security, we never send connection details by email.',
        'ai_note': 'We activate the AI subscriptions you ordered directly on the machine. You can follow their status under My Devices.\n\n',
        'preorder_subject': 'Payment received: your Mac will be ready within {hours} hours (order {no})',
        'preorder_body': "We've received your payment. The {spec} you chose isn't in stock right now, so your order is now a pre-order. "
                         "It will be up and running by {deadline} at the latest, and we'll email you the moment it's ready.\n\n"
                         "Your rental period starts on the day we deliver the machine, so the wait doesn't count against it.\n\n"
                         'Track your order:\n{link}',
        'renewed_subject': 'Renewal confirmed (order {no})',
        'renewed_body': 'Thanks for renewing. Your {spec} is now yours until {until}. The machine and your data stay exactly as they are, '
                        "so there's nothing you need to do.\n\n{link}",
        'paid_line': 'Amount paid: {amount}',
        'footer': "This email was sent automatically and replies aren't monitored. Need help? Contact support: {support}",
        'ticket_subject': 'New reply to your ticket {no}',
        'ticket_body': 'We’ve replied to your ticket {no}:\n\n{reply}\n\nSee the whole conversation or reply here:\n{link}',
    },
    'ja': {
        'hello': 'macyun をご利用いただき、ありがとうございます。',
        'code_subject_register': '【macyun】会員登録の確認コード：{code}',
        'code_subject_reset': '【macyun】パスワード再設定の確認コード：{code}',
        'code_body': '確認コードは {code} です。有効期限は {minutes} 分です。\n\n'
                     'お心当たりがない場合は、このメールを破棄してください。アカウントが変更されることはありません。',
        'delivered_subject': '【macyun】Mac のご利用準備が整いました（注文番号 {no}）',
        'delivered_body': 'お支払いを確認し、ご注文の {spec} をご利用いただけるようになりました。ご利用期間は {until} までです。\n\n'
                          '「マイデバイス」にログインすると、IP アドレス、SSH のログイン情報、UU Remote（UU远程）と '
                          'Sunlogin（向日葵）の接続情報をご確認いただけます。\n{link}\n\n'
                          '{ai}セキュリティ保護のため、接続情報をメールでお送りすることはありません。',
        'ai_note': 'ご注文の AI サブスクリプションは、当社がこの Mac 上で直接有効化いたします。状況は「マイデバイス」でご確認いただけます。\n\n',
        'preorder_subject': '【macyun】お支払いを確認しました。{hours} 時間以内に Mac をご用意します（注文番号 {no}）',
        'preorder_body': 'お支払いを確認いたしました。ご選択の {spec} は現在在庫がないため、ご注文を予約として承りました。'
                         '遅くとも {deadline} までにご利用いただけるようにし、準備が整いしだいメールでお知らせします。\n\n'
                         'ご利用期間は Mac をお渡しした日から始まるため、お待ちいただく期間は含まれません。\n\n'
                         'ご注文の状況はこちら：\n{link}',
        'renewed_subject': '【macyun】ご利用期間の更新が完了しました（注文番号 {no}）',
        'renewed_body': 'ご更新ありがとうございます。{spec} のご利用期間を {until} まで延長しました。'
                        'Mac もデータもそのままですので、お手続きは必要ありません。\n\n{link}',
        'paid_line': 'お支払い金額：{amount}',
        'footer': 'このメールは送信専用アドレスから自動送信しています。ご不明な点はサポートまでお問い合わせください：{support}',
        'ticket_subject': '【macyun】チケット {no} に返信がありました',
        'ticket_body': 'チケット {no} に返信いたしました。\n\n{reply}\n\nこれまでのやり取りの確認やご返信は、こちらからどうぞ。\n{link}',
    },
    'ko': {
        'hello': '안녕하세요, macyun입니다.',
        'code_subject_register': '[macyun] 회원가입 인증 코드: {code}',
        'code_subject_reset': '[macyun] 비밀번호 재설정 인증 코드: {code}',
        'code_body': '인증 코드는 {code}입니다. {minutes}분 동안 유효합니다.\n\n'
                     '직접 요청하지 않으셨다면 이 메일은 무시하셔도 됩니다. 계정에는 아무런 변경도 생기지 않습니다.',
        'delivered_subject': '[macyun] Mac 개통이 완료되었습니다(주문 번호 {no})',
        'delivered_body': '결제가 확인되어 주문하신 {spec} 개통을 마쳤습니다. 이용 기간은 {until}까지입니다.\n\n'
                          '‘내 기기’에 로그인하시면 IP 주소, SSH 계정, UU Remote(UU远程)와 Sunlogin(向日葵) 접속 정보를 '
                          '확인하실 수 있습니다.\n{link}\n\n'
                          '{ai}보안을 위해 접속 정보는 메일로 보내 드리지 않습니다.',
        'ai_note': '주문하신 AI 구독은 저희가 이 Mac에서 직접 활성화해 드립니다. 진행 상황은 ‘내 기기’에서 확인하실 수 있습니다.\n\n',
        'preorder_subject': '[macyun] 결제 완료, {hours}시간 안에 Mac을 개통해 드립니다(주문 번호 {no})',
        'preorder_body': '결제가 확인되었습니다. 선택하신 {spec}의 재고가 지금은 없어 예약 주문으로 접수했습니다. '
                         '늦어도 {deadline}까지 개통해 드리며, 준비되는 즉시 메일로 알려 드리겠습니다.\n\n'
                         '이용 기간은 개통한 날부터 계산되므로 기다리시는 기간은 차감되지 않습니다.\n\n'
                         '주문 진행 상황:\n{link}',
        'renewed_subject': '[macyun] 연장이 완료되었습니다(주문 번호 {no})',
        'renewed_body': '연장해 주셔서 감사합니다. {spec}의 이용 기간이 {until}까지로 늘어났습니다. '
                        'Mac과 데이터는 그대로 유지되니 따로 하실 일은 없습니다.\n\n{link}',
        'paid_line': '결제 금액: {amount}',
        'footer': '이 메일은 발신 전용 주소에서 자동으로 보내 드렸습니다. 도움이 필요하시면 고객 지원팀에 문의해 주세요: {support}',
        'ticket_subject': '[macyun] 티켓 {no}에 답변이 등록되었습니다',
        'ticket_body': '접수하신 티켓 {no}에 답변드렸습니다.\n\n{reply}\n\n전체 내용을 확인하거나 답장하려면 아래 링크를 열어 주세요.\n{link}',
    },
    'es': {
        'hello': 'Hola:',
        'code_subject_register': 'Tu código de registro de macyun: {code}',
        'code_subject_reset': 'Tu código para restablecer la contraseña de macyun: {code}',
        'code_body': 'Tu código de verificación es {code}. Caduca en {minutes} minutos.\n\n'
                     'Si no lo has pedido tú, ignora este correo. En tu cuenta no cambiará nada.',
        'delivered_subject': 'Tu Mac ya está listo (pedido {no})',
        'delivered_body': 'Hemos recibido tu pago y tu {spec} ya está listo. El alquiler dura hasta el {until}.\n\n'
                          'Inicia sesión en Mis equipos para ver la dirección IP, tu acceso SSH y los datos de conexión de '
                          'UU Remote (UU远程) y Sunlogin (向日葵):\n{link}\n\n'
                          '{ai}Por seguridad, nunca enviamos los datos de conexión por correo.',
        'ai_note': 'Las suscripciones de IA que has contratado las activamos nosotros directamente en el equipo. '
                   'Puedes ver en qué punto están en Mis equipos.\n\n',
        'preorder_subject': 'Pago recibido: tu Mac estará listo en un máximo de {hours} horas (pedido {no})',
        'preorder_body': 'Hemos recibido tu pago. Ahora mismo no tenemos en stock el {spec} que has elegido, así que tu pedido ha pasado a ser una reserva. '
                         'Lo tendrás funcionando como muy tarde el {deadline} y te avisaremos por correo en cuanto esté listo.\n\n'
                         'El alquiler empieza a contar el día en que te entregamos el equipo, así que la espera no te resta tiempo.\n\n'
                         'Consulta el estado de tu pedido:\n{link}',
        'renewed_subject': 'Renovación confirmada (pedido {no})',
        'renewed_body': 'Gracias por renovar. Tu {spec} sigue siendo tuyo hasta el {until}. El equipo y tus datos se quedan tal cual, '
                        'así que no tienes que hacer nada.\n\n{link}',
        'paid_line': 'Importe pagado: {amount}',
        'footer': 'Este correo se ha enviado automáticamente y no leemos las respuestas. ¿Necesitas ayuda? Escribe a soporte: {support}',
        'ticket_subject': 'Nueva respuesta a tu incidencia {no}',
        'ticket_body': 'Hemos respondido a tu incidencia {no}:\n\n{reply}\n\nConsulta la conversación completa o responde aquí:\n{link}',
    },
    'pt': {
        'hello': 'Olá,',
        'code_subject_register': 'Seu código de cadastro no macyun: {code}',
        'code_subject_reset': 'Seu código para redefinir a senha do macyun: {code}',
        'code_body': 'Seu código de verificação é {code}. Ele vale por {minutes} minutos.\n\n'
                     'Se não foi você que pediu, é só ignorar este e-mail. Nada muda na sua conta.',
        'delivered_subject': 'Seu Mac está pronto (pedido {no})',
        'delivered_body': 'Recebemos seu pagamento e seu {spec} já está pronto. O aluguel vai até {until}.\n\n'
                          'Entre em Meus dispositivos para ver o endereço IP, seu acesso SSH e os dados de conexão do '
                          'UU Remote (UU远程) e do Sunlogin (向日葵):\n{link}\n\n'
                          '{ai}Por segurança, nunca enviamos dados de conexão por e-mail.',
        'ai_note': 'As assinaturas de IA que você contratou são ativadas por nós diretamente na máquina. '
                   'Você acompanha o andamento em Meus dispositivos.\n\n',
        'preorder_subject': 'Pagamento recebido: seu Mac fica pronto em até {hours} horas (pedido {no})',
        'preorder_body': 'Recebemos seu pagamento. O {spec} que você escolheu está sem estoque no momento, então seu pedido virou uma reserva. '
                         'Ele vai estar funcionando até {deadline}, no máximo, e avisamos por e-mail assim que estiver pronto.\n\n'
                         'O aluguel começa a contar no dia da entrega, então o tempo de espera não é descontado.\n\n'
                         'Acompanhe seu pedido:\n{link}',
        'renewed_subject': 'Renovação confirmada (pedido {no})',
        'renewed_body': 'Obrigado por renovar. Seu {spec} agora fica com você até {until}. A máquina e seus dados continuam do jeito que estão, '
                        'então você não precisa fazer nada.\n\n{link}',
        'paid_line': 'Valor pago: {amount}',
        'footer': 'Este e-mail foi enviado automaticamente e as respostas não são lidas. Precisa de ajuda? Fale com o suporte: {support}',
        'ticket_subject': 'Nova resposta ao seu chamado {no}',
        'ticket_body': 'Respondemos ao seu chamado {no}:\n\n{reply}\n\nVeja a conversa completa ou responda aqui:\n{link}',
    },
    'fr': {
        'hello': 'Bonjour,',
        'code_subject_register': 'Votre code d’inscription macyun : {code}',
        'code_subject_reset': 'Votre code de réinitialisation du mot de passe macyun : {code}',
        'code_body': 'Votre code de vérification est {code}. Il est valable {minutes} minutes.\n\n'
                     'Si vous n’êtes pas à l’origine de cette demande, ignorez simplement cet e-mail : votre compte ne sera pas modifié.',
        'delivered_subject': 'Votre Mac est prêt (commande {no})',
        'delivered_body': 'Nous avons bien reçu votre paiement et votre {spec} est prêt. Votre location court jusqu’au {until}.\n\n'
                          'Connectez-vous à Mes appareils pour retrouver l’adresse IP, vos identifiants SSH et les informations de connexion '
                          'UU Remote (UU远程) et Sunlogin (向日葵) :\n{link}\n\n'
                          '{ai}Pour votre sécurité, nous n’envoyons jamais les informations de connexion par e-mail.',
        'ai_note': 'Nous activons nous-mêmes, directement sur la machine, les abonnements IA que vous avez commandés. '
                   'Vous pouvez suivre leur avancement dans Mes appareils.\n\n',
        'preorder_subject': 'Paiement reçu : votre Mac sera prêt sous {hours} heures (commande {no})',
        'preorder_body': 'Nous avons bien reçu votre paiement. Le {spec} que vous avez choisi n’est pas en stock pour le moment ; votre commande devient donc une précommande. '
                         'Il sera opérationnel au plus tard le {deadline}, et nous vous préviendrons par e-mail dès qu’il sera prêt.\n\n'
                         'Votre période de location commence le jour de la mise à disposition : l’attente n’est donc pas décomptée.\n\n'
                         'Suivre votre commande :\n{link}',
        'renewed_subject': 'Renouvellement confirmé (commande {no})',
        'renewed_body': 'Merci pour votre renouvellement. Votre {spec} est désormais loué jusqu’au {until}. La machine et vos données restent telles quelles : '
                        'vous n’avez rien à faire.\n\n{link}',
        'paid_line': 'Montant payé : {amount}',
        'footer': 'Cet e-mail a été envoyé automatiquement ; les réponses ne sont pas lues. Besoin d’aide ? Contactez le support : {support}',
        'ticket_subject': 'Nouvelle réponse à votre ticket {no}',
        'ticket_body': 'Nous avons répondu à votre ticket {no} :\n\n{reply}\n\nRetrouvez l’échange complet ou répondez ici :\n{link}',
    },
    'de': {
        'hello': 'Hallo,',
        'code_subject_register': 'Dein Registrierungscode für macyun: {code}',
        'code_subject_reset': 'Dein Code zum Zurücksetzen des macyun-Passworts: {code}',
        'code_body': 'Dein Bestätigungscode lautet {code}. Er ist {minutes} Minuten lang gültig.\n\n'
                     'Falls du den Code nicht angefordert hast, ignoriere diese E-Mail einfach. An deinem Konto ändert sich nichts.',
        'delivered_subject': 'Dein Mac ist bereit (Bestellung {no})',
        'delivered_body': 'Deine Zahlung ist eingegangen und dein {spec} ist einsatzbereit. Die Mietzeit läuft bis zum {until}.\n\n'
                          'Melde dich unter „Meine Geräte“ an. Dort findest du die IP-Adresse, deinen SSH-Zugang und die Verbindungsdaten für '
                          'UU Remote (UU远程) und Sunlogin (向日葵):\n{link}\n\n'
                          '{ai}Aus Sicherheitsgründen verschicken wir Verbindungsdaten nie per E-Mail.',
        'ai_note': 'Die bestellten KI-Abos richten wir direkt auf dem Mac für dich ein. Den Stand siehst du unter „Meine Geräte“.\n\n',
        'preorder_subject': 'Zahlung erhalten: Dein Mac ist innerhalb von {hours} Stunden bereit (Bestellung {no})',
        'preorder_body': 'Deine Zahlung ist eingegangen. Der gewählte {spec} ist gerade nicht vorrätig, deshalb haben wir deine Bestellung als Vorbestellung angelegt. '
                         'Spätestens am {deadline} ist er für dich eingerichtet, und wir schicken dir sofort eine E-Mail, sobald er bereit ist.\n\n'
                         'Die Mietzeit beginnt erst mit dem Tag der Bereitstellung, die Wartezeit geht also nicht davon ab.\n\n'
                         'Status deiner Bestellung:\n{link}',
        'renewed_subject': 'Verlängerung bestätigt (Bestellung {no})',
        'renewed_body': 'Danke für die Verlängerung. Dein {spec} gehört jetzt bis zum {until} dir. Mac und Daten bleiben unverändert, '
                        'du musst also nichts tun.\n\n{link}',
        'paid_line': 'Bezahlter Betrag: {amount}',
        'footer': 'Diese E-Mail wurde automatisch versendet, Antworten werden nicht gelesen. Brauchst du Hilfe? Wende dich an den Support: {support}',
        'ticket_subject': 'Neue Antwort auf dein Ticket {no}',
        'ticket_body': 'Wir haben auf dein Ticket {no} geantwortet:\n\n{reply}\n\nHier siehst du den ganzen Verlauf und kannst antworten:\n{link}',
    },
    'ru': {
        'hello': 'Здравствуйте!',
        'code_subject_register': 'Код для регистрации в macyun: {code}',
        'code_subject_reset': 'Код для сброса пароля macyun: {code}',
        'code_body': 'Ваш код подтверждения: {code}. Он действует {minutes} минут.\n\n'
                     'Если вы не запрашивали код, просто проигнорируйте это письмо — в вашем аккаунте ничего не изменится.',
        'delivered_subject': 'Ваш Mac готов к работе (заказ {no})',
        'delivered_body': 'Мы получили оплату, ваш {spec} готов к работе. Аренда действует до {until}.\n\n'
                          'IP-адрес, данные для входа по SSH и параметры подключения через UU Remote (UU远程) и Sunlogin (向日葵) '
                          'вы найдёте в разделе «Мои устройства»:\n{link}\n\n'
                          '{ai}В целях безопасности мы никогда не отправляем данные для подключения по почте.',
        'ai_note': 'Заказанные подписки на ИИ мы активируем сами, прямо на этом компьютере. Следить за статусом можно в разделе «Мои устройства».\n\n',
        'preorder_subject': 'Оплата получена: ваш Mac будет готов в течение {hours} часов (заказ {no})',
        'preorder_body': 'Мы получили оплату. Выбранного вами {spec} сейчас нет в наличии, поэтому заказ оформлен как предзаказ. '
                         'Мы подготовим компьютер не позднее {deadline} и сразу сообщим вам по почте, когда он будет готов.\n\n'
                         'Срок аренды начинается в день предоставления компьютера, так что время ожидания в него не входит.\n\n'
                         'Статус заказа:\n{link}',
        'renewed_subject': 'Аренда продлена (заказ {no})',
        'renewed_body': 'Спасибо за продление. Аренда {spec} теперь действует до {until}. Компьютер и ваши данные остаются без изменений, '
                        'ничего делать не нужно.\n\n{link}',
        'paid_line': 'Оплачено: {amount}',
        'footer': 'Это письмо отправлено автоматически, ответы на него не читаются. Нужна помощь? Напишите в поддержку: {support}',
        'ticket_subject': 'Новый ответ по обращению {no}',
        'ticket_body': 'Мы ответили на ваше обращение {no}:\n\n{reply}\n\nВся переписка и форма ответа — по ссылке:\n{link}',
    },
}

# Month names for dates written out in full.
MONTHS = {
    'en': 'January February March April May June July August September October November December'.split(),
    'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
    'pt': 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(),
    'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
    'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
    'ru': 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split(),
}

# Time zone shown with each language's times: (hours from UTC, label).
ZONE = {
    'zh-CN': (8, '北京时间'), 'zh-TW': (8, '台灣時間'), 'ja': (9, '日本時間'), 'ko': (9, '한국 시간'),
    'en': (0, 'UTC'), 'es': (0, 'UTC'), 'pt': (0, 'UTC'), 'fr': (0, 'UTC'), 'de': (0, 'UTC'), 'ru': (3, 'МСК'),
}

# Money: pattern, thousands separator, decimal mark (the same as the website's @money/@sep/@dec).
NBSP, NNBSP = ' ', ' '
USD = {
    'zh-CN': ('US${n}', ',', '.'), 'zh-TW': ('US${n}', ',', '.'), 'en': ('${n}', ',', '.'), 'ja': ('US${n}', ',', '.'),
    'ko': ('US${n}', ',', '.'), 'es': ('US${n}', '.', ','), 'pt': ('US$' + NBSP + '{n}', '.', ','),
    'fr': ('{n}' + NBSP + '$' + NBSP + 'US', NNBSP, ','), 'de': ('{n}' + NBSP + 'US$', '.', ','), 'ru': ('{n}' + NBSP + '$', NBSP, ','),
}
CNY = {
    'zh-CN': '¥{n}', 'zh-TW': '人民幣 {n} 元', 'en': 'CN¥{n}', 'ja': '{n}人民元', 'ko': '{n}위안',
    'es': '{n}' + NBSP + 'CNY', 'pt': 'CN¥' + NBSP + '{n}', 'fr': '{n}' + NBSP + 'CNY', 'de': '{n}' + NBSP + 'CNY', 'ru': '{n}' + NBSP + '¥',
}
SIZE = {  # (GB, TB)
    'zh-CN': ('{n}GB', '{n}TB'), 'zh-TW': ('{n}GB', '{n}TB'), 'en': ('{n}GB', '{n}TB'), 'ja': ('{n}GB', '{n}TB'),
    'ko': ('{n}GB', '{n}TB'), 'es': ('{n} GB', '{n} TB'), 'pt': ('{n} GB', '{n} TB'), 'fr': ('{n} Go', '{n} To'),
    'de': ('{n} GB', '{n} TB'), 'ru': ('{n} ГБ', '{n} ТБ'),
}
