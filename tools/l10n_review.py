# Copy review of the whole site (2026-12), in every language. Pages, shop, terms and FAQ now use the same words:
# 兑换码 / codes (not 卡密), 礼品卡 / gift cards (not 点卡), 预定 / pre-order, 账号保障 / account guarantee (not 封号包赔),
# and the terms, privacy policy and refund rules cover the shop and buying without an account.
#   python3 l10n_review.py      writes the texts into l10n/<lang>.tsv and <lang>.legal.tsv (run after build.py)
#
# Page text is keyed by its Chinese source, not by number, so this file stays right when numbers move:
#   CARRY  new Chinese text -> old Chinese text: the translation of the old text is kept unless SEG gives a new one
#   SEG    new Chinese text -> {language: translation}
# Named strings ('@…') are in NAMED, by language.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import l10n_apply

HEAD = 'copy review (2026-12)'
LANGS = ['zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru']

CARRY = {
    'ChatGPT、Claude、Gemini，租 Mac 时一起开通。': 'ChatGPT、Claude、Gemini，下单时一并开通。',
    '租下 Mac，维护交给我们。': '租下的，是一整套省心。',
    '选配时可以加购 ChatGPT、Claude、Gemini 的官方订阅，由我们直接在你的机器上开通。再加购账号保障，订阅期内账号被服务商停用，我们免费换一个新的。':
        '选配时可以加购 ChatGPT、Claude、Gemini 的官方订阅，由我们直接在你的机器上开通。担心账号被封，还可以加购封号包赔。',
    '三步完成购买。': '三步买到。',
    '登录查看兑换码': '登录查看卡密',
    '发货后我们发邮件提醒你。兑换码只显示在订单页，不会通过邮件发送。': '发货后我们发邮件提醒你。卡密只显示在订单页，不会通过邮件发送。',
    '可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购账号保障。': '可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购封号包赔。',
    '折扣码只抵扣机器租金，不抵扣 AI 订阅和账号保障。': '折扣码只抵扣机器租金，不抵扣 AI 订阅和封号包赔。',
    '付款后我们会发邮件到这个邮箱，用它注册（已有账户直接登录）就能查看兑换码。兑换码不会通过邮件发送。': '付款后我们会发邮件到这个邮箱，用它注册（已有账户直接登录）就能查看卡密。卡密不会通过邮件发送。',
    '兑换码只显示在订单页，不会通过邮件发送。点「显示兑换码」即视为已交付，之后不支持无理由退款。': '卡密只显示在订单页，不会通过邮件发送。点「显示卡密」即视为已交付，之后不支持无理由退款。',
    '兑换码': '卡密',
    '兑换码已经准备好。': '卡密已经准备好。',
    '兑换码只显示给你本人。点「显示兑换码」即视为已交付，之后不支持无理由退款；还没打算使用的话，可以晚些再来看。': '卡密只显示给你本人。点「显示卡密」即视为已交付，之后不支持无理由退款；还没打算使用的话，可以晚些再来看。',
    '下单邮箱': '提货邮箱',
    '每个商品都标明适用范围。有现货的显示「现货」，没货的显示「预定」和最晚发货时间。': '每个商品都标明适用范围。有现货的显示「现货」，没货的显示「预售」和最晚发货时间。',
    # terms, privacy, refund rules
    '折扣码只能抵扣机器租金，不能抵扣 AI 订阅和账号保障的费用。每个订单只能使用一个折扣码；折扣码的有效期、适用机型、最短租期和使用次数，以发放时的说明为准。':
        '折扣码只能抵扣机器租金，不能抵扣 AI 订阅和封号包赔的费用。每个订单只能使用一个折扣码；折扣码的有效期、适用机型、最短租期和使用次数，以发放时的说明为准。',
    '因服务商调整价格、功能或政策导致订阅无法继续的，我们会通知你，并按剩余天数折算，退还尚未使用部分的订阅费和账号保障服务费。': '因服务商调整价格、功能或政策导致订阅无法继续的，我们会通知你，并按剩余天数折算，退还尚未使用部分的订阅费和封号包赔服务费。',
    '账号保障是 AI 订阅的附加服务，选配时可以为每个订阅单独加购，费用以下单页面显示为准。': '封号包赔是 AI 订阅的附加服务，选配时可以为每个订阅单独加购，费用以下单页面显示为准。',
    '加购了账号保障的订阅，在订阅期内账户被服务商停用的，我们会在 48 小时内免费为你更换一个同档位的新账户，可以用到原订阅期结束。': '加购了封号包赔的订阅，在订阅期内账户被服务商停用的，我们会在 48 小时内免费为你更换一个同档位的新账户，可以用到原订阅期结束。',
    '账号保障只保障在本设备上用于编程开发的正常使用。以下情形不在保障范围内：': '封号包赔只保障在本设备上用于编程开发的正常使用。以下情形不在包赔范围内：',
    '用于模型蒸馏，或通过越狱等方式绕过服务商的安全限制；': '用于模型蒸馏，或通过越狱（破甲）等方式绕过服务商的安全限制；',
    '没有加购账号保障的订阅，因账户被服务商停用造成的损失，我们不承担赔偿责任。': '没有加购封号包赔的订阅，因账户被服务商停用造成的损失，我们不承担赔偿责任。',
    '账号保障服务费跟随对应的订阅处理：订阅开通前取消的，全额退还；开通后，当期的保障服务费不予退还，已预付但尚未开始的后续月份全额退还。': '封号包赔服务费跟随对应的订阅处理：订阅开通前取消的，全额退还；开通后，当期的包赔服务费不予退还，已预付但尚未开始的后续月份全额退还。',
    '7. 会员与礼品卡': '7. 会员和点卡',
    '付款后、发货前（包括等待到货的订单），可以申请全额退款；': '付款后、发卡前（包括预定中的订单），可以申请全额退款；',
    '兑换码只显示在订单页，不通过邮件发送。你在订单页点「显示兑换码」即视为已交付，之后不支持无理由退款；': '卡密只显示在订单页，不通过邮件发送。你在订单页点「显示卡密」即视为已交付，之后不支持无理由退款；',
    '兑换码无法使用的，请尽快联系我们并提供订单号。经核实确属兑换码本身的问题，我们为你更换兑换码或全额退款；': '卡密无法使用的，请尽快联系我们并提供订单号。经核实确属卡密本身的问题，我们为你更换卡密或全额退款；',
    '因你自己的原因无法使用的（例如账户与商品的适用范围不符、兑换码泄露给他人），不予退款。': '因你自己的原因无法使用的（例如账户与商品的适用范围不符、卡密泄露给他人），不予退款。',
}

