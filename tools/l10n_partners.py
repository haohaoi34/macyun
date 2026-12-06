# The partner programme page (/partners/, 2026-12) and the "代理合作" link in the site navigation, in ten languages.
# Run after build.py has numbered the Chinese text, after l10n_review.py and l10n_shop.py:
#   python3 build.py && python3 l10n_review.py && python3 l10n_shop.py && python3 l10n_partners.py && python3 build.py
# Terms follow the rest of the site: the credit line (欠费额度) is 信用額度 / credit line / 後払い枠 / 후불 한도 /
# línea de crédito / découvert autorisé / Kreditrahmen / limite de crédito / кредитный лимит; the account tabs are
# called the way the account page and the API docs call them.
import os
import l10n_apply
from l10n_review import _read

HEAD = 'partner programme page (2026-12)'
LANGS = ['zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru']
ORDER = ['zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru']


def t(*texts):
    return dict(zip(ORDER, texts))


# Numbered text of the page template (tools/sitepkg/marketing.py partners) and the navigation, by its Chinese source.
SEG = {
    '代理合作': t('代理合作', 'Partners', 'パートナー', '파트너', 'Socios', 'Partenaires', 'Partner', 'Parceiros', 'Партнёрам'),
    '网页或 API 批量开通': t(
        '網頁或 API 批次開通', 'Bulk ordering on the web or by API', 'Web・APIでまとめて開通', '웹이나 API로 대량 개통',
        'Altas en bloque por web o API', 'Commandes groupées sur le site ou par API', 'Mengenbestellung per Web oder API',
        'Ativação em lote pelo site ou pela API', 'Массовый запуск через сайт или API'),
    '申请合作': t('申請合作', 'Become a Partner', 'パートナーに申し込む', '파트너 신청', 'Hazte socio', 'Devenir partenaire',
              'Partner werden', 'Seja parceiro', 'Стать партнёром'),
    '适合云服务商、IDC、开发团队和技术服务商。网页或 API 批量开通，余额统一结算，长期合作享专属折扣。': t(
        '適合雲端服務商、IDC 業者、開發團隊和資訊服務商。用網頁或 API 批次開通，餘額統一結算，長期合作享專屬折扣。',
        'For cloud providers, data centers, dev teams and IT service firms. Order in bulk on the web or by API, pay from one balance, and get a discount of your own as a long-term partner.',
        'クラウド事業者、データセンター、開発チーム、ITサービス企業向け。WebやAPIでまとめて開通し、残高で一括精算。継続的なお取引には専用の割引をご用意します。',
        '클라우드 사업자, IDC, 개발팀, IT 서비스 기업을 위한 프로그램입니다. 웹이나 API로 대량 개통하고 잔액으로 한 번에 정산하며, 장기 파트너에게는 전용 할인을 드립니다.',
        'Para proveedores cloud, centros de datos, equipos de desarrollo y empresas de servicios TI. Altas en bloque por web o API, pago desde un único saldo y un descuento propio para socios a largo plazo.',
        'Pour les fournisseurs cloud, les data centers, les équipes de développement et les prestataires informatiques. Commandes groupées sur le site ou par API, paiement depuis un seul solde, et une remise dédiée pour les partenaires de long terme.',
        'Für Cloud-Anbieter, Rechenzentren, Entwicklerteams und IT-Dienstleister. Bestell in großen Mengen per Web oder API, zahl alles aus einem Guthaben und erhalte als langfristiger Partner einen eigenen Rabatt.',
        'Para provedores de nuvem, data centers, equipes de desenvolvimento e empresas de TI. Ative em lote pelo site ou pela API, pague tudo com um só saldo e tenha um desconto exclusivo como parceiro de longo prazo.',
        'Для облачных провайдеров, дата-центров, команд разработчиков и IT-компаний. Массовый запуск через сайт или API, оплата с единого баланса и персональная скидка для постоянных партнёров.'),
    '阅读 API 文档': t('閱讀 API 文件', 'Read the API Docs', 'APIドキュメントを読む', 'API 문서 보기', 'Ver la documentación de la API',
                   'Lire la documentation de l’API', 'API-Dokumentation lesen', 'Ler a documentação da API', 'Документация API'),
    '申请免费，审核通过后再充值使用。': t(
        '申請免費，審核通過後再儲值使用。', 'Applying is free. Top up only after you’re approved.',
        'お申し込みは無料です。承認後にチャージしてご利用いただけます。', '신청은 무료이며, 승인 후에 충전해 이용하시면 됩니다.',
        'Solicitarlo es gratis. Solo recargas saldo cuando te aprobemos.', 'La demande est gratuite. Vous ne rechargez qu’une fois accepté.',
        'Der Antrag ist kostenlos. Aufladen musst du erst nach der Freigabe.', 'A solicitação é gratuita. Você só adiciona saldo depois da aprovação.',
        'Заявка бесплатна. Пополнять баланс нужно только после одобрения.'),
    '适合这些合作伙伴。': t('適合這些合作夥伴。', 'Built for partners like these.', 'こんなパートナーに。', '이런 파트너에게 맞습니다.',
                     'Pensado para socios como estos.', 'Pensé pour ces partenaires.', 'Für Partner wie diese.',
                     'Feito para parceiros como estes.', 'Кому это подходит.'),
    '云服务商与 IDC': t('雲端服務商與 IDC 業者', 'Cloud providers and data centers', 'クラウド事業者・データセンター', '클라우드 사업자와 IDC',
                    'Proveedores cloud y centros de datos', 'Fournisseurs cloud et data centers', 'Cloud-Anbieter und Rechenzentren',
                    'Provedores de nuvem e data centers', 'Облачные провайдеры и дата-центры'),
    '把 Mac mini 和 Mac Studio 加进你的产品线。用 API 自动开通和续费，接进你自己的系统。': t(
        '把 Mac mini 和 Mac Studio 加進你的產品線。用 API 自動開通和續約，串接你自己的系統。',
        'Add Mac mini and Mac Studio to your lineup. Set up and renew machines automatically through the API, wired into your own systems.',
        'Mac mini と Mac Studio を自社のラインナップに。APIで開通と更新を自動化し、自社のシステムに組み込めます。',
        'Mac mini와 Mac Studio를 상품 라인업에 추가하세요. API로 개통과 연장을 자동화해 자체 시스템에 연동할 수 있습니다.',
        'Añade Mac mini y Mac Studio a tu catálogo. Da de alta y renueva automáticamente con la API, integrada en tus propios sistemas.',
        'Ajoutez Mac mini et Mac Studio à votre catalogue. Mise en service et renouvellement automatiques via l’API, branchée sur vos propres systèmes.',
        'Nimm Mac mini und Mac Studio in dein Sortiment auf. Bereitstellung und Verlängerung laufen automatisch über die API – direkt aus deinen eigenen Systemen.',
        'Inclua Mac mini e Mac Studio no seu portfólio. Ative e renove automaticamente pela API, integrada aos seus próprios sistemas.',
        'Добавьте Mac mini и Mac Studio в свою линейку. Запуск и продление идут автоматически через API, прямо из ваших систем.'),
    '开发团队与工作室': t('開發團隊與工作室', 'Dev teams and studios', '開発チーム・スタジオ', '개발팀과 스튜디오', 'Equipos de desarrollo y estudios',
                    'Équipes de développement et studios', 'Entwicklerteams und Studios', 'Equipes de desenvolvimento e estúdios',
                    'Команды разработчиков и студии'),
    '给团队成员和项目批量开机器。统一用余额付款，订单和账单都在一个账户里。': t(
        '為團隊成員和專案批次開機器。統一用餘額付款，訂單和帳單都在同一個帳號裡。',
        'Spin up machines for your people and projects in one go. Everything is paid from one balance, with every order and bill in one account.',
        'メンバーやプロジェクトごとのマシンをまとめて開通。支払いは残高に一本化され、注文も請求も1つのアカウントで管理できます。',
        '팀원과 프로젝트에 필요한 기기를 한 번에 개통하세요. 결제는 잔액 하나로, 주문과 청구 내역은 한 계정에서 관리합니다.',
        'Pon en marcha máquinas para tu equipo y tus proyectos de una vez. Todo se paga desde un solo saldo, con pedidos y facturas en una misma cuenta.',
        'Lancez en une fois des machines pour votre équipe et vos projets. Tout se règle depuis un seul solde, avec commandes et factures dans un même compte.',
        'Starte Geräte für Teammitglieder und Projekte in einem Rutsch. Bezahlt wird alles aus einem Guthaben, Bestellungen und Rechnungen liegen in einem Konto.',
        'Ative máquinas para a equipe e os projetos de uma vez. Tudo é pago com um só saldo, com pedidos e cobranças na mesma conta.',
        'Запускайте машины для сотрудников и проектов разом. Всё оплачивается с одного баланса, заказы и счета — в одном аккаунте.'),
    '技术服务商': t('資訊服務商', 'IT service providers', 'ITサービス企業', 'IT 서비스 기업', 'Empresas de servicios TI', 'Prestataires informatiques',
               'IT-Dienstleister', 'Empresas de serviços de TI', 'Сервисные IT-компании'),
    '替客户开通和管理 Mac 云机。客户不再续租时，重置机器就能交给下一位客户。': t(
        '替客戶開通和管理 Mac 雲端主機。客戶不再續租時，重置機器就能交給下一位客戶。',
        'Set up and manage cloud Macs for your clients. When one stops renewing, reset the machine and hand it to the next.',
        'お客様に代わってクラウドMacを開通・管理。更新されなくなったマシンは、リセットすれば次のお客様に引き渡せます。',
        '고객을 대신해 클라우드 Mac을 개통하고 관리하세요. 고객이 연장하지 않으면 기기를 초기화해 다음 고객에게 넘길 수 있습니다.',
        'Da de alta y gestiona Mac en la nube para tus clientes. Cuando uno deja de renovar, restablece la máquina y pásasela al siguiente.',
        'Mettez en service et gérez des Mac dans le cloud pour vos clients. Quand l’un ne renouvelle pas, réinitialisez la machine et confiez-la au suivant.',
        'Richte Cloud-Macs für deine Kunden ein und verwalte sie. Verlängert ein Kunde nicht, setzt du das Gerät zurück und gibst es an den nächsten weiter.',
        'Ative e gerencie Macs na nuvem para seus clientes. Quando um deixa de renovar, redefina a máquina e passe para o próximo.',
        'Подключайте и обслуживайте облачные Mac для своих клиентов. Если клиент не продлевает аренду, сбросьте машину и передайте её следующему.'),
    '合作伙伴能得到什么。': t('合作夥伴能得到什麼。', 'What partners get.', 'パートナーの特典。', '파트너 혜택.', 'Lo que obtienen los socios.',
                      'Ce que vous obtenez en tant que partenaire.', 'Was Partner bekommen.', 'O que os parceiros recebem.',
                      'Что получают партнёры.'),
    '专属折扣。': t('專屬折扣。', 'A discount of your own.', '専用の割引。', '전용 할인.', 'Un descuento propio.', 'Une remise dédiée.',
               'Ein eigener Rabatt.', 'Um desconto só seu.', 'Персональная скидка.'),
    '按合作量给你的账户单独设置折扣。机器月租和 AI 订阅分开计算，网页和 API 下单都自动生效。': t(
        '依合作量為你的帳號單獨設定折扣。機器月租和 AI 訂閱分開計算，網頁和 API 下單都會自動套用。',
        'We set a discount on your account based on your volume. Machine rent and AI subscriptions are discounted separately, and it applies automatically to web and API orders.',
        'お取引量に応じて、アカウントごとに割引を設定します。マシンの月額料金とAIサブスクリプションは別々に計算され、WebでもAPIでも注文時に自動で適用されます。',
        '거래량에 따라 계정별로 할인을 설정해 드립니다. 기기 월 요금과 AI 구독은 따로 계산되며, 웹과 API 주문 모두에 자동 적용됩니다.',
        'Fijamos un descuento para tu cuenta según tu volumen. El alquiler de las máquinas y las suscripciones de IA se descuentan por separado, y se aplica solo en los pedidos web y por API.',
        'Nous fixons une remise sur votre compte selon votre volume. La location des machines et les abonnements IA sont remisés séparément, et la remise s’applique automatiquement aux commandes sur le site comme par API.',
        'Wir legen für dein Konto einen Rabatt nach deinem Volumen fest. Miete und KI-Abos werden getrennt rabattiert, und der Rabatt gilt automatisch für Bestellungen im Web und per API.',
        'Definimos um desconto para a sua conta de acordo com o volume. Aluguel das máquinas e assinaturas de IA têm descontos separados, aplicados automaticamente nos pedidos pelo site e pela API.',
        'Мы настраиваем скидку для вашего аккаунта в зависимости от объёма. На аренду машин и на подписки на ИИ она считается отдельно и автоматически применяется к заказам на сайте и через API.'),
    '先开机，后付款。': t('先開機，後付款。', 'Start now, pay later.', '先に開通、支払いは後で。', '먼저 개통, 결제는 나중에.', 'Arranca ya, paga después.',
                    'Démarrez d’abord, payez ensuite.', 'Erst starten, später zahlen.', 'Ative agora, pague depois.',
                    'Сначала запуск, потом оплата.'),
    '下单和续费从账户余额扣款。长期合作可以开通欠费额度，余额不够也能先开通，在期限内补齐即可。': t(
        '下單和續約從帳號餘額扣款。長期合作可以開通信用額度，餘額不夠也能先開通，在期限內補齊即可。',
        'Orders and renewals are paid from your account balance. Long-term partners can get a credit line, so machines start even when the balance runs short; you settle up by the due date.',
        '注文と更新の料金はアカウント残高から引き落とされます。継続的なお取引には後払い枠を設定でき、残高が足りなくても先に開通して、期限までに精算いただけます。',
        '주문과 연장 요금은 계정 잔액에서 차감됩니다. 장기 파트너는 후불 한도를 받을 수 있어 잔액이 부족해도 먼저 개통하고 기한 안에 정산하면 됩니다.',
        'Los pedidos y renovaciones se cobran del saldo de tu cuenta. Los socios a largo plazo pueden tener una línea de crédito: las máquinas arrancan aunque falte saldo, y lo saldas antes de la fecha límite.',
        'Les commandes et renouvellements sont prélevés sur le solde de votre compte. Les partenaires de long terme peuvent obtenir un découvert autorisé : les machines démarrent même si le solde ne suffit pas, et vous régularisez avant l’échéance.',
        'Bestellungen und Verlängerungen werden vom Guthaben abgebucht. Langfristige Partner können einen Kreditrahmen bekommen: Geräte starten auch, wenn das Guthaben knapp ist, und du gleichst bis zur Frist aus.',
        'Pedidos e renovações são debitados do saldo da conta. Parceiros de longo prazo podem ter limite de crédito: as máquinas são ativadas mesmo com saldo insuficiente, e você acerta até o prazo.',
        'Заказы и продления оплачиваются с баланса аккаунта. Постоянным партнёрам открываем кредитный лимит: машины запускаются, даже если на балансе не хватает денег, а долг гасится до указанного срока.'),
    '完整的 API。': t('完整的 API。', 'A complete API.', 'すべてをAPIで。', '완전한 API.', 'Una API completa.', 'Une API complète.',
                  'Eine vollständige API.', 'Uma API completa.', 'Полноценный API.'),
    '查询库存和价格、下单开通、续费、重启和重置，都能用 API 完成。订单和机器的状态变化，通过 Webhook 推送到你的服务器。': t(
        '查詢庫存和價格、下單開通、續約、重開機和重置，都能用 API 完成。訂單和機器的狀態變化，會透過 Webhook 推送到你的伺服器。',
        'Check stock and prices, order, renew, restart and reset, all through the API. Changes to orders and machines are pushed to your server by webhook.',
        '在庫と価格の確認、注文と開通、更新、再起動、リセットまで、すべてAPIで行えます。注文やマシンの状態の変化は、Webhookで御社のサーバーへ通知します。',
        '재고와 가격 조회, 주문과 개통, 연장, 재시동, 초기화까지 모두 API로 처리할 수 있습니다. 주문과 기기의 상태 변화는 웹훅으로 귀사 서버에 전달됩니다.',
        'Consulta stock y precios, pide, renueva, reinicia y restablece, todo por API. Los cambios de estado de pedidos y máquinas llegan a tu servidor por webhook.',
        'Stock et prix, commande, renouvellement, redémarrage et réinitialisation : tout passe par l’API. Les changements d’état des commandes et des machines arrivent sur votre serveur par webhook.',
        'Bestand und Preise abfragen, bestellen, verlängern, neu starten und zurücksetzen – alles per API. Statusänderungen von Bestellungen und Geräten kommen per Webhook auf deinen Server.',
        'Consulte estoque e preços, faça pedidos, renove, reinicie e redefina, tudo pela API. Mudanças de status de pedidos e máquinas chegam ao seu servidor por webhook.',
        'Остатки и цены, заказ, продление, перезагрузка и сброс — всё через API. Изменения статуса заказов и машин приходят на ваш сервер через вебхуки.'),
    '运维交给我们。': t('維運交給我們。', 'We run the operations.', '運用はおまかせ。', '운영은 저희가.', 'La operación, de nuestra cuenta.',
                   'L’exploitation, c’est nous.', 'Den Betrieb übernehmen wir.', 'A operação fica com a gente.', 'Обслуживание — на нас.'),
    '机器在金边机房全天在线，每台都有独享宽带和独立 IP。断电恢复、死机重启、硬件故障换机，都由我们处理。': t(
        '機器在金邊機房全天在線，每台都有獨享寬頻和獨立 IP。斷電復原、當機重開、硬體故障換機，都交給我們。',
        'Machines stay online around the clock in our Phnom Penh data center, each with its own broadband line and dedicated IP. Recovery after a power cut, a reboot after a freeze, a replacement if hardware fails: we handle it.',
        'マシンはプノンペンのデータセンターで24時間稼働し、1台ごとに専用回線と固定IPが付きます。停電からの復旧、フリーズ時の再起動、ハードウェア故障時の交換まで、こちらで対応します。',
        '기기는 프놈펜 데이터센터에서 24시간 가동되며, 기기마다 전용 회선과 고정 IP가 있습니다. 정전 후 복구, 멈춤 시 재시동, 하드웨어 고장 시 기기 교체까지 저희가 처리합니다.',
        'Las máquinas funcionan las 24 horas en nuestro centro de datos de Phnom Penh, cada una con su línea dedicada e IP propia. Recuperación tras un corte de luz, reinicio si se bloquea, sustitución si falla el hardware: lo resolvemos nosotros.',
        'Les machines tournent 24 h/24 dans notre data center de Phnom Penh, chacune avec sa ligne et son IP dédiées. Reprise après une coupure de courant, redémarrage après un blocage, remplacement en cas de panne matérielle : nous nous en chargeons.',
        'Die Geräte laufen rund um die Uhr in unserem Rechenzentrum in Phnom Penh, jedes mit eigener Leitung und dedizierter IP. Wiederanlauf nach Stromausfall, Neustart nach einem Absturz, Austauschgerät bei Hardwaredefekt: Das übernehmen wir.',
        'As máquinas ficam online 24 horas no nosso data center em Phnom Penh, cada uma com linha dedicada e IP dedicado. Retomada após queda de energia, reinício após travamento, troca do equipamento em caso de defeito: a gente resolve.',
        'Машины круглосуточно работают в нашем дата-центре в Пномпене, у каждой — свой канал и выделенный IP. Восстановление после отключения питания, перезагрузка при зависании, замена машины при поломке — всем этим занимаемся мы.'),
    '从申请到开通，四步。': t('從申請到開通，四個步驟。', 'From application to first machine in four steps.', 'お申し込みから開通まで、4ステップ。',
                      '신청부터 개통까지, 네 단계.', 'De la solicitud a la primera máquina, en cuatro pasos.',
                      'De la demande à la première machine, en quatre étapes.', 'Vom Antrag zum ersten Gerät in vier Schritten.',
                      'Da solicitação à primeira máquina, em quatro passos.', 'От заявки до первой машины — четыре шага.'),
    '注册并登录，在「我的设备」的 API 页面填写公司、用途和预计每月开通量。': t(
        '註冊並登入，在「我的設備」的 API 頁面填寫公司、用途和預計每月開通量。',
        'Sign up, sign in and fill in the form on the API tab in My Devices: your company, what you’ll use it for, and how many machines you expect each month.',
        '登録・ログイン後、「マイデバイス」のAPIタブで、会社名、利用目的、月あたりの開通見込み台数を入力します。',
        '가입 후 로그인해 ‘내 기기’의 API 탭에서 회사명, 사용 목적, 월 예상 개통 대수를 입력하세요.',
        'Regístrate, inicia sesión y rellena el formulario de la pestaña API de Mis equipos: empresa, uso previsto y cuántas máquinas esperas al mes.',
        'Inscrivez-vous, connectez-vous et remplissez le formulaire de l’onglet API de Mes appareils : société, usage prévu et nombre de machines attendu par mois.',
        'Registrier dich, melde dich an und füll im Tab „API“ unter Meine Geräte das Formular aus: Firma, Verwendungszweck und wie viele Geräte du pro Monat erwartest.',
        'Crie a conta, entre e preencha o formulário da aba API de Meus dispositivos: empresa, uso pretendido e quantas máquinas você espera por mês.',
        'Зарегистрируйтесь, войдите и заполните форму на вкладке «API» в разделе «Мои устройства»: компания, задача и сколько машин в месяц вы планируете.'),
    '审核与沟通': t('審核與溝通', 'Review and terms', '審査とご相談', '검토와 협의', 'Revisión y condiciones', 'Examen et conditions',
               'Prüfung und Konditionen', 'Análise e condições', 'Проверка и условия'),
    '我们审核后发邮件通知你，并按合作量和你确认折扣与结算方式。': t(
        '我們審核後寄信通知你，並依合作量和你確認折扣與結算方式。',
        'We review your application, email you the result, and agree your discount and payment terms based on your volume.',
        '審査のうえ結果をメールでお知らせし、お取引量に応じて割引とお支払い方法をご相談します。',
        '검토 후 결과를 이메일로 알려 드리고, 거래량에 따라 할인과 정산 방식을 협의합니다.',
        'Revisamos la solicitud, te avisamos por correo y acordamos contigo el descuento y la forma de pago según tu volumen.',
        'Nous examinons la demande, vous répondons par e-mail et convenons avec vous de la remise et des modalités de paiement selon votre volume.',
        'Wir prüfen den Antrag, melden uns per E-Mail und stimmen Rabatt und Zahlungsweise nach deinem Volumen mit dir ab.',
        'Analisamos a solicitação, avisamos por e-mail e combinamos com você o desconto e a forma de pagamento conforme o volume.',
        'Мы рассмотрим заявку, ответим по почте и согласуем с вами скидку и порядок оплаты исходя из объёма.'),
    '创建密钥并充值': t('建立金鑰並儲值', 'Create keys and top up', 'キーの発行とチャージ', '키 발급과 충전', 'Crea claves y recarga',
                   'Créez vos clés et rechargez', 'Schlüssel anlegen und aufladen', 'Crie chaves e adicione saldo', 'Ключи и пополнение'),
    '在 API 页面创建密钥，在「余额」页面充值。不接 API，也可以直接在网页下单。': t(
        '在 API 頁面建立金鑰，在「餘額」頁面儲值。不串接 API，也可以直接在網頁下單。',
        'Create keys on the API tab and top up on the Balance tab. Not using the API? Order straight from the website.',
        'APIタブでキーを発行し、「残高」タブでチャージします。APIを使わずに、Webから直接注文することもできます。',
        'API 탭에서 키를 발급하고 ‘잔액’ 탭에서 충전하세요. API를 쓰지 않아도 웹에서 바로 주문할 수 있습니다.',
        'Crea las claves en la pestaña API y recarga en la pestaña Saldo. ¿Sin API? También puedes pedir directamente en la web.',
        'Créez vos clés dans l’onglet API et rechargez dans l’onglet Solde. Sans API, vous pouvez aussi commander directement sur le site.',
        'Leg im Tab „API“ Schlüssel an und lade im Tab „Guthaben“ auf. Ohne API kannst du auch direkt auf der Website bestellen.',
        'Crie as chaves na aba API e adicione saldo na aba Saldo. Sem API, também dá para pedir direto pelo site.',
        'Создайте ключи на вкладке «API» и пополните баланс на вкладке «Баланс». Без API можно заказывать прямо на сайте.'),
    '开始开通': t('開始開通', 'Start provisioning', '開通スタート', '개통 시작', 'Empieza a dar de alta', 'Lancez vos machines', 'Loslegen',
              'Comece a ativar', 'Запуск машин'),
    '有现货的机器下单后立即开通，连接信息在订单页和 API 里都能取到。': t(
        '有現貨的機器下單後立即開通，連線資訊在訂單頁和 API 裡都拿得到。',
        'Machines in stock are set up as soon as you order. Connection details are on the order page and in the API.',
        '在庫のあるマシンは注文後すぐに開通し、接続情報は注文ページとAPIの両方で取得できます。',
        '재고가 있는 기기는 주문 즉시 개통되며, 접속 정보는 주문 페이지와 API에서 모두 확인할 수 있습니다.',
        'Las máquinas en stock se activan en cuanto haces el pedido. Los datos de conexión están en la página del pedido y en la API.',
        'Les machines en stock sont mises en service dès la commande. Les informations de connexion figurent sur la page de la commande et dans l’API.',
        'Geräte, die vorrätig sind, laufen direkt nach der Bestellung. Die Zugangsdaten findest du auf der Bestellseite und in der API.',
        'Máquinas em estoque são ativadas assim que o pedido é feito. Os dados de conexão ficam na página do pedido e na API.',
        'Машины в наличии запускаются сразу после заказа. Данные для подключения есть на странице заказа и в API.'),
    '不会写程序，也能做代理吗？': t(
        '不會寫程式，也能做代理嗎？', 'Can I be a partner without writing code?', 'プログラミングができなくてもパートナーになれますか？',
        '개발을 못 해도 파트너가 될 수 있나요?', '¿Puedo ser socio sin saber programar?', 'Peut-on devenir partenaire sans savoir coder ?',
        'Kann ich Partner werden, ohne zu programmieren?', 'Posso ser parceiro sem saber programar?', 'Можно ли стать партнёром без программирования?'),
    '可以。网页上同样能下单和续费，专属折扣在网页下单时也自动生效。所有机器都在「我的设备」里统一管理。': t(
        '可以。網頁上一樣能下單和續約，專屬折扣在網頁下單時也會自動套用。所有機器都在「我的設備」裡統一管理。',
        'Yes. You can order and renew on the website too, and your discount applies there automatically. All your machines are managed in one place, under My Devices.',
        'はい。Webからも注文と更新ができ、専用割引もWebでの注文に自動で適用されます。すべてのマシンは「マイデバイス」でまとめて管理できます。',
        '네. 웹에서도 주문과 연장을 할 수 있고, 전용 할인도 웹 주문에 자동 적용됩니다. 모든 기기는 ‘내 기기’에서 한곳에 관리합니다.',
        'Sí. En la web también puedes pedir y renovar, y tu descuento se aplica solo. Todas tus máquinas se gestionan en un mismo sitio, en Mis equipos.',
        'Oui. Vous pouvez aussi commander et renouveler sur le site, et votre remise s’y applique automatiquement. Toutes vos machines se gèrent au même endroit, dans Mes appareils.',
        'Ja. Bestellen und verlängern geht auch auf der Website, und dein Rabatt gilt dort automatisch. Alle Geräte verwaltest du an einem Ort, unter Meine Geräte.',
        'Sim. Pelo site também dá para fazer pedidos e renovar, e o seu desconto é aplicado automaticamente. Todas as máquinas ficam num só lugar, em Meus dispositivos.',
        'Да. На сайте тоже можно заказывать и продлевать, и ваша скидка применяется автоматически. Все машины собраны в одном месте — в разделе «Мои устройства».'),
    '欠费额度怎么开通？': t('信用額度怎麼開通？', 'How do I get a credit line?', '後払い枠はどうすれば使えますか？', '후불 한도는 어떻게 받나요?',
                     '¿Cómo consigo una línea de crédito?', 'Comment obtenir un découvert autorisé ?', 'Wie bekomme ich einen Kreditrahmen?',
                     'Como consigo um limite de crédito?', 'Как получить кредитный лимит?'),
    '合作一段时间后联系我们申请。开通后，余额可以扣到负数，最低到负的额度。欠费要在账户页显示的期限内补齐；逾期后暂停新的下单和续费，正在使用的机器不受影响。': t(
        '合作一段時間後聯絡我們申請。開通後，餘額可以扣到負數，最低到負的額度。欠款要在帳號頁顯示的期限內補齊；逾期後會暫停新的下單和續約，正在使用的機器不受影響。',
        'Ask us once we’ve worked together for a while. With a credit line, your balance can go below zero, down to minus the limit. Pay off what you owe by the date shown in your account; after that, new orders and renewals are paused, but machines in use keep running.',
        'しばらくお取引いただいた後、お問い合わせください。後払い枠があると、枠の範囲内で残高がマイナスになっても注文できます。マイナス分はアカウントページに表示される期限までに精算してください。期限を過ぎると新規注文と更新は停止されますが、ご利用中のマシンには影響しません。',
        '일정 기간 거래한 뒤 문의해 주세요. 후불 한도가 생기면 한도 안에서 잔액이 마이너스가 되어도 주문할 수 있습니다. 미납 금액은 계정 페이지에 표시된 기한까지 정산해야 하며, 기한이 지나면 새 주문과 연장이 중지됩니다. 사용 중인 기기에는 영향이 없습니다.',
        'Pídenosla cuando llevemos un tiempo trabajando juntos. Con línea de crédito, el saldo puede quedar en negativo, hasta el límite. La deuda se salda antes de la fecha que aparece en tu cuenta; pasado ese plazo se pausan los pedidos y renovaciones nuevos, pero las máquinas en uso siguen funcionando.',
        'Demandez-le après quelque temps de collaboration. Avec un découvert autorisé, le solde peut passer sous zéro, jusqu’à moins le montant du découvert. Le montant dû se règle avant la date indiquée dans votre compte ; passé ce délai, les nouvelles commandes et les renouvellements sont suspendus, mais les machines en service continuent de tourner.',
        'Frag uns, wenn wir eine Weile zusammengearbeitet haben. Mit Kreditrahmen kann dein Guthaben ins Minus gehen, bis zur Höhe des Rahmens. Den offenen Betrag gleichst du bis zu dem Datum aus, das dein Konto anzeigt; danach sind neue Bestellungen und Verlängerungen gesperrt, laufende Geräte bleiben aber in Betrieb.',
        'Peça depois de um tempo de parceria. Com limite de crédito, o saldo pode ficar negativo, até o valor do limite. O valor devido precisa ser quitado até a data mostrada na sua conta; depois disso, novos pedidos e renovações ficam suspensos, mas as máquinas em uso continuam funcionando.',
        'Обратитесь к нам, когда мы поработаем вместе какое-то время. С кредитным лимитом баланс может уходить в минус — до суммы лимита. Задолженность нужно погасить до даты, указанной в аккаунте; после неё новые заказы и продления приостанавливаются, но работающие машины не отключаются.'),
    '专属折扣能和折扣码一起用吗？': t(
        '專屬折扣能和折扣碼一起用嗎？', 'Can I combine my discount with a discount code?', '専用割引と割引コードは併用できますか？',
        '전용 할인과 할인 코드를 같이 쓸 수 있나요?', '¿Puedo combinar mi descuento con un código de descuento?',
        'Ma remise se cumule-t-elle avec un code promo ?', 'Lässt sich mein Rabatt mit einem Rabattcode kombinieren?',
        'Posso juntar meu desconto com um cupom de desconto?', 'Суммируется ли скидка с промокодом?'),
    '不叠加。下单时系统比较两者，按优惠更多的那个计算。': t(
        '不會疊加。下單時系統會比較兩者，以優惠較多的那個計算。', 'No. At checkout we compare the two and apply whichever saves you more.',
        '併用はできません。注文時に両方を比べ、割引額の大きいほうを適用します。', '중복 적용되지 않습니다. 주문할 때 둘을 비교해 할인이 더 큰 쪽을 적용합니다.',
        'No se suman. Al hacer el pedido comparamos los dos y aplicamos el que más te ahorre.',
        'Non. À la commande, nous comparons les deux et appliquons celui qui vous fait économiser le plus.',
        'Nein. Bei der Bestellung vergleichen wir beide und nehmen den, der dir mehr spart.',
        'Não. No pedido, comparamos os dois e aplicamos o que der mais desconto.',
        'Нет. При заказе мы сравниваем оба варианта и применяем тот, что выгоднее.'),
    '商店里的会员和礼品卡也能批量买吗？': t(
        '商店裡的會員和禮品卡也能大量購買嗎？', 'Can I buy plans and gift cards from the shop in bulk?',
        'ストアのプランやギフトカードもまとめて購入できますか？', '스토어의 구독과 기프트 카드도 대량으로 구매할 수 있나요?',
        '¿Puedo comprar planes y tarjetas regalo de la tienda en cantidad?', 'Peut-on acheter en nombre les abonnements et cartes cadeaux de la boutique ?',
        'Kann ich Abos und Geschenkkarten aus dem Shop in größeren Mengen kaufen?', 'Posso comprar planos e gift cards da loja em quantidade?',
        'Можно ли покупать подписки и подарочные карты в магазине оптом?'),
    '可以用账户余额直接购买，付款后按商品页写明的时间发货。商店商品不能用欠费额度，也不参与账户的专属折扣。': t(
        '可以用帳號餘額直接購買，付款後依商品頁寫明的時間出貨。商店商品不能使用信用額度，也不適用帳號的專屬折扣。',
        'Yes, paying straight from your account balance; items are delivered within the time stated on each product page. Shop items can’t use the credit line and aren’t covered by your account discount.',
        'アカウント残高で直接購入でき、お支払い後は各商品ページに記載の期間内にお届けします。ストアの商品には後払い枠と専用割引は使えません。',
        '계정 잔액으로 바로 구매할 수 있으며, 결제 후 각 상품 페이지에 적힌 기간 안에 발송됩니다. 스토어 상품에는 후불 한도와 전용 할인이 적용되지 않습니다.',
        'Sí, pagando directamente con el saldo de tu cuenta; la entrega se hace en el plazo indicado en cada producto. Los artículos de la tienda no pueden usar la línea de crédito ni tienen tu descuento de cuenta.',
        'Oui, en payant directement avec le solde de votre compte ; la livraison se fait dans le délai indiqué sur chaque fiche produit. Les articles de la boutique ne peuvent pas utiliser le découvert autorisé et ne bénéficient pas de votre remise.',
        'Ja, direkt mit deinem Guthaben; geliefert wird innerhalb der Frist auf der jeweiligen Produktseite. Für Shop-Artikel gelten weder Kreditrahmen noch dein Kontorabatt.',
        'Sim, pagando direto com o saldo da conta; a entrega segue o prazo informado em cada produto. Itens da loja não podem usar o limite de crédito nem recebem o desconto da sua conta.',
        'Да, оплачивая прямо с баланса аккаунта; выдача — в срок, указанный на странице товара. На товары магазина не распространяются кредитный лимит и персональная скидка.'),
    '机器出了问题，谁来处理？': t(
        '機器出了問題，誰來處理？', 'Who deals with machine problems?', 'マシンに問題が起きたら、誰が対応しますか？',
        '기기에 문제가 생기면 누가 처리하나요?', '¿Quién se ocupa si una máquina falla?', 'Qui s’occupe d’une machine en panne ?',
        'Wer kümmert sich, wenn ein Gerät Probleme macht?', 'Quem resolve quando uma máquina dá problema?', 'Кто решает проблемы с машинами?'),
    '硬件、电源和网络都由我们负责。在「我的设备」里对应的机器下提交工单，我们按顺序处理；也可以用 API 直接重启或重置机器。': t(
        '硬體、電源和網路都由我們負責。在「我的設備」裡對應的機器底下提交工單，我們會依序處理；也可以用 API 直接重開機或重置機器。',
        'Hardware, power and network are on us. Open a ticket from the machine in question under My Devices and we work through tickets in order; you can also restart or reset a machine directly through the API.',
        'ハードウェア、電源、ネットワークは私たちが責任を持ちます。「マイデバイス」の該当マシンからチケットを送っていただければ受付順に対応します。APIから直接、再起動やリセットもできます。',
        '하드웨어, 전원, 네트워크는 저희가 책임집니다. ‘내 기기’의 해당 기기에서 티켓을 접수하시면 순서대로 처리하며, API로 기기를 바로 재시동하거나 초기화할 수도 있습니다.',
        'El hardware, la electricidad y la red son cosa nuestra. Abre una incidencia desde la máquina correspondiente en Mis equipos y la atenderemos por orden de llegada; también puedes reiniciar o restablecer la máquina directamente por API.',
        'Matériel, alimentation et réseau sont à notre charge. Ouvrez un ticket depuis la machine concernée dans Mes appareils : nous traitons les tickets dans l’ordre d’arrivée. Vous pouvez aussi redémarrer ou réinitialiser la machine directement par l’API.',
        'Hardware, Strom und Netzwerk sind unsere Sache. Erstelle unter Meine Geräte beim betreffenden Gerät ein Ticket, wir bearbeiten Tickets der Reihe nach; neu starten oder zurücksetzen kannst du das Gerät auch direkt per API.',
        'Hardware, energia e rede ficam por nossa conta. Abra um chamado na máquina correspondente, em Meus dispositivos, e atendemos por ordem de chegada; também dá para reiniciar ou redefinir a máquina direto pela API.',
        'За оборудование, питание и сеть отвечаем мы. Создайте обращение у нужной машины в разделе «Мои устройства» — мы отвечаем в порядке поступления. Перезагрузить или сбросить машину можно и напрямую через API.'),
    '想先聊聊？': t('想先聊聊？', 'Want to talk first?', 'まずはご相談から。', '먼저 상담하고 싶으신가요?', '¿Prefieres hablarlo antes?',
               'Envie d’en parler d’abord ?', 'Lieber erst reden?', 'Quer conversar antes?', 'Хотите сначала обсудить?'),
    '合作方式、报价和批量开通，直接找我们。': t(
        '合作方式、報價和批次開通，直接找我們。', 'Ask us about partnership terms, pricing and bulk orders.',
        '提携の条件、お見積もり、まとめての開通について、お気軽にご相談ください。', '제휴 방식, 견적, 대량 개통은 바로 문의해 주세요.',
        'Escríbenos sobre condiciones, precios y pedidos en bloque.', 'Écrivez-nous pour les conditions, les tarifs et les commandes groupées.',
        'Schreib uns zu Konditionen, Preisen und Mengenbestellungen.', 'Fale com a gente sobre condições, preços e pedidos em lote.',
        'Пишите нам об условиях, ценах и массовых заказах.'),
    '适合附上公司资料和需求清单。': t(
        '適合附上公司資料和需求清單。', 'Best when you want to send company details and a list of what you need.',
        '会社概要やご要望の一覧を添付したいときに。', '회사 소개와 요구 사항 목록을 첨부할 때 적합합니다.',
        'Para enviarnos los datos de tu empresa y una lista de lo que necesitas.',
        'Pour nous envoyer la présentation de votre société et la liste de vos besoins.',
        'Wenn du Firmenunterlagen und eine Bedarfsliste mitschicken möchtest.', 'Para enviar os dados da empresa e a lista do que você precisa.',
        'Удобно, если нужно приложить сведения о компании и список требований.'),
    '一起把 Mac 云机做起来。': t(
        '一起把 Mac 雲端主機做起來。', 'Let’s grow with cloud Macs together.', 'クラウドMacを、一緒に広げましょう。',
        '클라우드 Mac, 함께 키워 나가겠습니다.', 'Hagamos crecer juntos los Mac en la nube.', 'Développons ensemble les Mac dans le cloud.',
        'Lass uns gemeinsam mit Cloud-Macs wachsen.', 'Vamos crescer juntos com Macs na nuvem.', 'Давайте развивать облачные Mac вместе.'),
    '专属折扣与欠费额度按合作情况单独设置，以账户页显示为准。': t(
        '專屬折扣與信用額度依合作情況個別設定，以帳號頁顯示為準。',
        'Partner discounts and credit lines are set case by case; what your account page shows applies.',
        '専用割引と後払い枠はお取引の状況に応じて個別に設定し、アカウントページの表示が適用されます。',
        '전용 할인과 후불 한도는 거래 상황에 따라 개별 설정되며, 계정 페이지에 표시된 내용이 적용됩니다.',
        'Los descuentos y las líneas de crédito se fijan caso por caso; vale lo que muestre tu cuenta.',
        'Remises et découverts autorisés sont fixés au cas par cas ; ce qu’affiche votre compte fait foi.',
        'Rabatte und Kreditrahmen werden einzeln festgelegt; maßgeblich ist, was dein Konto anzeigt.',
        'Descontos e limites de crédito são definidos caso a caso; vale o que aparece na sua conta.',
        'Скидки и кредитные лимиты устанавливаются индивидуально; действует то, что указано в аккаунте.'),
}

