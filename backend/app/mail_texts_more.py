"""Order and rental emails added in December 2026: payment reminder, cancellation, a pre-order that is ready, AI
subscription live, machine moved, end date changed, last reminder before data is erased, rental ended, ticket and
hosting request received, welcome. Merged into mail_texts.T. Same registers as there."""

MORE = {
    'zh-CN': {
        'unpaid_subject': '订单 {no} 还没有付款',
        'unpaid_body': '你的订单 {no}（{spec}，{amount}）还没有付款。我们会为你保留到 {deadline}，之后订单会自动取消。\n\n去付款：\n{link}',
        'cancelled_subject': '订单 {no} 已取消',
        'cancelled_body': '你的订单 {no}（{spec}）超过 {minutes} 分钟没有付款，已经自动取消，不会产生任何费用。\n\n还想租用的话，重新下单即可：\n{link}',
        'cancelled_admin_body': '你的订单 {no}（{spec}）已经取消，不会产生任何费用。如果有疑问，请联系客服：\n{support}',
        'ready_subject': '你预定的 Mac 已开通（订单 {no}）',
        'ready_body': '久等了。你预定的 {spec} 已经开通，租期从今天开始计算，到 {until}。\n\n'
                      '登录「我的设备」即可查看 IP 地址、SSH 账号，以及 UU 远程和向日葵的连接信息：\n{link}\n\n{ai}为了安全，连接信息不会通过邮件发送。',
        'ai_subject': 'AI 订阅已开通：{names}',
        'ai_body': '你在 {spec} 上订购的 {names} 已经开通，现在就可以使用。使用方法和开通状态在「我的设备」里：\n{link}',
        'swap_subject': '你的 Mac 已换到新的机器：{spec}',
        'swap_body': '为了让你的 {spec} 稳定运行，我们把它换到了另一台同样配置的机器上。新的 IP 地址和远程连接信息已经更新，请到「我的设备」查看，并用新的信息重新连接：\n{link}\n\n'
                     '租期不变，仍然到 {until}。原来那台机器上的文件不会自动转移到新机器，如果需要帮忙迁移数据，请开工单联系我们。',
        'ends_subject': '租期已调整：{spec}',
        'ends_body': '你租用的 {spec} 的到期时间已调整为 {until}（原来是 {old}）。\n\n查看设备：\n{link}',
        'wipe_subject': '最后提醒：{spec} 的数据将在 {keep} 清除',
        'wipe_body': '你租用的 {spec} 已于 {until} 到期，我们为你保留的数据将在 {keep} 清除，清除后无法恢复。\n\n'
                     '如果还需要这台机器或里面的数据，请在这之前续费，机器和数据都会保持原样：\n{link}',
        'released_subject': '租用已结束：{spec}',
        'released_body': '你租用的 {spec} 已经结束并收回。这台机器会被清空后交给下一位客户，原来的数据无法再找回。\n\n感谢你使用 macyun。需要 Mac 的时候，随时欢迎回来：\n{link}',
        'ticket_open_subject': '我们已收到你的工单 {no}',
        'ticket_open_body': '谢谢你联系我们，工单 {no} 已经提交。客服回复后，我们会发邮件通知你。\n\n查看工单：\n{link}',
        'hosting_subject': '我们已收到你的托管申请',
        'hosting_body': '谢谢你考虑把设备托管在 macyun 的金边机房。我们已经收到申请，会尽快通过你留下的联系方式和你确认方案与价格。\n设备数量：{qty}\n\n如果想补充信息，请联系客服：\n{support}',
        'welcome_subject': '欢迎使用 macyun',
        'welcome_body': '你的账户已经创建好了。在 macyun，你可以按月租用金边机房里的 Mac mini 和 Mac Studio：有现货的配置付款后立即开通，用 SSH 或远程桌面就能连接。\n\n'
                        '挑一台 Mac：\n{link}\n\n有任何问题，随时在「我的设备」里开工单联系我们。',
    },
    'zh-TW': {
        'unpaid_subject': '訂單 {no} 尚未付款',
        'unpaid_body': '你的訂單 {no}（{spec}，{amount}）還沒有付款。我們會為你保留到 {deadline}，之後訂單會自動取消。\n\n前往付款：\n{link}',
        'cancelled_subject': '訂單 {no} 已取消',
        'cancelled_body': '你的訂單 {no}（{spec}）超過 {minutes} 分鐘未付款，已自動取消，不會產生任何費用。\n\n如果還想租用，重新下單即可：\n{link}',
        'cancelled_admin_body': '你的訂單 {no}（{spec}）已經取消，不會產生任何費用。如有疑問，請聯絡客服：\n{support}',
        'ready_subject': '你預訂的 Mac 已開通（訂單 {no}）',
        'ready_body': '久等了。你預訂的 {spec} 已經開通，租期從今天開始計算，到 {until}。\n\n'
                      '登入「我的設備」就能查看 IP 位址、SSH 帳號，以及 UU 遠程和向日葵的連線資訊：\n{link}\n\n{ai}基於安全考量，連線資訊不會透過電子郵件寄送。',
        'ai_subject': 'AI 訂閱已開通：{names}',
        'ai_body': '你在 {spec} 上訂購的 {names} 已經開通，現在就能使用。使用方式和開通狀態都在「我的設備」裡：\n{link}',
        'swap_subject': '你的 Mac 已換到新機器：{spec}',
        'swap_body': '為了讓你的 {spec} 穩定運作，我們把它換到了另一台相同配置的機器。新的 IP 位址和遠端連線資訊已經更新，請到「我的設備」查看，並用新的資訊重新連線：\n{link}\n\n'
                     '租期不變，一樣到 {until}。原本那台機器上的檔案不會自動轉移到新機器，如果需要協助搬移資料，請開工單聯絡我們。',
        'ends_subject': '租期已調整：{spec}',
        'ends_body': '你租用的 {spec} 到期時間已調整為 {until}（原本是 {old}）。\n\n查看設備：\n{link}',
        'wipe_subject': '最後提醒：{spec} 的資料將在 {keep} 清除',
        'wipe_body': '你租用的 {spec} 已於 {until} 到期，我們為你保留的資料將在 {keep} 清除，清除後無法復原。\n\n'
                     '如果還需要這台機器或裡面的資料，請在這之前續約，機器和資料都會維持原狀：\n{link}',
        'released_subject': '租用已結束：{spec}',
        'released_body': '你租用的 {spec} 已經結束並收回。這台機器會清空後交給下一位客戶，原本的資料無法再找回。\n\n感謝你使用 macyun。需要 Mac 的時候，隨時歡迎回來：\n{link}',
        'ticket_open_subject': '我們已收到你的工單 {no}',
        'ticket_open_body': '謝謝你聯絡我們，工單 {no} 已經送出。客服回覆後，我們會寄信通知你。\n\n查看工單：\n{link}',
        'hosting_subject': '我們已收到你的託管申請',
        'hosting_body': '謝謝你考慮把設備託管在 macyun 的金邊機房。我們已經收到申請，會盡快透過你留下的聯絡方式和你確認方案與價格。\n設備數量：{qty}\n\n如果想補充資訊，請聯絡客服：\n{support}',
        'welcome_subject': '歡迎使用 macyun',
        'welcome_body': '你的帳號已經建立好了。在 macyun，你可以按月租用金邊機房裡的 Mac mini 和 Mac Studio：有現貨的配置付款後立即開通，用 SSH 或遠端桌面就能連線。\n\n'
                        '挑一台 Mac：\n{link}\n\n有任何問題，隨時在「我的設備」裡開工單聯絡我們。',
    },
    'en': {
        'unpaid_subject': 'Order {no} is waiting for payment',
        'unpaid_body': "Your order {no} ({spec}, {amount}) hasn't been paid yet. We'll hold it until {deadline}; after that it's canceled automatically.\n\nPay now:\n{link}",
        'cancelled_subject': 'Order {no} was canceled',
        'cancelled_body': "Your order {no} ({spec}) wasn't paid within {minutes} minutes, so we canceled it. You haven't been charged.\n\n"
                          "If you'd still like the Mac, just place a new order:\n{link}",
        'cancelled_admin_body': "Your order {no} ({spec}) has been canceled, and you haven't been charged. If you have any questions, contact support:\n{support}",
        'ready_subject': 'Your pre-ordered Mac is ready (order {no})',
        'ready_body': 'Thanks for waiting. The {spec} you pre-ordered is up and running. Your rental starts today and runs until {until}.\n\n'
                      'Sign in to My Devices to find the IP address, your SSH login, and the connection details for UU Remote (UU远程) and Sunlogin (向日葵):\n{link}\n\n'
                      '{ai}For your security, we never send connection details by email.',
        'ai_subject': 'Your AI subscription is active: {names}',
        'ai_body': 'The {names} subscription you ordered for your {spec} is now active and ready to use. You’ll find how to use it, and its status, under My Devices:\n{link}',
        'swap_subject': 'Your Mac has moved to a new machine: {spec}',
        'swap_body': "To keep your {spec} running smoothly, we've moved it to another machine with the same configuration. The IP address and remote-access details have changed. "
                     'Find the new ones under My Devices and reconnect with them:\n{link}\n\n'
                     "Your rental still runs until {until}. Files on the old machine don't move over automatically. If you need help moving your data, open a ticket.",
        'ends_subject': 'Your rental end date has changed: {spec}',
        'ends_body': 'Your {spec} rental now ends on {until} (it was {old}).\n\nSee your devices:\n{link}',
        'wipe_subject': 'Last reminder: the data on your {spec} will be erased on {keep}',
        'wipe_body': "Your {spec} rental ended on {until}. We're keeping your data until {keep}; after that it's erased and can't be recovered.\n\n"
                     'If you still need the machine or anything on it, renew before then and everything stays exactly as it is:\n{link}',
        'released_subject': 'Your rental has ended: {spec}',
        'released_body': 'Your {spec} rental has ended and the machine has been returned. It will be wiped before it goes to another customer, so the data on it can no longer be recovered.\n\n'
                         "Thanks for using macyun. Whenever you need a Mac again, we're here:\n{link}",
        'ticket_open_subject': "We've received your ticket {no}",
        'ticket_open_body': "Thanks for getting in touch. Your ticket {no} has been submitted, and we'll email you as soon as our team replies.\n\nView your ticket:\n{link}",
        'hosting_subject': "We've received your hosting request",
        'hosting_body': "Thanks for considering macyun to host your devices in our Phnom Penh data center. We've received your request and will contact you soon, "
                        'using the details you left, to confirm the setup and pricing.\nDevices: {qty}\n\nWant to add anything? Contact support:\n{support}',
        'welcome_subject': 'Welcome to macyun',
        'welcome_body': 'Your account is ready. With macyun you can rent a Mac mini or Mac Studio by the month in our Phnom Penh data center. '
                        'Configurations in stock are ready the moment you pay, and you connect over SSH or remote desktop.\n\nChoose a Mac:\n{link}\n\n'
                        'If you have any questions, open a ticket under My Devices anytime.',
    },
    'ja': {
        'unpaid_subject': '【macyun】ご注文 {no} のお支払いがまだ完了していません',
        'unpaid_body': 'ご注文 {no}（{spec}、{amount}）のお支払いがまだ確認できていません。{deadline} までお取り置きし、それを過ぎるとご注文は自動的にキャンセルされます。\n\nお支払いはこちら：\n{link}',
        'cancelled_subject': '【macyun】ご注文 {no} をキャンセルしました',
        'cancelled_body': 'ご注文 {no}（{spec}）は {minutes} 分以内にお支払いが確認できなかったため、自動的にキャンセルしました。料金は発生していません。\n\n'
                          '引き続きご利用をご希望の場合は、あらためてご注文ください。\n{link}',
        'cancelled_admin_body': 'ご注文 {no}（{spec}）をキャンセルしました。料金は発生していません。ご不明な点はサポートまでお問い合わせください。\n{support}',
        'ready_subject': '【macyun】ご予約の Mac をご利用いただけるようになりました（注文番号 {no}）',
        'ready_body': 'お待たせいたしました。ご予約の {spec} の開通が完了しました。ご利用期間は本日から {until} までです。\n\n'
                      '「マイデバイス」にログインすると、IP アドレス、SSH のログイン情報、UU Remote（UU远程）と Sunlogin（向日葵）の接続情報をご確認いただけます。\n{link}\n\n'
                      '{ai}セキュリティ保護のため、接続情報をメールでお送りすることはありません。',
        'ai_subject': '【macyun】AI サブスクリプションの開通が完了しました：{names}',
        'ai_body': '{spec} でご注文の {names} の開通が完了し、すぐにお使いいただけます。ご利用方法と開通状況は「マイデバイス」でご確認ください。\n{link}',
        'swap_subject': '【macyun】ご利用中の Mac を別のマシンに移行しました：{spec}',
        'swap_body': '{spec} を安定してご利用いただくため、同じ構成の別のマシンに移行しました。IP アドレスとリモート接続の情報が変わっていますので、「マイデバイス」で新しい情報をご確認のうえ、接続し直してください。\n{link}\n\n'
                     'ご利用期限は変わらず {until} までです。以前のマシンにあったファイルは自動では移行されません。データの移行をご希望の場合は、チケットでお問い合わせください。',
        'ends_subject': '【macyun】ご利用期限を変更しました：{spec}',
        'ends_body': '{spec} のご利用期限を {until} に変更しました（変更前：{old}）。\n\nデバイスを見る：\n{link}',
        'wipe_subject': '【macyun】最終のお知らせ：{spec} のデータは {keep} に消去されます',
        'wipe_body': '{spec} のご利用期限は {until} に終了しています。お預かりしているデータは {keep} に消去し、消去後は復元できません。\n\n'
                     'このマシンや中のデータが必要な場合は、それまでに更新してください。Mac もデータもそのままお使いいただけます。\n{link}',
        'released_subject': '【macyun】ご利用が終了しました：{spec}',
        'released_body': '{spec} のご利用が終了し、マシンを返却いただきました。このマシンは初期化したうえで次のお客様にお貸しするため、データはもう復元できません。\n\n'
                         'macyun をご利用いただき、ありがとうございました。また Mac が必要になりましたら、いつでもお待ちしております。\n{link}',
        'ticket_open_subject': '【macyun】チケット {no} を受け付けました',
        'ticket_open_body': 'お問い合わせいただきありがとうございます。チケット {no} を受け付けました。担当者が返信しましたら、メールでお知らせします。\n\nチケットを見る：\n{link}',
        'hosting_subject': '【macyun】ホスティングのお申し込みを受け付けました',
        'hosting_body': 'macyun のプノンペンのデータセンターでのホスティングをご検討いただき、ありがとうございます。お申し込みを受け付けました。ご入力いただいた連絡先に、構成と料金の確認のため近日中にご連絡します。\n台数：{qty}\n\n'
                        '追加でお伝えいただきたいことがあれば、サポートまでお問い合わせください。\n{support}',
        'welcome_subject': '【macyun】ご登録ありがとうございます',
        'welcome_body': 'アカウントの作成が完了しました。macyun では、プノンペンのデータセンターにある Mac mini と Mac Studio を月単位でお借りいただけます。在庫のある構成はお支払い後すぐに開通し、SSH やリモートデスクトップで接続できます。\n\n'
                        'Mac を選ぶ：\n{link}\n\nご不明な点があれば、いつでも「マイデバイス」からチケットでお問い合わせください。',
    },
    'ko': {
        'unpaid_subject': '[macyun] 주문 {no}의 결제가 아직 완료되지 않았습니다',
        'unpaid_body': '주문 {no}({spec}, {amount})의 결제가 아직 확인되지 않았습니다. {deadline}까지 주문을 보관하며, 이후에는 자동으로 취소됩니다.\n\n결제하기:\n{link}',
        'cancelled_subject': '[macyun] 주문 {no}이(가) 취소되었습니다',
        'cancelled_body': '주문 {no}({spec})이(가) {minutes}분 안에 결제되지 않아 자동으로 취소되었습니다. 요금은 청구되지 않았습니다.\n\n계속 이용하시려면 다시 주문해 주세요.\n{link}',
        'cancelled_admin_body': '주문 {no}({spec})이(가) 취소되었으며 요금은 청구되지 않았습니다. 궁금한 점은 고객 지원팀에 문의해 주세요.\n{support}',
        'ready_subject': '[macyun] 예약하신 Mac이 개통되었습니다(주문 번호 {no})',
        'ready_body': '오래 기다려 주셔서 감사합니다. 예약하신 {spec}의 개통을 마쳤습니다. 이용 기간은 오늘부터 {until}까지입니다.\n\n'
                      '‘내 기기’에 로그인하시면 IP 주소, SSH 계정, UU Remote(UU远程)와 Sunlogin(向日葵) 접속 정보를 확인하실 수 있습니다.\n{link}\n\n'
                      '{ai}보안을 위해 접속 정보는 메일로 보내 드리지 않습니다.',
        'ai_subject': '[macyun] AI 구독이 개통되었습니다: {names}',
        'ai_body': '{spec}에서 주문하신 {names}의 개통을 마쳐 지금 바로 사용하실 수 있습니다. 사용 방법과 개통 상태는 ‘내 기기’에서 확인해 주세요.\n{link}',
        'swap_subject': '[macyun] 이용 중인 Mac을 새 기기로 옮겼습니다: {spec}',
        'swap_body': '{spec}을(를) 안정적으로 이용하실 수 있도록 같은 사양의 다른 기기로 옮겼습니다. IP 주소와 원격 접속 정보가 바뀌었으니 ‘내 기기’에서 새 정보를 확인하고 다시 접속해 주세요.\n{link}\n\n'
                     '이용 기간은 그대로 {until}까지입니다. 이전 기기에 있던 파일은 자동으로 옮겨지지 않습니다. 데이터 이전이 필요하시면 티켓으로 문의해 주세요.',
        'ends_subject': '[macyun] 이용 기간이 변경되었습니다: {spec}',
        'ends_body': '{spec}의 만료일이 {until}(으)로 변경되었습니다(변경 전: {old}).\n\n기기 보기:\n{link}',
        'wipe_subject': '[macyun] 마지막 안내: {spec}의 데이터가 {keep}에 삭제됩니다',
        'wipe_body': '{spec}의 이용 기간이 {until}에 끝났습니다. 보관 중인 데이터는 {keep}에 삭제되며, 삭제 후에는 복구할 수 없습니다.\n\n'
                     '이 기기나 데이터가 계속 필요하시면 그 전에 연장해 주세요. Mac과 데이터는 그대로 유지됩니다.\n{link}',
        'released_subject': '[macyun] 이용이 종료되었습니다: {spec}',
        'released_body': '{spec}의 이용이 끝나 기기를 회수했습니다. 이 기기는 초기화한 뒤 다음 고객에게 배정되므로 기존 데이터는 더 이상 복구할 수 없습니다.\n\n'
                         'macyun을 이용해 주셔서 감사합니다. Mac이 다시 필요하시면 언제든 찾아 주세요.\n{link}',
        'ticket_open_subject': '[macyun] 티켓 {no}이(가) 접수되었습니다',
        'ticket_open_body': '문의해 주셔서 감사합니다. 티켓 {no}을(를) 접수했습니다. 담당자가 답변하면 메일로 알려 드리겠습니다.\n\n티켓 보기:\n{link}',
        'hosting_subject': '[macyun] 호스팅 신청이 접수되었습니다',
        'hosting_body': 'macyun 프놈펜 데이터센터의 호스팅을 검토해 주셔서 감사합니다. 신청을 접수했으며, 남겨 주신 연락처로 구성과 요금을 확인하기 위해 곧 연락드리겠습니다.\n기기 수: {qty}\n\n'
                        '추가로 전하실 내용이 있으면 고객 지원팀에 문의해 주세요.\n{support}',
        'welcome_subject': '[macyun] 가입을 환영합니다',
        'welcome_body': '계정이 만들어졌습니다. macyun에서는 프놈펜 데이터센터에 있는 Mac mini와 Mac Studio를 월 단위로 빌려 쓰실 수 있습니다. 재고가 있는 사양은 결제 즉시 개통되며, SSH나 원격 데스크톱으로 접속하실 수 있습니다.\n\n'
                        'Mac 고르기:\n{link}\n\n궁금한 점이 있으면 언제든 ‘내 기기’에서 티켓으로 문의해 주세요.',
    },
    'es': {
        'unpaid_subject': 'Tu pedido {no} está pendiente de pago',
        'unpaid_body': 'Tu pedido {no} ({spec}, {amount}) aún no está pagado. Te lo reservamos hasta el {deadline}; después se cancelará automáticamente.\n\nPagar ahora:\n{link}',
        'cancelled_subject': 'Hemos cancelado tu pedido {no}',
        'cancelled_body': 'Tu pedido {no} ({spec}) no se pagó en {minutes} minutos, así que lo hemos cancelado. No se te ha cobrado nada.\n\nSi aún quieres el Mac, haz un pedido nuevo:\n{link}',
        'cancelled_admin_body': 'Hemos cancelado tu pedido {no} ({spec}) y no se te ha cobrado nada. Si tienes alguna duda, escribe a soporte:\n{support}',
        'ready_subject': 'Tu Mac reservado ya está listo (pedido {no})',
        'ready_body': 'Gracias por esperar. El {spec} que reservaste ya está activo. El alquiler empieza hoy y dura hasta el {until}.\n\n'
                      'Inicia sesión en Mis equipos para ver la dirección IP, tu acceso SSH y los datos de conexión de UU Remote (UU远程) y Sunlogin (向日葵):\n{link}\n\n'
                      '{ai}Por seguridad, nunca enviamos los datos de conexión por correo.',
        'ai_subject': 'Tu suscripción de IA ya está activa: {names}',
        'ai_body': 'La suscripción {names} que pediste para tu {spec} ya está activa y lista para usar. En Mis equipos verás cómo usarla y su estado:\n{link}',
        'swap_subject': 'Hemos pasado tu Mac a otro equipo: {spec}',
        'swap_body': 'Para que tu {spec} funcione sin problemas, lo hemos pasado a otro equipo con la misma configuración. La dirección IP y los datos de acceso remoto han cambiado: '
                     'consúltalos en Mis equipos y vuelve a conectarte con los nuevos:\n{link}\n\n'
                     'El alquiler sigue durando hasta el {until}. Los archivos del equipo anterior no se pasan automáticamente. Si necesitas ayuda para mover tus datos, abre una incidencia.',
        'ends_subject': 'Ha cambiado la fecha de fin de tu alquiler: {spec}',
        'ends_body': 'El alquiler de tu {spec} termina ahora el {until} (antes era el {old}).\n\nVer tus equipos:\n{link}',
        'wipe_subject': 'Último aviso: los datos de tu {spec} se borrarán el {keep}',
        'wipe_body': 'El alquiler de tu {spec} terminó el {until}. Guardamos tus datos hasta el {keep}; después se borrarán y no se podrán recuperar.\n\n'
                     'Si aún necesitas el equipo o lo que hay en él, renueva antes de esa fecha y todo se quedará tal cual:\n{link}',
        'released_subject': 'Tu alquiler ha terminado: {spec}',
        'released_body': 'El alquiler de tu {spec} ha terminado y el equipo ya se ha devuelto. Lo borraremos antes de asignárselo a otro cliente, así que sus datos ya no se pueden recuperar.\n\n'
                         'Gracias por usar macyun. Cuando vuelvas a necesitar un Mac, aquí estaremos:\n{link}',
        'ticket_open_subject': 'Hemos recibido tu incidencia {no}',
        'ticket_open_body': 'Gracias por escribirnos. Tu incidencia {no} se ha enviado y te avisaremos por correo en cuanto nuestro equipo responda.\n\nVer la incidencia:\n{link}',
        'hosting_subject': 'Hemos recibido tu solicitud de alojamiento',
        'hosting_body': 'Gracias por pensar en macyun para alojar tus equipos en nuestro centro de datos de Nom Pen. Hemos recibido tu solicitud y te contactaremos pronto, '
                        'con los datos que nos dejaste, para confirmar la configuración y el precio.\nEquipos: {qty}\n\n¿Quieres añadir algo? Escribe a soporte:\n{support}',
        'welcome_subject': 'Te damos la bienvenida a macyun',
        'welcome_body': 'Tu cuenta ya está lista. Con macyun puedes alquilar por meses un Mac mini o un Mac Studio en nuestro centro de datos de Nom Pen. '
                        'Las configuraciones en stock se activan en cuanto pagas, y te conectas por SSH o escritorio remoto.\n\nElige un Mac:\n{link}\n\n'
                        'Si tienes cualquier duda, abre una incidencia en Mis equipos cuando quieras.',
    },
    'pt': {
        'unpaid_subject': 'Seu pedido {no} está aguardando pagamento',
        'unpaid_body': 'Seu pedido {no} ({spec}, {amount}) ainda não foi pago. Vamos reservá-lo até {deadline}; depois disso, ele é cancelado automaticamente.\n\nPagar agora:\n{link}',
        'cancelled_subject': 'Seu pedido {no} foi cancelado',
        'cancelled_body': 'Seu pedido {no} ({spec}) não foi pago em {minutes} minutos e, por isso, foi cancelado. Nenhuma cobrança foi feita.\n\n'
                          'Se ainda quiser o Mac, é só fazer um novo pedido:\n{link}',
        'cancelled_admin_body': 'Seu pedido {no} ({spec}) foi cancelado e nenhuma cobrança foi feita. Se tiver alguma dúvida, fale com o suporte:\n{support}',
        'ready_subject': 'Seu Mac reservado está pronto (pedido {no})',
        'ready_body': 'Obrigado por aguardar. O {spec} que você reservou já está ativo. O aluguel começa hoje e vai até {until}.\n\n'
                      'Entre em Meus dispositivos para ver o endereço IP, seu acesso SSH e os dados de conexão do UU Remote (UU远程) e do Sunlogin (向日葵):\n{link}\n\n'
                      '{ai}Por segurança, nunca enviamos dados de conexão por e-mail.',
        'ai_subject': 'Sua assinatura de IA está ativa: {names}',
        'ai_body': 'A assinatura {names} que você pediu para o seu {spec} já está ativa e pronta para usar. Veja como usar e o status em Meus dispositivos:\n{link}',
        'swap_subject': 'Seu Mac foi transferido para outra máquina: {spec}',
        'swap_body': 'Para manter seu {spec} funcionando bem, nós o transferimos para outra máquina com a mesma configuração. O endereço IP e os dados de acesso remoto mudaram. '
                     'Veja os novos em Meus dispositivos e conecte-se de novo com eles:\n{link}\n\n'
                     'O aluguel continua até {until}. Os arquivos da máquina antiga não são transferidos automaticamente. Se precisar de ajuda para mover seus dados, abra um chamado.',
        'ends_subject': 'A data de término do seu aluguel mudou: {spec}',
        'ends_body': 'O aluguel do seu {spec} agora termina em {until} (antes era {old}).\n\nVer seus dispositivos:\n{link}',
        'wipe_subject': 'Último aviso: os dados do seu {spec} serão apagados em {keep}',
        'wipe_body': 'O aluguel do seu {spec} terminou em {until}. Guardamos seus dados até {keep}; depois disso, eles são apagados e não dá para recuperá-los.\n\n'
                     'Se ainda precisar da máquina ou do que está nela, renove antes dessa data e tudo continua do jeito que está:\n{link}',
        'released_subject': 'Seu aluguel terminou: {spec}',
        'released_body': 'O aluguel do seu {spec} terminou e a máquina foi devolvida. Ela será apagada antes de ir para outro cliente, então os dados que estavam nela não podem mais ser recuperados.\n\n'
                         'Obrigado por usar a macyun. Quando precisar de um Mac de novo, estamos aqui:\n{link}',
        'ticket_open_subject': 'Recebemos seu chamado {no}',
        'ticket_open_body': 'Obrigado pelo contato. Seu chamado {no} foi enviado e avisaremos por e-mail assim que nossa equipe responder.\n\nVer o chamado:\n{link}',
        'hosting_subject': 'Recebemos sua solicitação de hospedagem',
        'hosting_body': 'Obrigado por considerar a macyun para hospedar seus equipamentos no nosso data center em Phnom Penh. Recebemos sua solicitação e entraremos em contato em breve, '
                        'pelos dados que você deixou, para confirmar a configuração e o preço.\nEquipamentos: {qty}\n\nQuer acrescentar alguma coisa? Fale com o suporte:\n{support}',
        'welcome_subject': 'Boas-vindas à macyun',
        'welcome_body': 'Sua conta está pronta. Com a macyun, você aluga por mês um Mac mini ou um Mac Studio no nosso data center em Phnom Penh. '
                        'As configurações em estoque ficam prontas assim que você paga, e a conexão é por SSH ou área de trabalho remota.\n\nEscolha um Mac:\n{link}\n\n'
                        'Se tiver qualquer dúvida, abra um chamado em Meus dispositivos quando quiser.',
    },
    'fr': {
        'unpaid_subject': 'Votre commande {no} est en attente de paiement',
        'unpaid_body': 'Votre commande {no} ({spec}, {amount}) n’a pas encore été réglée. Nous la conservons jusqu’au {deadline} ; passé ce délai, elle sera annulée automatiquement.\n\n'
                       'Payer maintenant :\n{link}',
        'cancelled_subject': 'Votre commande {no} a été annulée',
        'cancelled_body': 'Votre commande {no} ({spec}) n’a pas été réglée dans les {minutes} minutes : nous l’avons donc annulée. Aucun montant ne vous a été débité.\n\n'
                          'Si vous souhaitez toujours ce Mac, il vous suffit de passer une nouvelle commande :\n{link}',
        'cancelled_admin_body': 'Votre commande {no} ({spec}) a été annulée et aucun montant ne vous a été débité. Pour toute question, contactez le support :\n{support}',
        'ready_subject': 'Votre Mac réservé est prêt (commande {no})',
        'ready_body': 'Merci de votre patience. Le {spec} que vous avez réservé est désormais actif. Votre location commence aujourd’hui et court jusqu’au {until}.\n\n'
                      'Connectez-vous à Mes appareils pour retrouver l’adresse IP, vos identifiants SSH et les informations de connexion UU Remote (UU远程) et Sunlogin (向日葵) :\n{link}\n\n'
                      '{ai}Pour votre sécurité, nous n’envoyons jamais les informations de connexion par e-mail.',
        'ai_subject': 'Votre abonnement IA est actif : {names}',
        'ai_body': 'L’abonnement {names} que vous avez commandé pour votre {spec} est maintenant actif et prêt à l’emploi. Son mode d’emploi et son état se trouvent dans Mes appareils :\n{link}',
        'swap_subject': 'Votre Mac a été transféré sur une autre machine : {spec}',
        'swap_body': 'Pour que votre {spec} fonctionne de façon fiable, nous l’avons transféré sur une autre machine de même configuration. L’adresse IP et les informations d’accès à distance ont changé : '
                     'retrouvez les nouvelles dans Mes appareils et reconnectez-vous avec elles :\n{link}\n\n'
                     'Votre location court toujours jusqu’au {until}. Les fichiers de l’ancienne machine ne sont pas transférés automatiquement. Si vous avez besoin d’aide pour déplacer vos données, ouvrez un ticket.',
        'ends_subject': 'La date de fin de votre location a changé : {spec}',
        'ends_body': 'La location de votre {spec} prend désormais fin le {until} (au lieu du {old}).\n\nVoir vos appareils :\n{link}',
        'wipe_subject': 'Dernier rappel : les données de votre {spec} seront effacées le {keep}',
        'wipe_body': 'La location de votre {spec} a pris fin le {until}. Nous conservons vos données jusqu’au {keep} ; elles seront ensuite effacées et ne pourront plus être récupérées.\n\n'
                     'Si vous avez encore besoin de cette machine ou de son contenu, renouvelez avant cette date : tout restera tel quel.\n{link}',
        'released_subject': 'Votre location est terminée : {spec}',
        'released_body': 'La location de votre {spec} est terminée et la machine a été restituée. Elle sera effacée avant d’être attribuée à un autre client : ses données ne peuvent donc plus être récupérées.\n\n'
                         'Merci d’avoir choisi macyun. Le jour où vous aurez de nouveau besoin d’un Mac, nous serons là :\n{link}',
        'ticket_open_subject': 'Nous avons bien reçu votre ticket {no}',
        'ticket_open_body': 'Merci de nous avoir contactés. Votre ticket {no} a bien été envoyé ; nous vous préviendrons par e-mail dès que notre équipe aura répondu.\n\nVoir le ticket :\n{link}',
        'hosting_subject': 'Nous avons bien reçu votre demande d’hébergement',
        'hosting_body': 'Merci d’envisager macyun pour héberger vos appareils dans notre centre de données de Phnom Penh. Nous avons bien reçu votre demande et vous contacterons rapidement, '
                        'via les coordonnées indiquées, pour confirmer la configuration et le tarif.\nAppareils : {qty}\n\nVous souhaitez ajouter une précision ? Contactez le support :\n{support}',
        'welcome_subject': 'Bienvenue chez macyun',
        'welcome_body': 'Votre compte est prêt. Avec macyun, vous louez au mois un Mac mini ou un Mac Studio dans notre centre de données de Phnom Penh. '
                        'Les configurations en stock sont actives dès le paiement, et vous vous y connectez en SSH ou par bureau à distance.\n\nChoisir un Mac :\n{link}\n\n'
                        'Pour toute question, ouvrez un ticket depuis Mes appareils, à tout moment.',
    },
    'de': {
        'unpaid_subject': 'Deine Bestellung {no} wartet auf die Zahlung',
        'unpaid_body': 'Deine Bestellung {no} ({spec}, {amount}) ist noch nicht bezahlt. Wir halten sie bis zum {deadline} für dich bereit, danach wird sie automatisch storniert.\n\n'
                       'Jetzt bezahlen:\n{link}',
        'cancelled_subject': 'Deine Bestellung {no} wurde storniert',
        'cancelled_body': 'Deine Bestellung {no} ({spec}) wurde nicht innerhalb von {minutes} Minuten bezahlt und deshalb storniert. Es wurde nichts abgebucht.\n\n'
                          'Wenn du den Mac trotzdem möchtest, bestell einfach neu:\n{link}',
        'cancelled_admin_body': 'Deine Bestellung {no} ({spec}) wurde storniert, es wurde nichts abgebucht. Bei Fragen wende dich an den Support:\n{support}',
        'ready_subject': 'Dein vorbestellter Mac ist bereit (Bestellung {no})',
        'ready_body': 'Danke fürs Warten. Der {spec}, den du vorbestellt hast, läuft jetzt. Die Mietzeit beginnt heute und läuft bis zum {until}.\n\n'
                      'Melde dich unter „Meine Geräte“ an. Dort findest du die IP-Adresse, deinen SSH-Zugang und die Verbindungsdaten für UU Remote (UU远程) und Sunlogin (向日葵):\n{link}\n\n'
                      '{ai}Zu deiner Sicherheit verschicken wir Verbindungsdaten nie per E-Mail.',
        'ai_subject': 'Dein KI-Abo ist aktiv: {names}',
        'ai_body': 'Dein Abo „{names}“ für deinen {spec} ist jetzt aktiv und einsatzbereit. Wie du es nutzt und wie der Stand ist, siehst du unter „Meine Geräte“:\n{link}',
        'swap_subject': 'Dein Mac läuft jetzt auf einer anderen Maschine: {spec}',
        'swap_body': 'Damit dein {spec} zuverlässig läuft, haben wir ihn auf eine andere Maschine mit derselben Konfiguration umgezogen. IP-Adresse und Fernzugriffsdaten haben sich geändert. '
                     'Du findest die neuen unter „Meine Geräte“ – verbinde dich damit bitte neu:\n{link}\n\n'
                     'Die Mietzeit läuft weiterhin bis zum {until}. Dateien von der alten Maschine werden nicht automatisch übertragen. Wenn du Hilfe beim Umzug deiner Daten brauchst, eröffne ein Ticket.',
        'ends_subject': 'Das Ende deiner Miete hat sich geändert: {spec}',
        'ends_body': 'Die Miete für deinen {spec} endet jetzt am {until} (vorher am {old}).\n\nDeine Geräte ansehen:\n{link}',
        'wipe_subject': 'Letzte Erinnerung: Die Daten auf deinem {spec} werden am {keep} gelöscht',
        'wipe_body': 'Die Miete für deinen {spec} ist am {until} abgelaufen. Wir bewahren deine Daten bis zum {keep} auf, danach werden sie gelöscht und lassen sich nicht wiederherstellen.\n\n'
                     'Wenn du die Maschine oder etwas darauf noch brauchst, verlängere vorher – dann bleibt alles, wie es ist:\n{link}',
        'released_subject': 'Deine Miete ist beendet: {spec}',
        'released_body': 'Die Miete für deinen {spec} ist beendet und die Maschine wurde zurückgegeben. Sie wird gelöscht, bevor sie an jemand anderen geht – die Daten darauf lassen sich nicht mehr wiederherstellen.\n\n'
                         'Danke, dass du macyun genutzt hast. Wenn du wieder einen Mac brauchst, sind wir da:\n{link}',
        'ticket_open_subject': 'Wir haben dein Ticket {no} erhalten',
        'ticket_open_body': 'Danke für deine Nachricht. Dein Ticket {no} ist eingegangen. Sobald unser Team antwortet, bekommst du eine E-Mail.\n\nTicket ansehen:\n{link}',
        'hosting_subject': 'Wir haben deine Hosting-Anfrage erhalten',
        'hosting_body': 'Danke, dass du überlegst, deine Geräte bei macyun in unserem Rechenzentrum in Phnom Penh unterzubringen. Deine Anfrage ist eingegangen. '
                        'Wir melden uns bald über die angegebenen Kontaktdaten, um Konfiguration und Preis abzustimmen.\nGeräte: {qty}\n\n'
                        'Möchtest du noch etwas ergänzen? Wende dich an den Support:\n{support}',
        'welcome_subject': 'Willkommen bei macyun',
        'welcome_body': 'Dein Konto ist eingerichtet. Bei macyun mietest du einen Mac mini oder Mac Studio monatsweise in unserem Rechenzentrum in Phnom Penh. '
                        'Konfigurationen, die auf Lager sind, laufen direkt nach der Zahlung, und du verbindest dich per SSH oder Remote-Desktop.\n\nMac auswählen:\n{link}\n\n'
                        'Wenn du Fragen hast, eröffne jederzeit ein Ticket unter „Meine Geräte“.',
    },
    'ru': {
        'unpaid_subject': 'Заказ {no} ожидает оплаты',
        'unpaid_body': 'Заказ {no} ({spec}, {amount}) ещё не оплачен. Мы сохраним его до {deadline}, после этого он будет отменён автоматически.\n\nОплатить:\n{link}',
        'cancelled_subject': 'Заказ {no} отменён',
        'cancelled_body': 'Заказ {no} ({spec}) не был оплачен в течение {minutes} минут, поэтому мы его отменили. Деньги не списывались.\n\n'
                          'Если вам всё ещё нужен этот Mac, просто оформите новый заказ:\n{link}',
        'cancelled_admin_body': 'Заказ {no} ({spec}) отменён, деньги не списывались. Если остались вопросы, напишите в поддержку:\n{support}',
        'ready_subject': 'Ваш Mac по предзаказу готов (заказ {no})',
        'ready_body': 'Спасибо, что дождались. {spec} по вашему предзаказу готов к работе. Аренда начинается сегодня и действует до {until}.\n\n'
                      'IP-адрес, данные для входа по SSH и параметры подключения через UU Remote (UU远程) и Sunlogin (向日葵) вы найдёте в разделе «Мои устройства»:\n{link}\n\n'
                      '{ai}В целях безопасности мы никогда не отправляем данные для подключения по почте.',
        'ai_subject': 'Подписка на ИИ подключена: {names}',
        'ai_body': 'Подписка {names}, которую вы заказали для {spec}, подключена и готова к работе. Как ею пользоваться и в каком она статусе, смотрите в разделе «Мои устройства»:\n{link}',
        'swap_subject': 'Ваш Mac перенесён на другой компьютер: {spec}',
        'swap_body': 'Чтобы {spec} работал стабильно, мы перенесли его на другой компьютер с такой же конфигурацией. IP-адрес и данные для удалённого доступа изменились: '
                     'посмотрите новые в разделе «Мои устройства» и подключитесь заново:\n{link}\n\n'
                     'Аренда по-прежнему действует до {until}. Файлы со старого компьютера автоматически не переносятся. Если нужна помощь с переносом данных, создайте обращение.',
        'ends_subject': 'Изменена дата окончания аренды: {spec}',
        'ends_body': 'Аренда {spec} теперь заканчивается {until} (раньше — {old}).\n\nМои устройства:\n{link}',
        'wipe_subject': 'Последнее напоминание: данные на {spec} будут удалены {keep}',
        'wipe_body': 'Аренда {spec} закончилась {until}. Мы храним ваши данные до {keep}, после этого они будут удалены без возможности восстановления.\n\n'
                     'Если компьютер или данные на нём ещё нужны, продлите аренду до этой даты — всё останется как есть:\n{link}',
        'released_subject': 'Аренда завершена: {spec}',
        'released_body': 'Аренда {spec} завершена, компьютер возвращён. Перед передачей другому клиенту он будет очищен, поэтому восстановить данные на нём уже нельзя.\n\n'
                         'Спасибо, что пользовались macyun. Когда снова понадобится Mac, мы на связи:\n{link}',
        'ticket_open_subject': 'Мы получили ваше обращение {no}',
        'ticket_open_body': 'Спасибо, что написали. Обращение {no} отправлено — мы сообщим по почте, как только команда ответит.\n\nОткрыть обращение:\n{link}',
        'hosting_subject': 'Мы получили вашу заявку на размещение',
        'hosting_body': 'Спасибо, что рассматриваете macyun для размещения вашего оборудования в нашем дата-центре в Пномпене. Заявка получена: скоро мы свяжемся с вами '
                        'по указанным контактам, чтобы согласовать конфигурацию и стоимость.\nУстройств: {qty}\n\nХотите что-то добавить? Напишите в поддержку:\n{support}',
        'welcome_subject': 'Добро пожаловать в macyun',
        'welcome_body': 'Ваш аккаунт создан. В macyun можно помесячно арендовать Mac mini или Mac Studio в нашем дата-центре в Пномпене. '
                        'Конфигурации в наличии подключаются сразу после оплаты, а подключиться можно по SSH или через удалённый рабочий стол.\n\nВыбрать Mac:\n{link}\n\n'
                        'Если появятся вопросы, создайте обращение в разделе «Мои устройства» в любое время.',
    },
}