# The account guarantee is named differently only in these languages; the others already said "account suspension".
SEG = {
    'ChatGPT、Claude、Gemini，租 Mac 时一起开通。': {
        'zh-TW': 'ChatGPT、Claude、Gemini，租 Mac 時一起開通。',
        'en': 'Add ChatGPT, Claude or Gemini when you rent a Mac.',
        'ja': 'ChatGPT、Claude、Gemini を Mac のレンタルと一緒に開通。',
        'ko': 'ChatGPT, Claude, Gemini를 Mac 임대와 함께 개통하세요.',
        'es': 'Añade ChatGPT, Claude o Gemini al alquilar tu Mac.',
        'fr': 'Ajoutez ChatGPT, Claude ou Gemini à la location de votre Mac.',
        'de': 'ChatGPT, Claude oder Gemini gleich zur Mac-Miete dazubuchen.',
        'pt': 'Inclua ChatGPT, Claude ou Gemini ao alugar seu Mac.',
        'ru': 'Подключите ChatGPT, Claude или Gemini вместе с арендой Mac.',
    },
    'macyun 是独立运营的商家，与 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌均没有关联，也未获其认可或赞助。文中的产品名称与商标归各自所有者所有。': {
        'zh-TW': 'macyun 是獨立經營的商家，與 Apple、OpenAI、Anthropic、Google 以及本站提到的其他品牌皆無關聯，也未經其認可或贊助。文中的產品名稱與商標屬於各自的所有人。',
        'en': 'macyun is an independent business. It is not affiliated with, endorsed by or sponsored by Apple, OpenAI, Anthropic, Google or any other brand named on this site. Product names and trademarks belong to their respective owners.',
        'ja': 'macyunは独立して運営する事業者です。Apple、OpenAI、Anthropic、Google、および本サイトに記載のその他のブランドとの提携関係はなく、各社の承認や後援も受けていません。記載の製品名および商標は各所有者に帰属します。',
        'ko': 'macyun은 독립적으로 운영되는 사업자입니다. Apple, OpenAI, Anthropic, Google 및 이 사이트에 언급된 다른 브랜드와 제휴 관계가 없으며, 이들의 승인이나 후원을 받지 않았습니다. 본문에 언급된 제품명과 상표는 각 소유자의 자산입니다.',
        'es': 'macyun es una empresa independiente. No está afiliada a Apple, OpenAI, Anthropic, Google ni a ninguna otra marca mencionada en este sitio, ni cuenta con su aprobación o patrocinio. Los nombres de productos y las marcas pertenecen a sus respectivos propietarios.',
        'fr': 'macyun est une entreprise indépendante. Elle n’est ni affiliée à Apple, OpenAI, Anthropic, Google ou toute autre marque citée sur ce site, ni approuvée ou sponsorisée par celles-ci. Les noms de produits et les marques appartiennent à leurs propriétaires respectifs.',
        'de': 'macyun ist ein unabhängiges Unternehmen. Es besteht keine Verbindung zu Apple, OpenAI, Anthropic, Google oder anderen auf dieser Website genannten Marken; macyun wird von ihnen weder unterstützt noch gesponsert. Produktnamen und Marken gehören ihren jeweiligen Inhabern.',
        'pt': 'A macyun é uma empresa independente. Não tem vínculo com a Apple, a OpenAI, a Anthropic, o Google ou qualquer outra marca citada neste site, nem é endossada ou patrocinada por elas. Os nomes de produtos e as marcas pertencem aos respectivos proprietários.',
        'ru': 'macyun — независимая компания. Она не связана с Apple, OpenAI, Anthropic, Google и другими брендами, упомянутыми на сайте, не одобрена и не спонсируется ими. Названия продуктов и товарные знаки принадлежат их владельцам.',
    },
    '租下 Mac，维护交给我们。': {
        'zh-TW': '租下 Mac，維護交給我們。',
        'ja': 'Mac はお借りいただくだけ。維持管理は当社にお任せください。',
        'ko': 'Mac은 빌리기만 하세요. 관리는 저희가 맡겠습니다.',
    },
    '月付、季付、半年付、年付都可以。租得越久，折合月价越低。': {
        'zh-TW': '月繳、季繳、半年繳、年繳都可以。租得越久，平均月費越低。',
        'en': 'Pay monthly, quarterly, every six months or yearly. The longer the term, the lower the monthly rate.',
        'ja': '月払い、3か月払い、6か月払い、年払いに対応。期間が長いほど、月あたりの料金がお得になります。',
        'ko': '월간, 3개월, 6개월, 연간 결제 모두 가능합니다. 오래 임대할수록 월 요금이 낮아집니다.',
        'es': 'Paga cada mes, cada trimestre, cada semestre o cada año. Cuanto más largo es el plazo, más baja es la cuota mensual.',
        'fr': 'Paiement mensuel, trimestriel, semestriel ou annuel. Plus la durée est longue, plus le prix mensuel baisse.',
        'de': 'Monatlich, vierteljährlich, halbjährlich oder jährlich zahlen. Je länger die Laufzeit, desto niedriger der Monatspreis.',
        'pt': 'Pague por mês, por trimestre, por semestre ou por ano. Quanto maior o prazo, menor a mensalidade.',
        'ru': 'Платите помесячно, за квартал, за полгода или за год. Чем дольше срок, тем ниже цена за месяц.',
    },
    '选配时可以加购 ChatGPT、Claude、Gemini 的官方订阅，由我们直接在你的机器上开通。再加购账号保障，订阅期内账号被服务商停用，我们免费换一个新的。': {
        'zh-TW': '選配時可以加購 ChatGPT、Claude、Gemini 的官方訂閱，由我們直接在你的機器上開通。再加購帳號保障，訂閱期間帳號被服務商停用，我們免費換一個新的。',
        'en': 'Add official ChatGPT, Claude or Gemini subscriptions when you configure your Mac, and we activate them directly on your machine. Add the account guarantee as well: if the provider suspends the account during your subscription, we replace it free.',
        'pt': 'Na configuração, você pode incluir assinaturas oficiais do ChatGPT, do Claude ou do Gemini, que nós ativamos direto na sua máquina. Inclua também a garantia contra suspensão: se o fornecedor suspender a conta durante a assinatura, trocamos por outra sem custo.',
    },
    '可选。订阅由我们直接在你的机器上开通，每家可选一档；选好档位后，还可以加购账号保障。': {
        'zh-TW': '可選。訂閱由我們直接在你的機器上開通，每家可選一個方案；選好方案後，還可以加購帳號保障。',
        'en': 'Optional. We activate subscriptions directly on your machine, one tier per provider. Once you pick a tier, you can add the account guarantee.',
        'pt': 'Opcional. Nós ativamos as assinaturas direto na sua máquina, com um plano de cada serviço. Depois de escolher o plano, dá para incluir a garantia contra suspensão.',
    },
    '折扣码只抵扣机器租金，不抵扣 AI 订阅和账号保障。': {
        'zh-TW': '折扣碼只折抵機器租金，不折抵 AI 訂閱和帳號保障。',
        'en': 'Discount codes apply to the machine rent only, not to AI subscriptions or the account guarantee.',
        'pt': 'O cupom de desconto vale só para o aluguel da máquina, não para as assinaturas de IA nem para a garantia contra suspensão.',
    },
    '下单邮箱': {'zh-TW': '下單信箱'},
    '一个账户，管理你租用和托管的设备，以及所有订单。': {
        'zh-TW': '一個帳號，管理你租用和代管的設備，以及所有訂單。',
        'en': 'One account for the machines you rent or host with us, and all your orders.',
        'ja': 'レンタル中の機器もお預かり中の機器も、すべてのご注文も、1つのアカウントでまとめて管理。',
        'ko': '계정 하나로 임대한 기기와 맡긴 기기, 모든 주문을 관리하세요.',
        'es': 'Una sola cuenta para las máquinas que alquilas o alojas con nosotros y para todos tus pedidos.',
        'fr': 'Un seul compte pour les machines que vous louez ou nous confiez, et pour toutes vos commandes.',
        'de': 'Ein Konto für die Geräte, die du bei uns mietest oder unterbringst, und für alle deine Bestellungen.',
        'pt': 'Uma conta só para as máquinas que você aluga ou hospeda com a gente e para todos os seus pedidos.',
        'ru': 'Один аккаунт для машин, которые вы арендуете или размещаете у нас, и для всех ваших заказов.',
    },
}

