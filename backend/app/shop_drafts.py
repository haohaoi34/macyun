"""Draft page texts for the shop's usual products, by address (slug): the three Claude plans (Pro, Max, Ultra) in all ten
site languages. The shop sells Claude only (no gift cards).

    python -m app.cli shop-texts              fills in what is still empty for products with these addresses
    python -m app.cli shop-texts --overwrite  replaces those fields with the drafts

Everything here can be edited in the back office afterwards (点卡 → product → 商品页内容)."""

# ---------- Claude: one set of words per language, the plan's own lines filled in ----------
# tiers: (slug, name, region, who it is for, next step up or '')

CLAUDE = {
    'zh-CN': {
        'tiers': {
            'claude-pro': ('个人会员，按月购买', '每天都会用 Claude 写作、编程、整理资料的个人。', '用量不够时，可以看 Claude Max 和 Claude Ultra。'),
            'claude-max': ('5 小时和每周用量都是 Pro 的 5 倍', '每天大量使用 Claude、经常用到 Pro 用量上限的个人。', '需要更多用量的，可以选 Claude Ultra。'),
            'claude-ultra': ('每周用量是 Pro 的 10 倍', '把 Claude 当作主要工作工具、全天高强度使用的个人。', ''),
        },
        'intro': '{name} 个人会员。付款后在订单页查看兑换码，兑换到你自己的 Claude 账户。',
        'highlights': ['有现货的付款后立即发货', '按月购买，期满可续费', '支持支付宝和 USDT，不注册也能买'],
        'body': '## 适合谁\n{who}{next}\n\n## 你会收到什么\n- 一个 {name} 兑换码，时长以你选的规格为准\n- 兑换码只显示在订单页，邮件里只有发货提醒\n\n## 兑换前\n兑换码兑换到你当前登录的 Claude 账户。请先确认登录的是要开通的账户，再按订单页上的步骤兑换。',
        'howto': '付款后，在订单页点「显示兑换码」\n在浏览器里登录你要开通的 Claude 账户\n按订单页上的步骤输入兑换码，开通后刷新页面即可使用',
        'notes': '仅限个人账户使用，一个兑换码只能兑换一次。\n兑换前请确认登录的是要开通的账户，兑换后无法转移到其他账户。\n点「显示兑换码」即视为已交付，之后不支持无理由退款。\nMacYun 是独立商家，不是 Anthropic 的官方销售渠道。',
        'faq': '能给别人买吗？\n可以。把订单页上的兑换码交给对方，由对方在自己的账户里兑换。\n\n兑换码无法使用怎么办？\n请尽快联系客服并提供订单号。核实确属兑换码本身的问题，我们为你更换兑换码或全额退款。\n\n没有现货时多久能发货？\n显示「预定」的规格，最晚在页面写明的时间内发货；到货后按付款先后发货，并发邮件提醒你。',
    },
    'zh-TW': {
        'tiers': {
            'claude-pro': ('個人會員，按月購買', '每天都會用 Claude 寫作、寫程式、整理資料的人。', '用量不夠時，可以看 Claude Max 和 Claude Ultra。'),
            'claude-max': ('5 小時和每週用量都是 Pro 的 5 倍', '每天大量使用 Claude、常常用到 Pro 用量上限的人。', '需要更多用量的，可以選 Claude Ultra。'),
            'claude-ultra': ('每週用量是 Pro 的 10 倍', '把 Claude 當作主要工作工具、整天高強度使用的人。', ''),
        },
        'intro': '{name} 個人會員。付款後在訂單頁面查看序號，兌換到你自己的 Claude 帳號。',
        'highlights': ['有現貨的付款後立即出貨', '按月購買，到期可續費', '支援支付寶和 USDT，不註冊也能買'],
        'body': '## 適合誰\n{who}{next}\n\n## 你會收到什麼\n- 一組 {name} 序號，時長以你選的規格為準\n- 序號只顯示在訂單頁面，電子郵件只有出貨通知\n\n## 兌換前\n序號會兌換到你目前登入的 Claude 帳號。請先確認登入的是要開通的帳號，再依照訂單頁面上的步驟兌換。',
        'howto': '付款後，在訂單頁面點「顯示序號」\n在瀏覽器登入你要開通的 Claude 帳號\n依照訂單頁面上的步驟輸入序號，開通後重新整理頁面即可使用',
        'notes': '僅限個人帳號使用，一組序號只能兌換一次。\n兌換前請確認登入的是要開通的帳號，兌換後無法轉移到其他帳號。\n點「顯示序號」即視為已交付，之後不支援無理由退款。\nMacYun 是獨立商家，不是 Anthropic 的官方銷售管道。',
        'faq': '可以買給別人嗎？\n可以。把訂單頁面上的序號交給對方，由對方在自己的帳號兌換。\n\n序號無法使用怎麼辦？\n請盡快聯絡客服並提供訂單編號。經確認確實是序號本身的問題，我們會為你更換序號或全額退款。\n\n缺貨時多久會出貨？\n顯示「預訂」的規格，最晚在頁面寫明的時間內出貨；到貨後依付款先後出貨，並寄信提醒你。',
    },
    'en': {
        'tiers': {
            'claude-pro': ('Individual plan, bought by the month', 'Anyone who uses Claude every day for writing, coding or research.', ' Need more? See Claude Max and Claude Ultra.'),
            'claude-max': ('5 times Pro’s usage, per 5 hours and per week', 'People who use Claude heavily every day and keep reaching the Pro limits.', ' Need even more? Choose Claude Ultra.'),
            'claude-ultra': ('10 times Pro’s weekly usage', 'People who rely on Claude as their main work tool, all day long.', ''),
        },
        'intro': '{name} for one person. After paying, view your code on the order page and redeem it to your own Claude account.',
        'highlights': ['In stock: delivered the moment you pay', 'One month at a time, renew when it ends', 'Pay with Alipay or USDT, no account needed'],
        'body': '## Who it is for\n{who}{next}\n\n## What you get\n- One {name} code, for the length you choose\n- The code appears only on your order page; our emails just tell you it is ready\n\n## Before you redeem\nThe code is redeemed to the Claude account you are signed in to. Make sure it is the account you want to upgrade, then follow the steps on the order page.',
        'howto': 'After paying, click “Show codes” on the order page\nSign in to the Claude account you want to upgrade in your browser\nEnter the code as shown on the order page, then reload the page to start using it',
        'notes': 'For personal accounts only. Each code can be redeemed once.\nMake sure you are signed in to the right account first: a redeemed code cannot be moved to another account.\nClicking “Show codes” counts as delivery; after that there are no refunds for a change of mind.\nMacYun is an independent seller, not an official sales channel of Anthropic.',
        'faq': 'Can I buy it for someone else?\nYes. Give them the code from your order page and they redeem it in their own account.\n\nWhat if the code does not work?\nContact us as soon as you can with your order number. If the code itself is at fault, we replace it or refund you in full.\n\nHow long does a pre-order take?\nOptions marked “Pre-order” are delivered no later than the time shown on the page, in order of payment, and we email you when they arrive.',
    },
    'ja': {
        'tiers': {
            'claude-pro': ('個人プラン、月単位で購入', '文章作成やプログラミング、調べものに Claude を毎日使う方。', '使用量が足りない場合は、Claude Max・Claude Ultra もご覧ください。'),
            'claude-max': ('5 時間ごと・週ごとに Pro の 5 倍の使用量', 'Claude を毎日たくさん使い、Pro の上限によく達する方。', 'さらに多く使う場合は、Claude Ultra をお選びください。'),
            'claude-ultra': ('週の使用量が Pro の 10 倍', 'Claude を仕事のメインツールとして、一日中使う方。', ''),
        },
        'intro': '個人向けの {name} です。お支払い後、注文ページでコードを確認し、ご自身の Claude アカウントで引き換えてください。',
        'highlights': ['在庫ありはお支払い後すぐにお届け', '1か月単位で購入、期間終了後も継続可能', 'Alipay・USDT に対応、会員登録なしで購入可能'],
        'body': '## こんな方に\n{who}{next}\n\n## お届けするもの\n- {name} のコード 1 つ（期間はお選びいただいたもの）\n- コードは注文ページにのみ表示され、メールはお届けのお知らせだけです\n\n## 引き換える前に\nコードは、ログイン中の Claude アカウントで引き換えられます。アップグレードしたいアカウントでログインしていることを確かめてから、注文ページの手順に沿って引き換えてください。',
        'howto': 'お支払い後、注文ページで「コードを表示」を押す\nブラウザで、アップグレードしたい Claude アカウントにログインする\n注文ページの手順どおりにコードを入力し、ページを再読み込みすると使えるようになります',
        'notes': '個人アカウント専用です。コードは 1 回だけ引き換えられます。\n引き換える前に、正しいアカウントでログインしているかご確認ください。引き換え後は別のアカウントに移せません。\n「コードを表示」を押した時点でお届け済みとなり、その後のお客様都合による返金はできません。\nMacYun は独立した販売店で、Anthropic の公式販売チャネルではありません。',
        'faq': 'ほかの人に贈れますか？\nはい。注文ページのコードを相手に渡し、相手のアカウントで引き換えてもらってください。\n\nコードが使えない場合は？\n注文番号を添えて、できるだけ早くご連絡ください。コード自体の問題と確認できた場合は、交換または全額返金いたします。\n\n在庫切れのときはどのくらいで届きますか？\n「ご予約」と表示されている商品は、ページに記載の期限までに、お支払い順にお届けします。入荷したらメールでお知らせします。',
    },
    'ko': {
        'tiers': {
            'claude-pro': ('개인 구독, 월 단위 구매', '글쓰기와 코딩, 자료 정리에 Claude를 매일 쓰는 분.', ' 사용량이 부족하면 Claude Max와 Claude Ultra를 확인하세요.'),
            'claude-max': ('5시간·주간 사용량 모두 Pro의 5배', 'Claude를 매일 많이 쓰고 Pro 한도에 자주 닿는 분.', ' 더 많이 쓴다면 Claude Ultra를 고르세요.'),
            'claude-ultra': ('주간 사용량이 Pro의 10배', 'Claude를 주 업무 도구로 하루 종일 쓰는 분.', ''),
        },
        'intro': '개인용 {name}입니다. 결제 후 주문 페이지에서 코드를 확인하고 내 Claude 계정에서 사용하세요.',
        'highlights': ['재고가 있으면 결제 즉시 발송', '1개월 단위 구매, 만료 후 연장 가능', 'Alipay와 USDT 결제, 회원가입 없이 구매 가능'],
        'body': '## 이런 분께 알맞습니다\n{who}{next}\n\n## 받으시는 것\n- {name} 코드 1개(기간은 선택한 옵션 기준)\n- 코드는 주문 페이지에만 표시되며, 메일에는 발송 알림만 있습니다\n\n## 사용하기 전에\n코드는 지금 로그인한 Claude 계정에 적용됩니다. 업그레이드할 계정으로 로그인했는지 먼저 확인한 뒤, 주문 페이지의 안내에 따라 사용하세요.',
        'howto': '결제 후 주문 페이지에서 ‘코드 보기’를 누릅니다\n브라우저에서 업그레이드할 Claude 계정에 로그인합니다\n주문 페이지 안내대로 코드를 입력하고, 페이지를 새로 고치면 바로 쓸 수 있습니다',
        'notes': '개인 계정 전용이며, 코드는 한 번만 사용할 수 있습니다.\n사용 전에 올바른 계정으로 로그인했는지 확인하세요. 사용한 코드는 다른 계정으로 옮길 수 없습니다.\n‘코드 보기’를 누르면 발송이 완료된 것으로 보며, 이후 단순 변심에 의한 환불은 되지 않습니다.\nMacYun은 독립 판매자이며 Anthropic의 공식 판매 채널이 아닙니다.',
        'faq': '다른 사람에게 선물할 수 있나요?\n네. 주문 페이지의 코드를 전달하면 받는 분이 자신의 계정에서 사용하면 됩니다.\n\n코드가 작동하지 않으면 어떻게 하나요?\n주문 번호와 함께 최대한 빨리 연락해 주세요. 코드 자체의 문제로 확인되면 교환하거나 전액 환불해 드립니다.\n\n재고가 없을 때는 얼마나 걸리나요?\n‘예약 주문’으로 표시된 옵션은 페이지에 적힌 시간 안에 결제 순서대로 발송되며, 입고되면 메일로 알려 드립니다.',
    },
    'es': {
        'tiers': {
            'claude-pro': ('Plan individual, por meses', 'Quien usa Claude a diario para escribir, programar o investigar.', ' ¿Necesitas más? Mira Claude Max y Claude Ultra.'),
            'claude-max': ('5 veces el uso de Pro, cada 5 horas y cada semana', 'Quien usa Claude intensamente cada día y suele llegar a los límites de Pro.', ' ¿Necesitas aún más? Elige Claude Ultra.'),
            'claude-ultra': ('10 veces el uso semanal de Pro', 'Quien trabaja con Claude como herramienta principal durante todo el día.', ''),
        },
        'intro': '{name} para una persona. Después de pagar, consulta tu código en la página del pedido y canjéalo en tu propia cuenta de Claude.',
        'highlights': ['En stock: se entrega en cuanto pagas', 'Un mes cada vez, renovable al terminar', 'Paga con Alipay o USDT, sin necesidad de cuenta'],
        'body': '## Para quién es\n{who}{next}\n\n## Qué recibes\n- Un código de {name} por el periodo que elijas\n- El código solo aparece en la página de tu pedido; nuestros correos solo te avisan de que está listo\n\n## Antes de canjear\nEl código se canjea en la cuenta de Claude con la que has iniciado sesión. Comprueba que es la cuenta que quieres mejorar y sigue los pasos de la página del pedido.',
        'howto': 'Después de pagar, pulsa «Mostrar códigos» en la página del pedido\nInicia sesión en tu navegador con la cuenta de Claude que quieres mejorar\nIntroduce el código como se indica en la página del pedido y recarga la página para empezar a usarlo',
        'notes': 'Solo para cuentas personales. Cada código se puede canjear una vez.\nAntes de canjear, comprueba que estás en la cuenta correcta: un código canjeado no se puede pasar a otra cuenta.\nPulsar «Mostrar códigos» cuenta como entrega; a partir de ahí no hay reembolsos por cambio de opinión.\nMacYun es un vendedor independiente, no un canal de venta oficial de Anthropic.',
        'faq': '¿Puedo comprarlo para otra persona?\nSí. Pásale el código de la página del pedido y que lo canjee en su propia cuenta.\n\n¿Y si el código no funciona?\nEscríbenos cuanto antes con el número de pedido. Si el problema es del código, te lo cambiamos o te devolvemos el importe completo.\n\n¿Cuánto tarda una reserva?\nLas opciones marcadas como «Reserva» se entregan como muy tarde en el plazo que indica la página, por orden de pago, y te avisamos por correo cuando llegan.',
    },
    'fr': {
        'tiers': {
            'claude-pro': ('Abonnement individuel, au mois', 'Toute personne qui utilise Claude chaque jour pour écrire, coder ou se documenter.', ' Besoin de plus ? Voyez Claude Max et Claude Ultra.'),
            'claude-max': ('5 fois l’usage de Pro, par tranche de 5 heures et par semaine', 'Les personnes qui utilisent Claude intensivement chaque jour et atteignent souvent les limites de Pro.', ' Besoin d’encore plus ? Choisissez Claude Ultra.'),
            'claude-ultra': ('10 fois l’usage hebdomadaire de Pro', 'Les personnes dont Claude est l’outil de travail principal, toute la journée.', ''),
        },
        'intro': '{name} pour une personne. Après le paiement, affichez votre code sur la page de la commande et utilisez-le sur votre propre compte Claude.',
        'highlights': ['En stock : livré dès le paiement', 'Au mois, renouvelable à l’échéance', 'Paiement par Alipay ou USDT, sans compte'],
        'body': '## Pour qui\n{who}{next}\n\n## Ce que vous recevez\n- Un code {name} pour la durée choisie\n- Le code s’affiche uniquement sur la page de votre commande ; nos e-mails vous préviennent simplement qu’il est prêt\n\n## Avant d’utiliser le code\nLe code s’applique au compte Claude auquel vous êtes connecté. Vérifiez qu’il s’agit du compte à mettre à niveau, puis suivez les étapes de la page de la commande.',
        'howto': 'Après le paiement, cliquez sur « Afficher les codes » sur la page de la commande\nDans votre navigateur, connectez-vous au compte Claude à mettre à niveau\nSaisissez le code comme indiqué sur la page de la commande, puis rechargez la page pour en profiter',
        'notes': 'Réservé aux comptes personnels. Chaque code ne peut être utilisé qu’une fois.\nVérifiez d’abord que vous êtes sur le bon compte : un code utilisé ne peut pas être transféré.\nCliquer sur « Afficher les codes » vaut livraison ; ensuite, aucun remboursement pour un simple changement d’avis.\nMacYun est un vendeur indépendant, pas un canal de vente officiel d’Anthropic.',
        'faq': 'Puis-je l’acheter pour quelqu’un d’autre ?\nOui. Transmettez-lui le code de la page de la commande ; il l’utilise sur son propre compte.\n\nEt si le code ne fonctionne pas ?\nContactez-nous au plus vite avec le numéro de commande. Si le code lui-même est en cause, nous le remplaçons ou vous remboursons intégralement.\n\nCombien de temps pour une précommande ?\nLes options marquées « Précommande » sont livrées au plus tard dans le délai indiqué sur la page, dans l’ordre des paiements, et nous vous prévenons par e-mail.',
    },
    'de': {
        'tiers': {
            'claude-pro': ('Persönliches Abo, monatsweise', 'Alle, die Claude jeden Tag zum Schreiben, Programmieren oder Recherchieren nutzen.', ' Reicht das nicht? Sieh dir Claude Max und Claude Ultra an.'),
            'claude-max': ('5-mal so viel Nutzung wie Pro, je 5 Stunden und je Woche', 'Alle, die Claude täglich intensiv nutzen und oft an die Grenzen von Pro stoßen.', ' Brauchst du noch mehr? Nimm Claude Ultra.'),
            'claude-ultra': ('10-mal so viel Wochennutzung wie Pro', 'Alle, für die Claude den ganzen Tag das wichtigste Arbeitswerkzeug ist.', ''),
        },
        'intro': '{name} für eine Person. Nach der Zahlung findest du den Code auf der Bestellseite und löst ihn in deinem eigenen Claude-Konto ein.',
        'highlights': ['Auf Lager: sofort nach der Zahlung geliefert', 'Monatsweise, nach Ablauf verlängerbar', 'Bezahlen mit Alipay oder USDT, ohne Konto'],
        'body': '## Für wen\n{who}{next}\n\n## Was du bekommst\n- Einen {name}-Code für die gewählte Laufzeit\n- Der Code steht nur auf deiner Bestellseite; unsere E-Mails sagen dir nur, dass er bereitliegt\n\n## Vor dem Einlösen\nDer Code wird in dem Claude-Konto eingelöst, in dem du angemeldet bist. Prüfe, ob es das richtige Konto ist, und folge dann den Schritten auf der Bestellseite.',
        'howto': 'Klicke nach der Zahlung auf der Bestellseite auf „Codes anzeigen“\nMelde dich im Browser bei dem Claude-Konto an, das du upgraden willst\nGib den Code wie auf der Bestellseite beschrieben ein und lade die Seite neu – schon kannst du loslegen',
        'notes': 'Nur für persönliche Konten. Jeder Code lässt sich einmal einlösen.\nPrüfe vorher, ob du im richtigen Konto angemeldet bist: Ein eingelöster Code lässt sich nicht auf ein anderes Konto übertragen.\nEin Klick auf „Codes anzeigen“ gilt als Lieferung; danach gibt es keine Erstattung, nur weil du es dir anders überlegst.\nMacYun ist ein unabhängiger Händler und kein offizieller Vertriebskanal von Anthropic.',
        'faq': 'Kann ich es für jemand anderen kaufen?\nJa. Gib den Code von deiner Bestellseite weiter; die Person löst ihn in ihrem eigenen Konto ein.\n\nWas, wenn der Code nicht funktioniert?\nMeld dich so schnell wie möglich mit deiner Bestellnummer. Liegt es am Code selbst, ersetzen wir ihn oder erstatten den vollen Betrag.\n\nWie lange dauert eine Vorbestellung?\nOptionen mit „Vorbestellung“ kommen spätestens bis zu dem Zeitpunkt auf der Seite, in der Reihenfolge der Zahlungen, und du bekommst eine E-Mail.',
    },
    'pt': {
        'tiers': {
            'claude-pro': ('Plano individual, por mês', 'Quem usa o Claude todos os dias para escrever, programar ou pesquisar.', ' Precisa de mais? Veja o Claude Max e o Claude Ultra.'),
            'claude-max': ('5 vezes o uso do Pro, a cada 5 horas e por semana', 'Quem usa o Claude intensamente todos os dias e vive batendo nos limites do Pro.', ' Precisa de ainda mais? Escolha o Claude Ultra.'),
            'claude-ultra': ('10 vezes o uso semanal do Pro', 'Quem trabalha com o Claude como ferramenta principal, o dia inteiro.', ''),
        },
        'intro': '{name} para uma pessoa. Depois de pagar, veja o código na página do pedido e resgate na sua própria conta do Claude.',
        'highlights': ['Em estoque: entregue assim que você paga', 'Por mês, renovável ao fim do período', 'Pague com Alipay ou USDT, sem precisar de conta'],
        'body': '## Para quem é\n{who}{next}\n\n## O que você recebe\n- Um código do {name} pelo período escolhido\n- O código aparece só na página do seu pedido; nossos e-mails apenas avisam que ele está pronto\n\n## Antes de resgatar\nO código é resgatado na conta do Claude em que você está conectado. Confira se é a conta que quer atualizar e siga os passos da página do pedido.',
        'howto': 'Depois de pagar, clique em “Mostrar códigos” na página do pedido\nNo navegador, entre na conta do Claude que você quer atualizar\nDigite o código como mostrado na página do pedido e recarregue a página para começar a usar',
        'notes': 'Somente para contas pessoais. Cada código pode ser resgatado uma vez.\nConfira antes se está na conta certa: um código resgatado não pode ser passado para outra conta.\nClicar em “Mostrar códigos” conta como entrega; depois disso não há reembolso por desistência.\nA MacYun é uma loja independente, não um canal de venda oficial da Anthropic.',
        'faq': 'Posso comprar para outra pessoa?\nPode. Passe o código da página do pedido para ela resgatar na própria conta.\n\nE se o código não funcionar?\nFale com a gente o quanto antes, com o número do pedido. Se o problema for do código, trocamos ou devolvemos o valor integral.\n\nQuanto tempo leva uma reserva?\nAs opções marcadas como “Reserva” são entregues no máximo até o prazo mostrado na página, por ordem de pagamento, e avisamos você por e-mail.',
    },
    'ru': {
        'tiers': {
            'claude-pro': ('Личная подписка, помесячно', 'Тем, кто каждый день пользуется Claude для текстов, кода или поиска информации.', ' Не хватает лимитов? Посмотрите Claude Max и Claude Ultra.'),
            'claude-max': ('В 5 раз больше лимитов Pro — за 5 часов и за неделю', 'Тем, кто много работает с Claude каждый день и часто упирается в лимиты Pro.', ' Нужно ещё больше? Выберите Claude Ultra.'),
            'claude-ultra': ('В 10 раз больше недельного лимита Pro', 'Тем, для кого Claude — основной рабочий инструмент на весь день.', ''),
        },
        'intro': '{name} для одного человека. После оплаты откройте код на странице заказа и активируйте его в своём аккаунте Claude.',
        'highlights': ['В наличии — выдача сразу после оплаты', 'На месяц, по окончании можно продлить', 'Оплата через Alipay или USDT, без регистрации'],
        'body': '## Кому подойдёт\n{who}{next}\n\n## Что вы получите\n- Один код {name} на выбранный срок\n- Код показывается только на странице заказа; в письмах — лишь уведомление, что он готов\n\n## Перед активацией\nКод активируется в том аккаунте Claude, в который вы вошли. Убедитесь, что это нужный аккаунт, и следуйте шагам на странице заказа.',
        'howto': 'После оплаты нажмите «Показать коды» на странице заказа\nВойдите в браузере в аккаунт Claude, который хотите подключить\nВведите код, как указано на странице заказа, и обновите страницу — можно пользоваться',
        'notes': 'Только для личных аккаунтов. Каждый код можно активировать один раз.\nСначала проверьте, что вы вошли в нужный аккаунт: активированный код нельзя перенести в другой.\nНажатие «Показать коды» считается выдачей; после этого деньги не возвращаются, если вы передумали.\nMacYun — независимый продавец, а не официальный канал продаж Anthropic.',
        'faq': 'Можно купить в подарок?\nДа. Передайте код со страницы заказа — получатель активирует его в своём аккаунте.\n\nЧто, если код не работает?\nНапишите нам как можно скорее и укажите номер заказа. Если дело в самом коде, мы заменим его или вернём всю сумму.\n\nСколько ждать предзаказ?\nВарианты с пометкой «Предзаказ» выдаются не позже срока, указанного на странице, в порядке оплаты, и мы сообщаем вам по почте.',
    },
}
# Since 2026-10 Claude's plans are Pro, Max (the former Max 5x) and Ultra (the former Max 20x). Create the products at
# /cards/claude-pro/, /cards/claude-max/ and /cards/claude-ultra/; products made earlier at the old addresses get the
# same drafts.
NAMES = {'claude-pro': 'Claude Pro', 'claude-max': 'Claude Max', 'claude-ultra': 'Claude Ultra'}
ALIASES = {'claude-max-5x': 'claude-max', 'claude-max-20x': 'claude-ultra'}