HEADLINE = {'zh-CN': '把 Mac 云机<br>加进你的生意', **t(
    '把 Mac 雲端主機<br>加進你的生意', 'Add cloud Macs to your lineup.', 'クラウドMacを、あなたのビジネスに。',
    '클라우드 Mac을 비즈니스에 더하세요.', 'Suma Mac en la nube a tu negocio.', 'Ajoutez des Mac dans le cloud à votre offre.',
    'Bring Cloud-Macs in dein Angebot.', 'Leve Macs na nuvem para o seu negócio.', 'Облачные Mac — в ваш бизнес.')}

# The black band under the hero: the first sentence in grey, the second (<hi>) in white.
STMT = {
    'zh-CN': '你专心服务客户。<hi>机器、机房和运维，交给我们。</hi>',
    'zh-TW': '你專心服務客戶。<hi>機器、機房和維運，交給我們。</hi>',
    'en': 'You focus on your customers. <hi>The machines, the data center and the upkeep are on us.</hi>',
    'ja': 'お客様のことに、集中してください。<hi>マシンもデータセンターも運用も、私たちにおまかせください。</hi>',
    'ko': '고객에게만 집중하세요. <hi>기기, 데이터센터, 운영은 저희가 맡겠습니다.</hi>',
    'es': 'Tú céntrate en tus clientes. <hi>Las máquinas, el centro de datos y el mantenimiento, de nuestra cuenta.</hi>',
    'fr': 'Concentrez-vous sur vos clients. <hi>Les machines, le data center et l’exploitation, c’est notre affaire.</hi>',
    'de': 'Du kümmerst dich um deine Kunden. <hi>Geräte, Rechenzentrum und Betrieb übernehmen wir.</hi>',
    'pt': 'Você cuida dos seus clientes. <hi>As máquinas, o data center e a operação ficam com a gente.</hi>',
    'ru': 'Вы занимаетесь клиентами. <hi>Машины, дата-центр и обслуживание — на нас.</hi>',
}