# Terms, privacy policy, refund rules (the legal pages use 您 in zh-TW and Sie in German, as before)
LEGAL = {
    '这份条款说明你使用 macyun 的租用、托管、AI 订阅代开通服务，或购买会员、礼品卡等商品时，你和我们各自的权利与责任。': {
        'zh-TW': '本條款說明您使用 macyun 的租用、主機代管與 AI 訂閱代辦服務，或購買會員、禮品卡等商品時，您與我們各自的權利與責任。',
        'en': "These terms set out your rights and responsibilities, and ours, when you use macyun's rental, colocation and AI subscription setup services, or buy plans, gift cards and other goods from us.",
        'ja': '本規約は、macyunのレンタル、ハウジング、AIサブスクリプション開通代行の各サービスをご利用いただく際、またはプランやギフトカードなどの商品をご購入いただく際の、お客様と当社それぞれの権利と責任を定めるものです。',
        'ko': '이 약관은 macyun의 임대, 코로케이션, AI 구독 개통 대행 서비스를 이용하거나 구독·기프트 카드 등의 상품을 구매할 때 고객과 회사 각자의 권리와 책임을 정합니다.',
        'es': 'Estas condiciones describen tus derechos y obligaciones, y los nuestros, cuando utilizas los servicios de alquiler, colocation y activación de suscripciones de IA de macyun, o compras planes, tarjetas regalo y otros productos.',
        'fr': 'Les présentes conditions précisent vos droits et obligations, ainsi que les nôtres, lorsque vous utilisez les services de location, de colocation et d’activation d’abonnements IA de macyun, ou que vous achetez des abonnements, des cartes cadeaux et d’autres produits.',
        'de': 'Diese Bedingungen regeln Ihre und unsere Rechte und Pflichten, wenn Sie die Miet-, Colocation- und KI-Abo-Einrichtungsdienste von macyun nutzen oder Abos, Guthabenkarten und andere Produkte bei uns kaufen.',
        'pt': 'Estes termos descrevem os seus direitos e deveres, e os nossos, quando você usa os serviços de aluguel, colocation e ativação de assinaturas de IA da macyun, ou compra planos, gift cards e outros produtos.',
        'ru': 'Эти условия описывают ваши и наши права и обязанности при использовании услуг macyun — аренды, колокации и подключения подписок на ИИ, — а также при покупке подписок, подарочных карт и других товаров.',
    },
    '本政策更新时，我们会在本页面公布新版本。有重大变更时，会另行通过邮件通知。': {
        'zh-TW': '本政策更新時，我們會在本頁面公布新版本。如有重大變更，會另以電子郵件通知。',
        'en': 'When this policy changes, we publish the new version on this page. For significant changes we also notify you by email.',
        'ja': '本ポリシーを改定する場合は、本ページに新しい版を掲載します。重要な変更については、別途メールでもお知らせします。',
        'ko': '이 방침을 변경하면 이 페이지에 새 버전을 게시합니다. 중요한 변경이 있으면 이메일로도 알려 드립니다.',
        'es': 'Cuando esta política cambie, publicaremos la nueva versión en esta página. Si el cambio es importante, te avisaremos además por correo electrónico.',
        'fr': 'En cas de modification, nous publions la nouvelle version sur cette page. Les modifications importantes vous sont également signalées par e-mail.',
        'de': 'Bei Änderungen veröffentlichen wir die neue Fassung auf dieser Seite. Über wesentliche Änderungen informieren wir zusätzlich per E-Mail.',
        'pt': 'Quando esta política mudar, publicaremos a nova versão nesta página. Em caso de alteração relevante, avisaremos também por e-mail.',
        'ru': 'При изменении политики мы публикуем новую версию на этой странице. О существенных изменениях дополнительно сообщаем по электронной почте.',
    },
    'macyun（下称“我们”）通过本网站提供以下服务：Mac mini 与 Mac Studio 实体机的按月租用；用户自有 Mac 或台式电脑的托管；在租用时加购的 AI 订阅代开通；以及单独销售的会员、礼品卡等数字商品。': {
        'zh-TW': 'macyun（以下稱「我們」）透過本網站提供下列服務：Mac mini 與 Mac Studio 實體機的按月租用；用戶自有 Mac 或桌上型電腦的主機代管；租用時加購的 AI 訂閱代辦開通；以及單獨銷售的會員、禮品卡等數位商品。',
        'en': 'Through this website, macyun ("we", "us") provides: monthly rental of physical Mac mini and Mac Studio machines; colocation of Macs and desktop PCs that customers own; setup of AI subscriptions added to a rental order; and digital goods sold on their own, such as plans and gift cards.',
        'ja': 'macyun（以下「当社」）は、本ウェブサイトを通じて次のサービスを提供します。Mac miniおよびMac Studio実機の月額レンタル、お客様が所有するMacまたはデスクトップパソコンのハウジング、レンタル時に追加されたAIサブスクリプションの開通代行、ならびに単体で販売するプランやギフトカードなどのデジタル商品。',
        'ko': 'macyun(이하 ‘회사’)는 이 웹사이트를 통해 다음 서비스를 제공합니다. Mac mini 및 Mac Studio 실물 기기의 월 단위 임대, 고객이 소유한 Mac 또는 데스크탑 PC의 코로케이션, 임대 시 추가한 AI 구독의 개통 대행, 그리고 구독·기프트 카드 등 따로 판매하는 디지털 상품.',
        'es': 'A través de este sitio web, macyun (en adelante, «nosotros») ofrece: el alquiler mensual de equipos Mac mini y Mac Studio físicos; el servicio de colocation para Mac o PC de escritorio propiedad del cliente; la activación de suscripciones de IA añadidas a un alquiler; y la venta por separado de productos digitales, como planes y tarjetas regalo.',
        'fr': 'macyun (ci-après « nous ») propose sur ce site les services suivants : la location au mois de Mac mini et de Mac Studio physiques ; la colocation de Mac ou de PC de bureau appartenant au client ; l’activation d’abonnements IA ajoutés à une location ; et la vente séparée de produits numériques, comme des abonnements et des cartes cadeaux.',
        'de': 'macyun (nachfolgend „wir“) bietet über diese Website folgende Leistungen an: die monatliche Miete physischer Mac mini und Mac Studio, die Colocation kundeneigener Macs und Desktop-PCs, die Einrichtung von KI-Abos, die bei einer Miete hinzugebucht werden, sowie den Einzelverkauf digitaler Produkte wie Abos und Guthabenkarten.',
        'pt': 'Por meio deste site, a macyun (“nós”) oferece: o aluguel mensal de equipamentos Mac mini e Mac Studio físicos; o colocation de Macs ou PCs de mesa pertencentes ao cliente; a ativação de assinaturas de IA incluídas em um aluguel; e a venda avulsa de produtos digitais, como planos e gift cards.',
        'ru': 'Через этот сайт macyun (далее — «мы») предоставляет следующие услуги: помесячную аренду физических Mac mini и Mac Studio; колокацию Mac и настольных ПК, принадлежащих клиенту; подключение подписок на ИИ, добавленных к аренде; отдельную продажу цифровых товаров — подписок, подарочных карт и т. п.',
    },
    '没有账户也可以只填邮箱下单。付款后用同一个邮箱注册，就能在账户中查看这些订单；注册时要收邮箱验证码，所以只有收得到这个邮箱的人才能查看。': {
        'zh-TW': '沒有帳號也可以只填電子郵件下單。付款後用同一個信箱註冊，就能在帳號中查看這些訂單；註冊時須收取信箱驗證碼，因此只有收得到這個信箱的人才能查看。',
        'en': 'You can also order without an account, using just your email address. After payment, sign up with the same address to see those orders in your account. Signing up requires a code sent to that address, so only someone who receives its email can see them.',
        'ja': 'アカウントがなくても、メールアドレスの入力だけでご注文いただけます。お支払い後、同じメールアドレスで会員登録すると、アカウントでこれらのご注文を確認できます。登録時にはこのアドレス宛ての確認コードが必要なため、このアドレスのメールを受信できる方のみが確認できます。',
        'ko': '계정이 없어도 이메일만 입력해 주문할 수 있습니다. 결제 후 같은 이메일로 가입하면 계정에서 해당 주문을 확인할 수 있습니다. 가입할 때 이 이메일로 보내는 인증 코드가 필요하므로, 이 이메일을 받을 수 있는 사람만 주문을 확인할 수 있습니다.',
        'es': 'También puedes hacer un pedido sin cuenta, indicando solo tu correo. Después de pagar, regístrate con ese mismo correo para ver esos pedidos en tu cuenta. Para registrarte hace falta un código que enviamos a esa dirección, así que solo puede verlos quien recibe sus correos.',
        'fr': 'Vous pouvez aussi commander sans compte, avec votre seule adresse e-mail. Après le paiement, créez un compte avec la même adresse pour retrouver ces commandes. L’inscription exige un code envoyé à cette adresse : seule une personne qui en reçoit les e-mails peut donc les consulter.',
        'de': 'Sie können auch ohne Konto bestellen und dabei nur Ihre E-Mail-Adresse angeben. Registrieren Sie sich nach der Zahlung mit derselben Adresse, um diese Bestellungen in Ihrem Konto zu sehen. Für die Registrierung ist ein Code nötig, den wir an diese Adresse senden; die Bestellungen kann daher nur sehen, wer E-Mails an diese Adresse empfängt.',
        'pt': 'Também é possível fazer pedidos sem conta, informando apenas o e-mail. Depois do pagamento, cadastre-se com o mesmo e-mail para ver esses pedidos na sua conta. O cadastro exige um código enviado a esse endereço, por isso só quem recebe os e-mails dele pode ver os pedidos.',
        'ru': 'Оформить заказ можно и без аккаунта, указав только адрес электронной почты. После оплаты зарегистрируйтесь с тем же адресом, чтобы видеть эти заказы в аккаунте. Для регистрации нужен код, который приходит на этот адрес, поэтому увидеть заказы может только тот, кто получает на него письма.',
    },
    '折扣码只能抵扣机器租金，不能抵扣 AI 订阅和账号保障的费用。每个订单只能使用一个折扣码；折扣码的有效期、适用机型、最短租期和使用次数，以发放时的说明为准。': {
        'zh-TW': '折扣碼僅能折抵機器租金，不能折抵 AI 訂閱與帳號保障的費用。每筆訂單僅能使用一組折扣碼；折扣碼的有效期限、適用機型、最短租期與使用次數，以發放時的說明為準。',
        'en': 'Discount codes reduce the machine rent only and cannot be applied to AI subscriptions or the account guarantee. One discount code can be used per order. The validity period, eligible models, minimum term and number of uses of each code are as stated when the code is issued.',
        'pt': 'Os cupons de desconto só podem ser usados no aluguel da máquina, não nas assinaturas de IA nem na garantia contra suspensão. Cada pedido aceita apenas um cupom. A validade, os modelos aceitos, o prazo mínimo de aluguel e o número de usos de cada cupom são os informados na sua emissão.',
    },
    '因服务商调整价格、功能或政策导致订阅无法继续的，我们会通知你，并按剩余天数折算，退还尚未使用部分的订阅费和账号保障服务费。': {
        'zh-TW': '因服務商調整價格、功能或政策致訂閱無法繼續時，我們會通知您，並按剩餘天數折算，退還尚未使用部分的訂閱費與帳號保障服務費。',
        'en': 'If a provider changes its prices, features or policies so that a subscription cannot continue, we will notify you and refund the unused part of the subscription fee and of any account guarantee fee, prorated by day.',
        'pt': 'Se um fornecedor alterar preços, recursos ou políticas de modo que a assinatura não possa continuar, avisaremos você e devolveremos a parte não utilizada da assinatura e da garantia contra suspensão, calculada proporcionalmente aos dias restantes.',
    },
    '账号保障是 AI 订阅的附加服务，选配时可以为每个订阅单独加购，费用以下单页面显示为准。': {
        'zh-TW': '帳號保障是 AI 訂閱的附加服務，選購時可為每個訂閱分別加購，費用以下單頁面顯示的金額為準。',
        'en': 'The account guarantee is an add-on to an AI subscription. It can be added to each subscription separately when configuring, at the price shown on the order page.',
        'pt': 'A garantia contra suspensão é um serviço adicional das assinaturas de IA. Ela pode ser incluída em cada assinatura separadamente na configuração, pelo preço exibido na página do pedido.',
    },
    '加购了账号保障的订阅，在订阅期内账户被服务商停用的，我们会在 48 小时内免费为你更换一个同档位的新账户，可以用到原订阅期结束。': {
        'zh-TW': '加購帳號保障的訂閱，若在訂閱期間帳號遭服務商停用，我們會在 48 小時內免費為您更換一個同方案的新帳號，可使用至原訂閱期結束。',
        'en': 'If a subscription with the account guarantee has its account suspended by the provider during the subscription period, we will replace it free of charge within 48 hours with a new account on the same tier, usable until the original period ends.',
        'pt': 'Se, durante a assinatura, o fornecedor suspender a conta de uma assinatura com garantia contra suspensão, forneceremos sem custo, em até 48 horas, uma nova conta do mesmo plano, que pode ser usada até o fim do período contratado.',
    },
    '账号保障只保障在本设备上用于编程开发的正常使用。以下情形不在保障范围内：': {
        'zh-TW': '帳號保障僅保障在本設備上用於程式開發的正常使用。下列情形不在保障範圍內：',
        'en': 'The account guarantee covers only normal use of the account for software development on this machine. The following are not covered:',
        'pt': 'A garantia contra suspensão cobre apenas o uso normal da conta para desenvolvimento de software neste equipamento. Não estão cobertos os seguintes casos:',
    },
    '用于模型蒸馏，或通过越狱等方式绕过服务商的安全限制；': {'zh-TW': '用於模型蒸餾，或透過越獄等方式規避服務商的安全限制；'},
    '没有加购账号保障的订阅，因账户被服务商停用造成的损失，我们不承担赔偿责任。': {
        'zh-TW': '未加購帳號保障的訂閱，因帳號遭服務商停用所造成的損失，我們不負賠償責任。',
        'en': 'For subscriptions without the account guarantee, we are not liable for losses caused by the provider suspending the account.',
        'pt': 'Nas assinaturas sem garantia contra suspensão, não respondemos por perdas causadas pela suspensão da conta pelo fornecedor.',
    },
    '11. 会员与礼品卡': {
        'zh-TW': '11. 會員與禮品卡', 'en': '11. Plans and gift cards', 'ja': '11. プランとギフトカード', 'ko': '11. 구독 및 기프트 카드',
        'es': '11. Planes y tarjetas regalo', 'fr': '11. Abonnements et cartes cadeaux', 'de': '11. Abos und Guthabenkarten',
        'pt': '11. Planos e gift cards', 'ru': '11. Подписки и подарочные карты',
    },
    '我们单独销售会员、礼品卡等数字商品（下称“商品”），购买商品不需要租用设备。': {
        'zh-TW': '我們單獨銷售會員、禮品卡等數位商品（以下稱「商品」），購買商品不需要租用設備。',
        'en': 'We also sell digital goods on their own, such as plans and gift cards ("products"). You do not need to rent a machine to buy them.',
        'ja': '当社は、プランやギフトカードなどのデジタル商品（以下「商品」）を単体で販売します。商品のご購入に機器のレンタルは必要ありません。',
        'ko': '회사는 구독, 기프트 카드 등 디지털 상품(이하 ‘상품’)을 따로 판매합니다. 상품을 구매하는 데 기기 임대는 필요하지 않습니다.',
        'es': 'También vendemos por separado productos digitales, como planes y tarjetas regalo (en adelante, «productos»). Para comprarlos no hace falta alquilar ningún equipo.',
        'fr': 'Nous vendons aussi séparément des produits numériques, comme des abonnements et des cartes cadeaux (ci-après les « produits »). Leur achat ne nécessite pas de louer une machine.',
        'de': 'Wir verkaufen außerdem digitale Produkte wie Abos und Guthabenkarten einzeln (nachfolgend „Produkte“). Für den Kauf müssen Sie kein Gerät mieten.',
        'pt': 'Também vendemos à parte produtos digitais, como planos e gift cards (“produtos”). Para comprá-los, não é preciso alugar nenhum equipamento.',
        'ru': 'Мы также отдельно продаём цифровые товары — подписки, подарочные карты и т. п. (далее — «товары»). Для их покупки не нужно арендовать оборудование.',
    },
    '我们是独立商家，不是商品所属品牌的官方销售渠道。商品的服务由对应品牌提供，使用时需要遵守该品牌的用户条款；账户的地区、功能和用量限制由品牌方决定。': {
        'zh-TW': '我們是獨立商家，不是商品所屬品牌的官方銷售通路。商品的服務由對應品牌提供，使用時須遵守該品牌的使用條款；帳號的地區、功能與用量限制由品牌方決定。',
        'en': 'We are an independent seller, not an official sales channel of the brands whose products we sell. The service behind each product is provided by its brand, and you must comply with that brand\'s terms of use; account regions, features and usage limits are decided by the brand.',
        'ja': '当社は独立した販売者であり、商品のブランドの公式販売チャネルではありません。商品のサービスは各ブランドが提供するものであり、ご利用にあたっては当該ブランドの利用規約に従う必要があります。アカウントの地域、機能および利用上限は、ブランドが定めます。',
        'ko': '회사는 독립 판매자이며, 상품 브랜드의 공식 판매 채널이 아닙니다. 상품의 서비스는 해당 브랜드가 제공하며, 이용 시 해당 브랜드의 이용약관을 지켜야 합니다. 계정의 지역, 기능, 사용량 한도는 브랜드가 정합니다.',
        'es': 'Somos un vendedor independiente, no un canal de venta oficial de las marcas cuyos productos vendemos. El servicio de cada producto lo presta su marca, y debes cumplir sus condiciones de uso; las regiones, funciones y límites de uso de las cuentas los decide la marca.',
        'fr': 'Nous sommes un vendeur indépendant et non le canal de vente officiel des marques dont nous vendons les produits. Le service associé à chaque produit est fourni par sa marque, et vous devez en respecter les conditions d’utilisation ; les régions, fonctions et limites d’utilisation des comptes sont fixées par la marque.',
        'de': 'Wir sind ein unabhängiger Händler und kein offizieller Vertriebskanal der Marken, deren Produkte wir verkaufen. Die Leistung hinter jedem Produkt erbringt die jeweilige Marke; deren Nutzungsbedingungen sind einzuhalten. Regionen, Funktionen und Nutzungsgrenzen der Konten legt die Marke fest.',
        'pt': 'Somos uma vendedora independente, não um canal de vendas oficial das marcas cujos produtos vendemos. O serviço de cada produto é prestado pela respectiva marca, e você deve cumprir os termos de uso dela; regiões, recursos e limites de uso das contas são definidos pela marca.',
        'ru': 'Мы — независимый продавец, а не официальный канал продаж брендов, чьи товары продаём. Услуги по каждому товару предоставляет его бренд, и вы обязаны соблюдать его условия использования; регионы, функции и лимиты аккаунтов определяет бренд.',
    },
    '每个商品页面都写明适用范围和使用方法。购买前请确认商品与你的账户相符。': {
        'zh-TW': '每項商品頁面都會載明適用範圍與使用方式。購買前請確認商品與您的帳號相符。',
        'en': 'Each product page states what the product works with and how to use it. Before buying, check that the product matches your account.',
        'ja': '各商品ページに、ご利用条件とご利用方法を記載しています。ご購入前に、商品がお客様のアカウントに適合することをご確認ください。',
        'ko': '각 상품 페이지에 사용 조건과 사용 방법을 적어 두었습니다. 구매 전에 상품이 고객님의 계정과 맞는지 확인해 주세요.',
        'es': 'Cada página de producto indica con qué cuentas funciona y cómo usarlo. Antes de comprar, comprueba que el producto es compatible con tu cuenta.',
        'fr': 'Chaque page produit indique avec quels comptes le produit fonctionne et comment l’utiliser. Avant d’acheter, vérifiez que le produit correspond à votre compte.',
        'de': 'Auf jeder Produktseite steht, mit welchen Konten das Produkt funktioniert und wie es verwendet wird. Prüfen Sie vor dem Kauf, ob das Produkt zu Ihrem Konto passt.',
        'pt': 'Cada página de produto informa com quais contas ele funciona e como usá-lo. Antes de comprar, confira se o produto é compatível com a sua conta.',
        'ru': 'На странице каждого товара указано, с какими аккаунтами он работает и как им пользоваться. Перед покупкой убедитесь, что товар подходит для вашего аккаунта.',
    },
    '有现货的商品付款后立即发货。没有现货的，你可以先付款，我们按付款先后发货，最晚不超过商品页面写明的时间；超过时间仍未发货的，你可以申请全额退款。': {
        'zh-TW': '有現貨的商品付款後立即出貨。沒有現貨時，您可以先付款，我們會依付款先後出貨，最晚不超過商品頁面載明的時間；超過時間仍未出貨的，您可以申請全額退款。',
        'en': 'Products in stock are delivered as soon as you pay. If a product is out of stock, you can still pay for it; we deliver in order of payment, no later than the time stated on the product page. If it has not been delivered by then, you can ask for a full refund.',
        'ja': '在庫のある商品は、お支払い後すぐにお届けします。在庫がない商品も先にお支払いいただけます。当社はお支払い順に、商品ページに記載の期限までにお届けします。期限を過ぎてもお届けできない場合は、全額返金をお申し込みいただけます。',
        'ko': '재고가 있는 상품은 결제 즉시 발송합니다. 재고가 없는 상품도 먼저 결제하실 수 있으며, 회사는 결제 순서대로 상품 페이지에 적힌 기한 안에 발송합니다. 기한이 지나도 발송되지 않으면 전액 환불을 신청하실 수 있습니다.',
        'es': 'Los productos en stock se entregan en cuanto pagas. Si un producto no tiene existencias, puedes pagarlo igualmente: lo entregamos por orden de pago, como muy tarde en el plazo indicado en su página. Si para entonces no se ha entregado, puedes pedir el reembolso completo.',
        'fr': 'Les produits en stock sont livrés dès le paiement. Un produit en rupture peut tout de même être payé : nous livrons par ordre de paiement, au plus tard dans le délai indiqué sur sa page. S’il n’est pas livré dans ce délai, vous pouvez demander un remboursement intégral.',
        'de': 'Vorrätige Produkte werden direkt nach der Zahlung geliefert. Nicht vorrätige Produkte können Sie trotzdem bezahlen: Wir liefern in der Reihenfolge der Zahlungen, spätestens bis zu der auf der Produktseite genannten Frist. Ist bis dahin nicht geliefert, können Sie eine volle Erstattung verlangen.',
        'pt': 'Produtos em estoque são entregues assim que você paga. Se um produto estiver sem estoque, você pode pagar mesmo assim: entregamos por ordem de pagamento, no máximo até o prazo informado na página do produto. Se a entrega não acontecer até lá, você pode pedir o reembolso integral.',
        'ru': 'Товары в наличии выдаются сразу после оплаты. Товар, которого нет в наличии, всё равно можно оплатить: мы выдаём заказы в порядке оплаты, не позже срока, указанного на странице товара. Если к этому сроку товар не выдан, вы можете запросить полный возврат.',
    },
    '兑换码只显示在订单页，不通过邮件发送。请妥善保管，兑换码泄露给他人造成的损失由你自行承担。': {
        'zh-TW': '序號只顯示在訂單頁面，不透過電子郵件寄送。請妥善保管，序號外洩給他人所造成的損失由您自行承擔。',
        'en': 'Codes are shown only on the order page and never sent by email. Keep them safe: you bear any loss caused by a code being disclosed to others.',
        'ja': 'コードは注文ページにのみ表示され、メールでお送りすることはありません。大切に保管してください。コードが第三者に知られたことによる損害は、お客様のご負担となります。',
        'ko': '코드는 주문 페이지에만 표시되며 메일로 보내 드리지 않습니다. 안전하게 보관해 주세요. 코드가 다른 사람에게 노출되어 생긴 손해는 고객님이 부담합니다.',
        'es': 'Los códigos solo se muestran en la página del pedido y nunca se envían por correo. Guárdalos bien: cualquier perjuicio derivado de que un código llegue a terceros corre de tu cuenta.',
        'fr': 'Les codes s’affichent uniquement sur la page de la commande et ne sont jamais envoyés par e-mail. Conservez-les avec soin : tout préjudice résultant de la divulgation d’un code à un tiers reste à votre charge.',
        'de': 'Codes erscheinen nur auf der Bestellseite und werden nie per E-Mail verschickt. Bewahren Sie sie sorgfältig auf; für Schäden, die entstehen, weil ein Code an Dritte gelangt, haften Sie selbst.',
        'pt': 'Os códigos aparecem só na página do pedido e nunca são enviados por e-mail. Guarde-os com cuidado: qualquer prejuízo causado pela divulgação de um código a terceiros é de sua responsabilidade.',
        'ru': 'Коды показываются только на странице заказа и никогда не отправляются по почте. Храните их надёжно: ущерб от того, что код стал известен посторонним, несёте вы.',
    },
    '我们可以为商品设置购买限额。发现异常订单（例如使用他人的支付账户）时，我们可以暂停发货，并联系你核实。': {
        'zh-TW': '我們可以為商品設定購買上限。發現異常訂單（例如使用他人的付款帳戶）時，我們可以暫停出貨，並與您聯絡確認。',
        'en': 'We may set purchase limits for products. If we detect an unusual order (for example, one paid with someone else\'s payment account), we may hold delivery and contact you to verify it.',
        'ja': '当社は商品に購入上限を設けることがあります。不審な注文（他人の支払いアカウントの利用など）を検知した場合、お届けを保留し、お客様に確認のご連絡をすることがあります。',
        'ko': '회사는 상품에 구매 한도를 둘 수 있습니다. 다른 사람의 결제 계정을 쓰는 등 비정상적인 주문이 확인되면 발송을 보류하고 고객님께 연락해 확인할 수 있습니다.',
        'es': 'Podemos fijar límites de compra para los productos. Si detectamos un pedido anómalo (por ejemplo, pagado con la cuenta de pago de otra persona), podemos retener la entrega y ponernos en contacto contigo para verificarlo.',
        'fr': 'Nous pouvons fixer des limites d’achat pour les produits. En cas de commande anormale (par exemple payée avec le compte de paiement d’une autre personne), nous pouvons suspendre la livraison et vous contacter pour vérification.',
        'de': 'Wir können Kaufgrenzen für Produkte festlegen. Stellen wir eine auffällige Bestellung fest (zum Beispiel mit dem Zahlungskonto einer anderen Person), können wir die Lieferung zurückhalten und uns zur Prüfung bei Ihnen melden.',
        'pt': 'Podemos definir limites de compra para os produtos. Se identificarmos um pedido fora do normal (por exemplo, pago com a conta de pagamento de outra pessoa), podemos segurar a entrega e entrar em contato com você para confirmar.',
        'ru': 'Мы можем устанавливать лимиты покупки товаров. Если мы заметим подозрительный заказ (например, оплаченный чужим платёжным аккаунтом), мы можем приостановить выдачу и связаться с вами для проверки.',
    },
    '退款按《退款规则》办理。': {
        'zh-TW': '退款依《退款規則》辦理。', 'en': 'Refunds are handled under the Refund Policy.', 'ja': '返金は、返金ポリシーに従って取り扱います。',
        'ko': '환불은 ‘환불 규정’에 따라 처리합니다.', 'es': 'Los reembolsos se rigen por la Política de reembolsos.',
        'fr': 'Les remboursements sont régis par la Politique de remboursement.', 'de': 'Erstattungen richten sich nach den Erstattungsregeln.',
        'pt': 'Os reembolsos seguem a Política de Reembolso.', 'ru': 'Возврат денег производится по Правилам возврата.',
    },
    '账户信息：注册或免注册购买时填写的邮箱，以及经过加密处理的密码；': {
        'zh-TW': '帳號資訊：註冊或免註冊購買時填寫的電子郵件，以及經加密處理的密碼；',
        'en': 'Account information: the email address you sign up with or give when buying without an account, and an encrypted form of your password;',
        'ja': 'アカウント情報：会員登録時またはアカウントなしでのご購入時に入力されたメールアドレス、および暗号化処理されたパスワード',
        'ko': '계정 정보: 가입하거나 회원가입 없이 구매할 때 입력한 이메일, 암호화하여 처리한 비밀번호',
        'es': 'datos de la cuenta: el correo con el que te registras o que indicas al comprar sin cuenta, y tu contraseña, guardada cifrada;',
        'fr': 'informations de compte : l’adresse e-mail d’inscription ou celle indiquée lors d’un achat sans compte, et votre mot de passe sous forme chiffrée ;',
        'de': 'Kontodaten: die bei der Registrierung oder beim Kauf ohne Konto angegebene E-Mail-Adresse und Ihr verschlüsselt gespeichertes Passwort;',
        'pt': 'dados da conta: o e-mail de cadastro ou o informado em compras sem conta, e a sua senha, armazenada de forma criptografada;',
        'ru': 'данные аккаунта: адрес электронной почты, указанный при регистрации или при покупке без аккаунта, и пароль в зашифрованном виде;',
    },
    '订单信息：购买的配置或商品、租期、金额、支付方式和支付状态；': {
        'zh-TW': '訂單資訊：購買的規格或商品、租期、金額、付款方式與付款狀態；',
        'en': 'Order information: the configuration or product bought, term, amount, payment method and payment status;',
        'ja': '注文情報：ご購入の構成または商品、契約期間、金額、お支払い方法およびお支払い状況',
        'ko': '주문 정보: 구매한 구성 또는 상품, 임대 기간, 금액, 결제 수단, 결제 상태',
        'es': 'datos del pedido: la configuración o el producto comprado, el plazo, el importe, el método de pago y el estado del pago;',
        'fr': 'informations de commande : configuration ou produit acheté, durée, montant, mode et état du paiement ;',
        'de': 'Bestelldaten: gekaufte Konfiguration oder gekauftes Produkt, Laufzeit, Betrag, Zahlungsart und Zahlungsstatus;',
        'pt': 'dados do pedido: configuração ou produto comprado, prazo, valor, forma de pagamento e situação do pagamento;',
        'ru': 'данные заказа: купленная конфигурация или товар, срок, сумма, способ и статус оплаты;',
    },
    '邮件服务商：发送验证码和通知时，你的邮箱和邮件内容；': {
        'zh-TW': '電子郵件服務商：寄送驗證碼與通知時，您的電子郵件地址與郵件內容；',
        'en': 'Email service providers: your email address and the content of the message when we send codes and notifications;',
        'ja': 'メール配信事業者：確認コードやお知らせを送信する際の、お客様のメールアドレスとメールの内容',
        'ko': '이메일 서비스 업체: 인증 코드와 알림을 보낼 때의 이메일 주소와 메일 내용',
        'es': 'proveedores de correo electrónico: tu dirección y el contenido del mensaje cuando enviamos códigos y avisos;',
        'fr': 'prestataires d’e-mail : votre adresse et le contenu du message lorsque nous envoyons des codes et des notifications ;',
        'de': 'E-Mail-Dienstleister: Ihre E-Mail-Adresse und der Inhalt der Nachricht, wenn wir Codes und Benachrichtigungen versenden;',
        'pt': 'provedores de e-mail: o seu endereço e o conteúdo da mensagem quando enviamos códigos e avisos;',
        'ru': 'почтовые сервисы: ваш адрес и содержание письма, когда мы отправляем коды и уведомления;',
    },
    '人机验证服务：开启人机验证时，Cloudflare 会处理你的 IP 地址和浏览器信息，用于识别自动程序；': {
        'zh-TW': '人機驗證服務：啟用人機驗證時，Cloudflare 會處理您的 IP 位址與瀏覽器資訊，用於辨識自動程式；',
        'en': 'Bot check: when the human verification check is on, Cloudflare processes your IP address and browser information to tell people from automated programs;',
        'ja': 'ボット判定サービス：人による操作かどうかの確認を有効にしている場合に、自動プログラムを判別するために Cloudflare が処理する IP アドレスとブラウザの情報',
        'ko': '자동 입력 방지 서비스: 자동 입력 방지를 켜 둔 경우, 자동 프로그램을 가려내기 위해 Cloudflare가 처리하는 IP 주소와 브라우저 정보',
        'es': 'verificación antibots: cuando está activada, Cloudflare trata tu dirección IP y los datos de tu navegador para distinguir a las personas de los programas automáticos;',
        'fr': 'vérification anti-robots : lorsqu’elle est activée, Cloudflare traite votre adresse IP et les informations de votre navigateur pour distinguer les personnes des programmes automatisés ;',
        'de': 'Bot-Prüfung: Ist die Prüfung aktiviert, verarbeitet Cloudflare Ihre IP-Adresse und Browserdaten, um Menschen von automatisierten Programmen zu unterscheiden;',
        'pt': 'verificação anti-robô: quando está ativada, a Cloudflare trata o seu endereço IP e os dados do navegador para distinguir pessoas de programas automáticos;',
        'ru': 'проверка на робота: когда она включена, Cloudflare обрабатывает ваш IP-адрес и данные браузера, чтобы отличать людей от автоматических программ;',
    },
    '你可以在“我的设备”的账户设置中查看登录邮箱、修改密码。你也可以联系我们：': {
        'zh-TW': '您可在「我的設備」的帳號設定中查看登入用的電子郵件、修改密碼。您也可以與我們聯絡，以：',
        'en': 'You can see your sign-in email address and change your password in the account settings under My Devices. You can also contact us to:',
        'ja': 'ログイン用のメールアドレスの確認とパスワードの変更は、「マイデバイス」のアカウント設定から行えます。また、当社にご連絡いただくことで、次のことができます。',
        'ko': '‘내 기기’의 계정 설정에서 로그인 이메일을 확인하고 비밀번호를 변경할 수 있습니다. 또한 회사에 연락하여 다음을 요청할 수 있습니다.',
        'es': 'En los ajustes de la cuenta, dentro de «Mis equipos», puedes consultar tu correo de acceso y cambiar tu contraseña. También puedes escribirnos para:',
        'fr': 'Dans les réglages du compte, sous « Mes appareils », vous pouvez consulter votre adresse e-mail de connexion et modifier votre mot de passe. Vous pouvez aussi nous contacter pour :',
        'de': 'Ihre Anmelde-E-Mail-Adresse können Sie in den Kontoeinstellungen unter „Meine Geräte“ einsehen und Ihr Passwort dort ändern. Außerdem können Sie uns kontaktieren, um:',
        'pt': 'Nos ajustes da conta, em “Meus dispositivos”, você pode consultar o e-mail de acesso e alterar a senha. Também pode falar conosco para:',
        'ru': 'Посмотреть адрес почты для входа и изменить пароль можно в настройках аккаунта в разделе «Мои устройства». Вы также можете обратиться к нам, чтобы:',
    },
    '本规则适用于在本网站购买的设备租用、设备托管、AI 订阅代开通服务，以及单独销售的会员、礼品卡等数字商品。': {
        'zh-TW': '本規則適用於在本網站購買的設備租用、主機代管、AI 訂閱代辦開通服務，以及單獨銷售的會員、禮品卡等數位商品。',
        'en': 'This policy applies to device rental, device colocation and AI subscription setup bought on this website, and to digital goods sold on their own, such as plans and gift cards.',
        'ja': '本ポリシーは、本ウェブサイトで購入された機器レンタル、機器ハウジング、AIサブスクリプション開通代行の各サービス、ならびに単体で販売するプランやギフトカードなどのデジタル商品に適用されます。',
        'ko': '이 규정은 이 웹사이트에서 구매한 기기 임대, 기기 코로케이션, AI 구독 개통 대행 서비스와, 구독·기프트 카드 등 따로 판매하는 디지털 상품에 적용됩니다.',
        'es': 'Esta política se aplica al alquiler de equipos, al servicio de colocation y a la activación de suscripciones de IA contratados en este sitio web, así como a los productos digitales que se venden por separado, como planes y tarjetas regalo.',
        'fr': 'Cette politique s’applique à la location d’appareils, à la colocation d’appareils et à l’activation d’abonnements IA achetées sur ce site, ainsi qu’aux produits numériques vendus séparément, comme les abonnements et les cartes cadeaux.',
        'de': 'Diese Regeln gelten für Gerätemiete, Geräte-Colocation und die Einrichtung von KI-Abos, die über diese Website gebucht wurden, sowie für einzeln verkaufte digitale Produkte wie Abos und Guthabenkarten.',
        'pt': 'Esta política vale para o aluguel de equipamentos, o colocation de equipamentos e a ativação de assinaturas de IA contratados neste site, e também para os produtos digitais vendidos à parte, como planos e gift cards.',
        'ru': 'Эти правила распространяются на аренду устройств, колокацию устройств и подключение подписок на ИИ, оплаченные на этом сайте, а также на отдельно продаваемые цифровые товары — подписки, подарочные карты и т. п.',
    },
    '账号保障服务费跟随对应的订阅处理：订阅开通前取消的，全额退还；开通后，当期的保障服务费不予退还，已预付但尚未开始的后续月份全额退还。': {
        'zh-TW': '帳號保障服務費隨對應的訂閱一併處理：訂閱開通前取消者，全額退還；開通後，當期的保障服務費恕不退還，已預付但尚未開始的後續月份全額退還。',
        'en': 'The account guarantee fee follows its subscription: if you cancel before the subscription is activated, it is refunded in full; after activation, the fee for the current period is not refundable, and later months paid in advance that have not started are refunded in full.',
        'pt': 'O valor da garantia contra suspensão acompanha a respectiva assinatura: se você cancelar antes da ativação da assinatura, o reembolso é integral; depois da ativação, o valor do período em curso não é devolvido, e os meses seguintes pagos antecipadamente e ainda não iniciados são devolvidos integralmente.',
    },
    '7. 会员与礼品卡': {'zh-TW': '7. 會員與禮品卡'},
    '单独销售的会员、礼品卡等数字商品，交付后即可使用，退款规则与租用服务不同：': {
        'zh-TW': '單獨銷售的會員、禮品卡等數位商品，交付後即可使用，退款規則與租用服務不同：',
        'en': 'Plans, gift cards and other digital goods sold on their own can be used as soon as they are delivered, so they follow different rules from rentals:',
        'ja': '単体で販売するプランやギフトカードなどのデジタル商品は、お届け後すぐにご利用いただけるため、レンタルサービスとは異なる返金ルールが適用されます。',
        'ko': '따로 판매하는 구독, 기프트 카드 등 디지털 상품은 발송되는 즉시 사용할 수 있으므로 임대 서비스와 다른 환불 규정이 적용됩니다.',
        'es': 'Los planes, las tarjetas regalo y demás productos digitales que se venden por separado se pueden usar en cuanto se entregan, así que siguen reglas distintas a las del alquiler:',
        'fr': 'Les abonnements, cartes cadeaux et autres produits numériques vendus séparément sont utilisables dès leur livraison ; ils suivent donc des règles différentes de celles de la location :',
        'de': 'Einzeln verkaufte Abos, Guthabenkarten und andere digitale Produkte sind sofort nach der Lieferung nutzbar. Für sie gelten deshalb andere Regeln als für die Miete:',
        'pt': 'Planos, gift cards e outros produtos digitais vendidos à parte podem ser usados assim que são entregues, por isso seguem regras diferentes das do aluguel:',
        'ru': 'Подписки, подарочные карты и другие цифровые товары, которые продаются отдельно, можно использовать сразу после выдачи, поэтому для них действуют другие правила, чем для аренды:',
    },
    '兑换码只显示在订单页，不通过邮件发送。你在订单页点「显示兑换码」即视为已交付，之后不支持无理由退款；': {
        'zh-TW': '序號只顯示在訂單頁面，不透過電子郵件寄送。您在訂單頁面點選「顯示序號」即視為已交付，之後不接受無理由退款；',
    },
    '兑换码无法使用的，请尽快联系我们并提供订单号。经核实确属兑换码本身的问题，我们为你更换兑换码或全额退款；': {
        'zh-TW': '序號無法使用時，請盡快與我們聯絡並提供訂單編號。經查證確屬序號本身的問題，我們會為您更換序號或全額退款；',
    },
    '因你自己的原因无法使用的（例如账户与商品的适用范围不符、兑换码泄露给他人），不予退款。': {
        'zh-TW': '因您自身原因無法使用的（例如帳號與商品的適用範圍不符、序號外洩給他人），不予退款。',
    },
}