def _claude():
    out = {}
    for slug, name in NAMES.items():
        out[slug] = {}
        for lang, c in CLAUDE.items():
            region, who, nxt = c['tiers'][slug]
            region_lc = region[:1].lower() + region[1:] if lang in ('en', 'es', 'fr', 'pt') else region
            f = dict(name=name, region=region, region_lc=region_lc, who=who, next=nxt)
            hl = c['highlights']
            out[slug][lang] = {'name': name, 'region': region, 'intro': c['intro'].format(**f), 'highlights': '\n'.join(hl[:4]),
                               'body': c['body'].format(**f), 'howto': c['howto'], 'notes': c['notes'], 'faq': c['faq']}
    return out


def drafts():
    """{slug: {lang: {field: text}}}"""
    out = _claude()
    for new, old in ALIASES.items():
        out[new] = out[old]
    return out


def apply(db, overwrite=False):
    """Fills in the drafts for products with these addresses. Returns [(slug, lang, fields written)]."""
    from sqlalchemy import select
    from . import shoptext
    from .models import CardProduct, CardProductText, now
    done = []
    for slug, by_lang in drafts().items():
        p = db.execute(select(CardProduct).where(CardProduct.slug == slug)).scalar_one_or_none()
        if p is None:
            continue
        have = shoptext.by_lang(p)
        for lang, fields in by_lang.items():
            t = have.get(lang)
            if t is None:
                t = CardProductText(lang=lang)
                p.texts.append(t)
            wrote = [k for k, v in fields.items() if overwrite or not (getattr(t, k) or '').strip()]
            for k in wrote:
                setattr(t, k, fields[k])
            if wrote:
                done.append((slug, lang, wrote))
        by = shoptext.by_lang(p)
        zh, en = by.get('zh-CN'), by.get('en')
        if zh is not None and zh.name:
            p.name, p.region, p.intro, p.howto = zh.name, zh.region, zh.intro, zh.howto
        if en is not None and en.name:
            p.name_en, p.region_en, p.intro_en, p.howto_en = en.name, en.region, en.intro, en.howto
        p.updated_at = now()
    return done