# The page's search title and description.
META = {
    'zh-CN': ('代理合作：Mac 云机批量开通、API 接入与专属折扣 – MacYun',
              '适合云服务商、IDC、开发团队和技术服务商。通过网页或 API 批量开通 Mac mini 和 Mac Studio，余额统一结算，长期合作享专属折扣和欠费额度。'),
    'zh-TW': ('代理合作：Mac 雲端主機批次開通、API 串接與專屬折扣 – MacYun',
              '適合雲端服務商、IDC 業者、開發團隊和資訊服務商。透過網頁或 API 批次開通 Mac mini 和 Mac Studio，餘額統一結算，長期合作享專屬折扣與信用額度。'),
    'en': ('Reseller Program: Bulk Cloud Macs by API – MacYun',
           'Resell Mac mini and Mac Studio in the cloud with MacYun: bulk orders on the web or by API, one balance, and a discount and credit line for long-term partners.'),
    'ja': ('販売パートナー募集：クラウドMacをAPIでまとめて開通 – MacYun',
           'クラウド事業者・データセンター・開発チーム向けのパートナープログラム。Mac miniとMac StudioをWebやAPIでまとめて開通し、残高で一括精算。継続的なお取引には専用割引と後払い枠をご用意します。'),
    'ko': ('파트너 모집: 클라우드 Mac API 대량 개통 – MacYun',
           '클라우드 사업자, IDC, 개발팀을 위한 MacYun 파트너 프로그램. Mac mini와 Mac Studio를 웹이나 API로 대량 개통하고 잔액으로 정산하세요. 장기 파트너에게는 전용 할인과 후불 한도를 드립니다.'),
    'es': ('Programa de socios: Mac en la nube por API – MacYun',
           'Revende Mac mini y Mac Studio en la nube con MacYun: altas en bloque por web o API, un solo saldo, y descuento y línea de crédito para socios a largo plazo.'),
    'fr': ('Programme partenaires : Mac dans le cloud par API – MacYun',
           'Revendez des Mac mini et Mac Studio dans le cloud avec MacYun : commandes groupées sur le site ou par API, un seul solde, remise et découvert pour les partenaires fidèles.'),
    'de': ('Partnerprogramm: Cloud-Macs per API bestellen – MacYun',
           'Biete Mac mini und Mac Studio aus der Cloud mit MacYun an: Mengenbestellung per Web oder API, ein Guthaben für alles, Rabatt und Kreditrahmen für langfristige Partner.'),
    'pt': ('Programa de parceiros: Macs na nuvem via API – MacYun',
           'Revenda Mac mini e Mac Studio na nuvem com a MacYun: ativação em lote pelo site ou pela API, um só saldo, e desconto e limite de crédito para parceiros de longo prazo.'),
    'ru': ('Партнёрская программа: облачные Mac через API – MacYun',
           'Перепродавайте облачные Mac mini и Mac Studio вместе с MacYun: массовый запуск через сайт или API, единый баланс, скидка и кредитный лимит для постоянных партнёров.'),
}


def main():
    d = l10n_apply.DIR
    master = {v: k for k, v in _read(os.path.join(d, 'master.tsv')).items()}
    for lang in ['zh-CN'] + LANGS:
        title, desc = META[lang]
        e = {'@meta.partners.title': title, '@meta.partners.desc': desc, '@partners_headline': HEADLINE[lang],
             '@stmt_partners': STMT[lang]}
        if lang != 'zh-CN':
            for zh, by_lang in SEG.items():
                if zh not in master:
                    raise SystemExit('not in master (run build.py first): ' + zh[:40])
                e[master[zh]] = by_lang[lang]
        l10n_apply.write(os.path.join(d, lang + '.tsv'), e, HEAD)
        print(lang, len(e), 'strings')


if __name__ == '__main__':
    main()