# Named strings. Only what changes; the rest stays as it was.
FAQ13 = {
    'zh-CN': ('单独购买的会员和礼品卡，在哪里查看？', '登录后在「我的设备」的「订单记录」里打开这笔订单，点「显示兑换码」查看。为了安全，兑换码不会通过邮件发送。没有现货的商品，到货后按付款先后发货，并发邮件通知你。没注册时下的单，用下单邮箱注册后就能看到。'),
    'zh-TW': ('單獨購買的會員和禮品卡，要在哪裡查看？', '登入後在「我的設備」的「訂單紀錄」裡打開這筆訂單，點「顯示序號」查看。為了安全，序號不會透過電子郵件寄送。缺貨的商品，到貨後依付款先後出貨，並寄信通知你。沒註冊時下的訂單，用下單信箱註冊後就能看到。'),
    'en': ('Where do I find a plan or gift card I bought on its own?', 'Sign in, open the order under My Devices → Order history and select Show codes. For your security, codes are never sent by email. If an item was out of stock, we deliver it in order of payment once stock arrives and email you. Ordered without an account? Sign up with the email you ordered with and the order will be there.'),
    'ja': ('単体で購入したプランやギフトカードはどこで確認できますか？', 'ログイン後、「マイデバイス」の「ご注文履歴」でご注文を開き、「コードを表示」を押してください。安全のため、コードをメールでお送りすることはありません。在庫切れの商品は、入荷しだいお支払い順にお届けし、メールでお知らせします。アカウントなしでご注文の場合は、ご注文時のメールアドレスで会員登録すると表示されます。'),
    'ko': ('따로 구매한 구독이나 기프트 카드는 어디에서 확인하나요?', '로그인한 뒤 ‘내 기기’의 ‘주문 내역’에서 주문을 열고 ‘코드 보기’를 누르세요. 안전을 위해 코드는 메일로 보내 드리지 않습니다. 재고가 없던 상품은 입고되면 결제 순서대로 발송하고 메일로 알려 드립니다. 회원가입 없이 주문하셨다면 주문할 때 쓴 이메일로 가입하시면 주문이 표시됩니다.'),
    'es': ('¿Dónde encuentro un plan o una tarjeta regalo que compré por separado?', 'Inicia sesión, abre el pedido en Mis equipos → Historial de pedidos y pulsa Mostrar códigos. Por seguridad, nunca enviamos los códigos por correo. Si el producto no tenía existencias, lo entregamos por orden de pago en cuanto llega y te avisamos por correo. ¿Compraste sin cuenta? Regístrate con el correo del pedido y lo verás ahí.'),
    'fr': ('Où retrouver un abonnement ou une carte cadeau acheté seul ?', 'Connectez-vous, ouvrez la commande dans Mes appareils → Historique des commandes et cliquez sur Afficher les codes. Pour votre sécurité, les codes ne sont jamais envoyés par e-mail. Si le produit était en rupture, nous le livrons par ordre de paiement dès réception et vous prévenons par e-mail. Vous avez commandé sans compte ? Créez un compte avec l’adresse utilisée pour la commande : elle y apparaîtra.'),
    'de': ('Wo finde ich ein Abo oder eine Guthabenkarte, die ich einzeln gekauft habe?', 'Melde dich an, öffne die Bestellung unter „Meine Geräte“ → „Bestellverlauf“ und klicke auf „Codes anzeigen“. Aus Sicherheitsgründen verschicken wir Codes nie per E-Mail. War ein Produkt nicht vorrätig, liefern wir es in der Reihenfolge der Zahlungen, sobald Nachschub da ist, und schicken dir eine E-Mail. Ohne Konto bestellt? Registriere dich mit der E-Mail-Adresse der Bestellung, dann findest du sie dort.'),
    'pt': ('Onde encontro um plano ou gift card que comprei à parte?', 'Entre na sua conta, abra o pedido em Meus dispositivos → Histórico de pedidos e clique em Mostrar códigos. Por segurança, os códigos nunca são enviados por e-mail. Se o produto estava sem estoque, entregamos por ordem de pagamento assim que chegar e avisamos você por e-mail. Comprou sem conta? Cadastre-se com o e-mail do pedido e ele vai aparecer lá.'),
    'ru': ('Где посмотреть подписку или подарочную карту, купленную отдельно?', 'Войдите в аккаунт, откройте заказ в разделе «Мои устройства» → «История заказов» и нажмите «Показать коды». Ради безопасности коды мы никогда не отправляем по почте. Если товара не было в наличии, мы выдадим его в порядке оплаты, как только он поступит, и сообщим по почте. Покупали без аккаунта? Зарегистрируйтесь с адресом, указанным в заказе, — и заказ появится там.'),
}

# shop page title for each name in site.config.json "shop": store / ai / claude
SHOP_TITLES = {
    'zh-CN': ('选购会员和礼品卡。', '选购 AI 会员。', '选购 Claude 会员。'),
    'zh-TW': ('選購會員和禮品卡。', '選購 AI 會員。', '選購 Claude 會員。'),
    'en': ('Shop plans and gift cards.', 'Shop AI plans.', 'Shop Claude plans.'),
    'ja': ('プランとギフトカードを選ぶ。', 'AI プランを選ぶ。', 'Claude プランを選ぶ。'),
    'ko': ('구독과 기프트 카드를 구매하세요.', 'AI 구독을 구매하세요.', 'Claude 구독을 구매하세요.'),
    'es': ('Compra planes y tarjetas regalo.', 'Compra planes de IA.', 'Compra planes de Claude.'),
    'fr': ('Achetez abonnements et cartes cadeaux.', 'Achetez un abonnement IA.', 'Achetez un abonnement Claude.'),
    'de': ('Abos und Guthabenkarten kaufen.', 'KI-Abos kaufen.', 'Claude-Abos kaufen.'),
    'pt': ('Compre planos e gift cards.', 'Compre planos de IA.', 'Compre planos do Claude.'),
    'ru': ('Купите подписку или подарочную карту.', 'Купите подписку на ИИ.', 'Купите подписку Claude.'),
}

GUARD = {   # the account guarantee: renamed where the old name was slang
    'zh-CN': {
        'order.guard_title': '账号保障',
        'order.guard_sub': '订阅期内账号被服务商停用，48 小时内免费换一个同档位的新账号。仅限在这台机器上写代码使用。',
        'order.guard_name': '{name}（含账号保障）',
        'faq.6.a': '下单时选好档位，订阅由我们直接在你租用的机器上开通，开通进度可以在「我的设备」里查看。订阅由对应的官方服务提供，使用时需遵守其用户条款。加购了账号保障的订阅，在订阅期内账号被服务商停用的，我们 48 小时内免费换一个同档位的新账号。账号保障只保障在本机上写代码的正常使用：在其他设备上登录、蒸馏、越狱等违规用法，以及与写代码无关的使用，都不在保障范围内。',
        'faq.10.a': '在下单页的订单摘要里填写折扣码，点「使用」就能看到优惠后的金额。折扣码只抵扣机器租金，不抵扣 AI 订阅和账号保障，每个订单只能用一个。',
        'dev_f_ai': 'AI 订阅，选填。每一项写 <mono>provider</mono>（<mono>gpt</mono>、<mono>claude</mono> 或 <mono>gemini</mono>）、<mono>tier</mono>（档位，从 1 开始）和 <mono>ban_protection</mono>（是否加购账号保障）。',
    },
    'zh-TW': {
        'order.guard_title': '帳號保障',
        'order.guard_sub': '訂閱期間帳號被服務商停用，48 小時內免費換一個同方案的新帳號。僅限在這台機器上寫程式使用。',
        'order.guard_name': '{name}（含帳號保障）',
        'faq.6.a': '下單時選好方案，訂閱會由我們直接在你租用的機器上開通，進度可以在「我的設備」查看。訂閱由各家官方服務提供，使用時須遵守其使用條款。加購帳號保障的訂閱，若在訂閱期間帳號被服務商停用，我們會在 48 小時內免費換一個同方案的新帳號。帳號保障僅保障在本機上寫程式的正常使用：在其他裝置上登入、蒸餾、越獄等違規用法，以及與寫程式無關的使用，都不在保障範圍內。',
        'faq.10.a': '在下單頁的訂單摘要填入折扣碼，按「使用」就能看到折扣後的金額。折扣碼只折抵機器租金，不折抵 AI 訂閱和帳號保障，每筆訂單只能用一組。',
        'dev_f_ai': 'AI 訂閱，選填。每一項寫 <mono>provider</mono>（<mono>gpt</mono>、<mono>claude</mono> 或 <mono>gemini</mono>）、<mono>tier</mono>（方案，從 1 開始）和 <mono>ban_protection</mono>（是否加購帳號保障）。',
    },
    'en': {
        'order.guard_title': 'Account guarantee',
        'order.guard_sub': 'If the provider suspends the account during your subscription, we replace it free within 48 hours with one on the same tier. For coding on this machine only.',
        'order.guard_name': '{name} with account guarantee',
        'faq.6.a': 'Pick a tier when you order, and we activate the subscription directly on the Mac you rent. You can follow its status under My Devices. The subscription is provided by the official service and is subject to its terms of use. If you added the account guarantee and the provider suspends the account during your subscription, we replace it free within 48 hours with a new one on the same tier. The guarantee covers only normal coding use on this machine: signing in on other devices, distillation, jailbreaking and other policy violations, and non-coding work are not covered.',
        'faq.10.a': 'Enter it in the order summary on the configuration page and click Apply to see the discounted total. Discount codes apply to the machine rent only, not to AI subscriptions or the account guarantee, and you can use one code per order.',
        'dev_f_ai': 'AI subscriptions, optional. Each item has <mono>provider</mono> (<mono>gpt</mono>, <mono>claude</mono> or <mono>gemini</mono>), <mono>tier</mono> (counting from 1) and <mono>ban_protection</mono> (whether to add the account guarantee).',
    },
    'pt': {
        'order.guard_title': 'Garantia contra suspensão',
        'order.guard_sub': 'Se o fornecedor suspender a conta durante a assinatura, enviamos outra do mesmo plano sem custo em até 48 horas. Só para programar neste equipamento.',
        'order.guard_name': '{name} com garantia contra suspensão',
        'faq.6.a': 'Você escolhe o plano ao fazer o pedido, e nós ativamos a assinatura direto no Mac que você aluga. O andamento aparece em “Meus dispositivos”. A assinatura é fornecida pelo respectivo serviço oficial e está sujeita aos termos de uso dele. Se você incluiu a garantia contra suspensão e o fornecedor suspender a conta durante a assinatura, enviamos outra do mesmo plano sem custo em até 48 horas. A garantia cobre apenas o uso normal para programar neste equipamento: entrar em outros dispositivos, destilação, jailbreak e outros usos proibidos, além de qualquer trabalho que não seja de programação, ficam de fora.',
        'faq.10.a': 'Digite o cupom no resumo do pedido, na página de configuração, e clique em “Aplicar” para ver o total com desconto. O cupom vale só para o aluguel da máquina, não para as assinaturas de IA nem para a garantia contra suspensão, e cada pedido aceita um cupom.',
        'dev_f_ai': 'Assinaturas de IA, opcional. Cada item leva <mono>provider</mono> (<mono>gpt</mono>, <mono>claude</mono> ou <mono>gemini</mono>), <mono>tier</mono> (plano, a partir de 1) e <mono>ban_protection</mono> (garantia contra suspensão).',
    },
}

NAMED = {
    'zh-CN': {
        'shop.store.name': '会员与礼品卡', 'shop.store.orders': '会员与礼品卡订单',
        'meta.shop_store.title': '会员与礼品卡：付款后自动发货 – macyun',
        'meta.shop_store.desc': '不用租 Mac，也能单独购买会员和礼品卡。有现货的付款后立即发货，没货也能先下单，到货后按付款先后发货。支持支付宝和 USDT 付款，不用注册也能买。',
        'cards.st_pre': '预定', 'cards.st_pre_long': '预定，最晚 {h} 小时内发货', 'cards.ship_pre': '预定，最晚 {h} 小时内发货',
        'cards.sample_how1': '付款后，在订单页查看兑换码。', 'cards.step_view': '查看兑换码',
        'cards.sub_sent': '兑换码已经准备好，可以在下面查看。', 'cards.sub_shown': '兑换码在下面，请尽快使用。',
        'cards.codes_note': '如果兑换码无法使用，请联系客服并提供订单号。', 'cards.reveal': '显示兑换码', 'cards.card_view_codes': '查看兑换码',
        'gorder.gsub_card': '用 {email} 注册（已有账户直接登录），就能在订单页查看兑换码。', 'gorder.gstep_claim': '注册后查看',
        'gorder.gfoot': '注册时会给这个邮箱发验证码，所以只有收得到这个邮箱的人才能查看订单。邮箱填错了？请联系客服。',
        'meta.terms.desc': 'macyun 服务条款：Mac mini 与 Mac Studio 租用、设备托管、AI 订阅代开通，以及会员与礼品卡的购买规则，包括账户、付款、交付、续费和使用规范。',
        'meta.refund.desc': 'macyun 退款规则：设备租用、设备托管、AI 订阅，以及会员与礼品卡各自的退款条件与办理方式。',
    },
    'zh-TW': {
        'shop.store.name': '會員與禮品卡', 'shop.store.orders': '會員與禮品卡訂單',
        'meta.shop_store.title': '會員與禮品卡：付款後自動出貨 – macyun',
        'meta.shop_store.desc': '不用租 Mac，也能單獨購買會員和禮品卡。有現貨的付款後立即出貨，缺貨也能先下單，到貨後依付款先後出貨。支援支付寶和 USDT 付款，不用註冊也能買。',
        'gorder.gstep_claim': '註冊後查看',
        'gorder.gfoot': '註冊時會寄驗證碼到這個信箱，所以只有收得到這個信箱的人才能查看訂單。信箱填錯了？請聯絡客服。',
        'cards.sample_region': '僅限美國區帳號', 'cards.sample_region_eu': '僅限歐元區帳號',
        'meta.terms.desc': 'macyun 服務條款：Mac mini 與 Mac Studio 租用、主機代管、AI 訂閱代辦開通，以及會員與禮品卡的購買規則，包括帳號、付款、交付、續約與使用規範。',
        'meta.refund.desc': 'macyun 退款規則：設備租用、主機代管、AI 訂閱，以及會員與禮品卡各自的退款條件與辦理方式。',
    },
    'en': {
        'meta.terms.desc': 'Terms for macyun Mac mini and Mac Studio rental, colocation, AI subscription setup, and plans and gift cards: accounts, payment, delivery, renewal and acceptable use.',
        'meta.refund.desc': 'When macyun refunds rentals, colocation, AI subscriptions, and plans and gift cards: the conditions for each and how to apply.',
    },
    'ja': {
        'cards.sample_region': '米国アカウント専用', 'cards.sample_region_eu': 'ユーロ圏アカウント専用',
        'meta.terms.desc': 'macyunの利用規約。Mac mini・Mac Studioのレンタル、機器ハウジング、AIサブスクリプションの開通代行、プランやギフトカードのご購入について、アカウント、お支払い、納品、更新、利用上のルールを定めています。',
        'meta.refund.desc': 'macyunの返金ポリシー。機器レンタル、ハウジング、AIサブスクリプション、プランやギフトカードそれぞれの返金条件と申請方法。',
    },
    'ko': {
        'cards.sample_region': '미국 계정 전용', 'cards.sample_region_eu': '유로존 계정 전용',
        'meta.terms.desc': 'macyun 이용약관: Mac mini·Mac Studio 임대, 기기 코로케이션, AI 구독 개통 대행, 구독·기프트 카드 구매에 관한 계정, 결제, 전달, 연장, 이용 수칙.',
        'meta.refund.desc': 'macyun 환불 규정: 기기 임대, 코로케이션, AI 구독, 구독·기프트 카드 각각의 환불 조건과 신청 방법.',
    },
    'es': {
        'cards.sample_region': 'Solo cuentas de EE. UU.', 'cards.sample_region_eu': 'Solo cuentas de la zona euro',
        'meta.terms.desc': 'Condiciones de macyun para el alquiler de Mac mini y Mac Studio, el colocation, la activación de suscripciones de IA y la compra de planes y tarjetas regalo: cuenta, pagos, entrega, renovación y uso permitido.',
        'meta.refund.desc': 'Cuándo reembolsa macyun el alquiler, el colocation, las suscripciones de IA y los planes y tarjetas regalo: condiciones de cada caso y cómo solicitarlo.',
    },
    'fr': {
        'cards.sample_region': 'Comptes américains uniquement', 'cards.sample_region_eu': 'Comptes de la zone euro uniquement',
        'meta.terms.desc': 'Conditions de macyun pour la location de Mac mini et Mac Studio, la colocation, l’activation d’abonnements IA et l’achat d’abonnements et de cartes cadeaux : compte, paiement, livraison, renouvellement, usage.',
        'meta.refund.desc': 'Quand macyun rembourse la location, la colocation, les abonnements IA, les abonnements et les cartes cadeaux : conditions de chaque cas et démarche à suivre.',
    },
    'de': {
        'cards.sample_region': 'Nur für US-Konten', 'cards.sample_region_eu': 'Nur für Konten im Euroraum',
        'meta.terms.desc': 'Bedingungen von macyun für die Miete von Mac mini und Mac Studio, Colocation, die Einrichtung von KI-Abos sowie den Kauf von Abos und Guthabenkarten: Konto, Zahlung, Lieferung, Verlängerung, Nutzung.',
        'meta.refund.desc': 'Wann macyun Miete, Colocation, KI-Abos sowie Abos und Guthabenkarten erstattet: die Bedingungen für jeden Fall und wie du sie beantragst.',
    },
    'pt': {
        'cards.sample_region': 'Só para contas dos EUA', 'cards.sample_region_eu': 'Só para contas da zona do euro',
        'meta.terms.desc': 'Termos da macyun para aluguel de Mac mini e Mac Studio, colocation, ativação de assinaturas de IA e compra de planos e gift cards: conta, pagamento, entrega, renovação e uso permitido.',
        'meta.refund.desc': 'Quando a macyun reembolsa aluguel, colocation, assinaturas de IA, planos e gift cards: as condições de cada caso e como solicitar.',
    },
    'ru': {
        'cards.sample_region': 'Только для аккаунтов США', 'cards.sample_region_eu': 'Только для аккаунтов еврозоны',
        'meta.terms.desc': 'Условия macyun для аренды Mac mini и Mac Studio, колокации, подключения подписок на ИИ и покупки подписок и подарочных карт: аккаунт, оплата, выдача, продление и правила использования.',
        'meta.refund.desc': 'Когда macyun возвращает деньги за аренду, колокацию, подписки на ИИ, подписки и подарочные карты: условия для каждого случая и порядок подачи заявки.',
    },
}

# Fixes to single translations, by the Chinese text of the line (wording that read badly in that language)
FIX = {
    '不用租 Mac，也能单独购买。': {'en': 'Sold on their own. No Mac rental needed.'},
    '柬埔寨金边机房里的物理机，不是虚拟机。每台云 Mac 都配独享家庭宽带和独立 IP，可以当作你自己的 Mac 云服务器。': {
        'de': 'Echte physische Macs in einem Rechenzentrum in Phnom Penh (Kambodscha), keine virtuellen Maschinen. Jeder Cloud-Mac hat einen eigenen Privatkunden-Breitbandanschluss und eine dedizierte IP – dein eigener Mac-Cloud-Server.',
    },
    '每台机器单独一条线路、一个地址，不与别人共用。': {'ru': 'У каждой машины своя линия и свой адрес, и ни с кем они не делятся.'},
    '本页商品由 macyun 销售。macyun 是独立商家，不是任何品牌的官方销售渠道；品牌名称和商标归各自所有者所有，例如 Claude 是 Anthropic 的商标。购买前请确认商品的适用范围与你的账户一致。': {
        'fr': 'Les produits de cette page sont vendus par macyun. macyun est un vendeur indépendant et n’est le canal de vente officiel d’aucune marque. Les noms de marque et marques déposées appartiennent à leurs propriétaires respectifs ; par exemple, Claude est une marque d’Anthropic. Avant d’acheter, vérifiez que le produit est compatible avec votre compte.',
        'de': 'Die Produkte auf dieser Seite verkauft macyun. macyun ist ein unabhängiger Händler und kein offizieller Vertriebskanal irgendeiner Marke. Markennamen und Marken gehören ihren jeweiligen Inhabern; Claude zum Beispiel ist eine Marke von Anthropic. Prüfe vor dem Kauf, ob das Produkt zu deinem Konto passt.',
    },
}


def _read(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8').read().split('\n'):
            if line and not line.startswith('#') and ' ' in line:
                k, v = line.split(' ', 1)
                out[k] = v
    return out


def main():
    d = l10n_apply.DIR
    master = {v: k for k, v in _read(os.path.join(d, 'master.tsv')).items()}
    legal = {v: k for k, v in _read(os.path.join(d, 'master.legal.tsv')).items()}
    zh_named = {}
    for lang in ['zh-CN'] + LANGS:
        named = dict(NAMED.get(lang, {}))
        named.update(GUARD.get(lang, {}))
        q, a = FAQ13[lang]
        named.update({'faq.13.q': q, 'faq.13.a': a})
        for preset, title in zip(('store', 'ai', 'claude'), SHOP_TITLES[lang]):
            named['shop.%s.title' % preset] = title
        e = {'@' + k: v for k, v in named.items()}
        lg = {}
        if lang != 'zh-CN':
            have = _read(os.path.join(d, lang + '.tsv'))
            have_l = _read(os.path.join(d, lang + '.legal.tsv'))
            for table, keys, tr, out in ((SEG, master, have, e), (LEGAL, legal, have_l, lg)):
                for zh, old in CARRY.items():
                    if zh in keys and old in keys and zh not in table and keys[old] in tr:
                        out[keys[zh]] = tr[keys[old]]
                for zh, by_lang in table.items():
                    if zh not in keys:
                        raise SystemExit('not in master (run build.py first): ' + zh[:40])
                    if lang in by_lang:
                        out[keys[zh]] = by_lang[lang]
                    elif zh in CARRY and keys.get(CARRY[zh]) in tr:
                        out[keys[zh]] = tr[keys[CARRY[zh]]]
            for zh, by_lang in FIX.items():
                if lang in by_lang:
                    e[master[zh]] = by_lang[lang]
        l10n_apply.write(os.path.join(d, lang + '.tsv'), e, HEAD)
        if lg:
            lg.update({k: v for k, v in l10n_apply.headings(lang).items() if k not in lg})
            l10n_apply.write(os.path.join(d, lang + '.legal.tsv'), lg, HEAD)
        print(lang, len(e), 'strings,', len(lg), 'legal')


if __name__ == '__main__':
    main()
