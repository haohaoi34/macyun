# The price page (/pricing/, 2026-12) and its footer link, in ten languages. Amounts come from tools/prices.json through
# pricing_script.js; the words around them are numbered text of the template (sitepkg/landing.py) and the named strings
# @price.* and @pricefaq.* below. Run after the template text has been numbered (build.py), then rebuild:
#   python3 l10n_pricing.py && python3 site_build.py
# The refund and payment wording follows the refund rules and the terms; [无理由退款时限] is the refund-window fact of biz.py.
import os
import l10n_apply
from l10n_review import _read

HEAD = 'pricing page (2026-12)'
LANGS = ['zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru']


def t(*texts):
    return dict(zip(LANGS, texts))


def n(zh, *texts):
    return dict(zip(['zh-CN'] + LANGS, (zh,) + texts))


SEG = {
    '价格': t('價格', 'Pricing', '料金', '가격', 'Precios', 'Tarifs', 'Preise', 'Preços', 'Цены'),
    'Mac 租用价格': t('Mac 租用價格', 'Mac Rental Pricing', 'Mac のレンタル料金', 'Mac 임대 가격', 'Precios de alquiler de Mac', 'Prix de location des Mac',
                    'Mac-Mietpreise', 'Preços de aluguel de Mac', 'Цены на аренду Mac'),
    '按月租用整台实体 Mac，电费、宽带和独立 IP 全含，不另外收费。租得越久，每月越便宜。': t(
        '按月租用整台實體 Mac，電費、寬頻和獨立 IP 全包，不另外收費。租得越久，每月越便宜。',
        'Rent a whole physical Mac by the month, with power, broadband and a dedicated IP included at no extra charge. The longer you rent, the less you pay each month.',
        '物理的な Mac を1台まるごと月単位でレンタル。電気代、回線、専用 IP は込みで、追加料金はありません。長く借りるほど、月あたりは安くなります。',
        '물리 Mac 한 대를 월 단위로 빌리세요. 전기 요금, 인터넷, 전용 IP가 포함되어 추가 요금이 없습니다. 오래 빌릴수록 월 요금이 낮아집니다.',
        'Alquila un Mac físico completo por meses, con electricidad, banda ancha e IP dedicada incluidas sin coste extra. Cuanto más tiempo, menos pagas al mes.',
        'Louez un Mac physique entier au mois, électricité, ligne et IP dédiée comprises, sans supplément. Plus la durée est longue, moins vous payez par mois.',
        'Miete einen ganzen physischen Mac pro Monat – Strom, Anschluss und eigene IP inklusive, ohne Aufpreis. Je länger du mietest, desto weniger zahlst du im Monat.',
        'Alugue um Mac físico inteiro por mês, com energia, banda larga e IP dedicado incluídos sem custo extra. Quanto mais tempo, menos você paga por mês.',
        'Аренда целого физического Mac помесячно: электричество, канал и выделенный IP включены без доплат. Чем дольше срок, тем ниже цена в месяц.'),
    '每款芯片的起步价。': t('每款晶片的起步價。', 'Starting price of each chip.', 'チップごとの最低料金。', '칩별 시작 가격.', 'Precio de partida de cada chip.',
                         'Prix de départ de chaque puce.', 'Einstiegspreis je Chip.', 'Preço inicial de cada chip.', 'Стартовая цена каждого чипа.'),
    '下面是基础配置的月租。内存、硬盘和处理器版本可以在选配页调整。': t(
        '以下是基本規格的月租。記憶體、硬碟和處理器版本可以在自訂規格頁調整。',
        'These are the monthly prices of the base configurations. You can change memory, storage and processor version on the configuration page.',
        '基本構成の月額料金です。メモリ、ストレージ、プロセッサのバージョンはカスタマイズページで変更できます。',
        '기본 구성의 월 요금입니다. 메모리, 저장 공간, 프로세서 버전은 구성 페이지에서 바꿀 수 있습니다.',
        'Estos son los precios mensuales de las configuraciones base. Memoria, disco y versión del procesador se cambian en la página de configuración.',
        'Voici les prix mensuels des configurations de base. Mémoire, stockage et version du processeur se modifient sur la page de configuration.',
        'Das sind die Monatspreise der Grundkonfigurationen. Arbeitsspeicher, SSD und Prozessorversion änderst du auf der Konfigurationsseite.',
        'Estes são os preços mensais das configurações básicas. Memória, disco e versão do processador mudam na página de configuração.',
        'Это месячные цены базовых конфигураций. Память, накопитель и версию процессора можно изменить на странице конфигурации.'),
    '租得越久越便宜。': t('租得越久越便宜。', 'The longer you rent, the less you pay.', '長く借りるほどお得に。', '오래 빌릴수록 저렴해요.', 'Cuanto más tiempo, más barato.',
                       'Plus c’est long, moins c’est cher.', 'Je länger, desto günstiger.', 'Quanto mais tempo, mais barato.', 'Чем дольше, тем дешевле.'),
    '季付 95 折，半年付 9 折，年付 85 折。折扣对整台机器的租金生效，内存和硬盘的加价也一起打折。': t(
        '季繳 95 折，半年繳 9 折，年繳 85 折。折扣適用於整台機器的租金，記憶體和硬碟的加價也一起打折。',
        '5% off for 3 months, 10% off for 6 months and 15% off for 12 months. The discount applies to the whole machine’s rent, memory and storage upgrades included.',
        '3か月払いは5%、6か月払いは10%、年払いは15%の割引。割引はマシンの料金全体にかかり、メモリやストレージの追加分も対象です。',
        '분기 결제 5%, 반기 결제 10%, 연 결제 15% 할인. 할인은 기기 임대료 전체에 적용되며 메모리와 저장 공간 추가 비용도 포함됩니다.',
        'Un 5 % pagando trimestralmente, un 10 % semestralmente y un 15 % anualmente. El descuento se aplica a todo el alquiler de la máquina, ampliaciones de memoria y disco incluidas.',
        '5 % au trimestre, 10 % au semestre et 15 % à l’année. La remise porte sur tout le loyer de la machine, options de mémoire et de stockage comprises.',
        '5 % bei 3 Monaten, 10 % bei 6 Monaten und 15 % bei 12 Monaten. Der Rabatt gilt für die gesamte Miete der Maschine, Upgrades bei Arbeitsspeicher und SSD eingeschlossen.',
        '5% no trimestral, 10% no semestral e 15% no anual. O desconto vale para todo o aluguel da máquina, incluindo os upgrades de memória e disco.',
        'За квартал скидка 5 %, за полгода — 10 %, за год — 15 %. Скидка действует на всю аренду машины, включая доплату за память и накопитель.'),
    '芯片': t('晶片', 'Chip', 'チップ', '칩', 'Chip', 'Puce', 'Chip', 'Chip', 'Чип'),
    '表中是各芯片基础配置折合每月的价格，按所选租期一次付清。': t(
        '表中是各晶片基本規格折合每月的價格，依所選租期一次付清。',
        'Prices are per month for each chip’s base configuration. You pay for the chosen term up front.',
        '表は各チップの基本構成を月あたりに換算した料金です。選んだ期間の分を一括でお支払いいただきます。',
        '표는 칩별 기본 구성을 월 단위로 환산한 가격이며, 선택한 기간만큼 한 번에 결제합니다.',
        'Precios por mes de la configuración base de cada chip. El plazo elegido se paga por adelantado.',
        'Prix mensuels de la configuration de base de chaque puce. La durée choisie se paie d’avance.',
        'Preise pro Monat für die Grundkonfiguration jedes Chips. Die gewählte Laufzeit zahlst du im Voraus.',
        'Preços por mês da configuração básica de cada chip. O prazo escolhido é pago adiantado.',
        'Цены в пересчёте на месяц для базовой конфигурации каждого чипа. Выбранный срок оплачивается сразу.'),
    '升级的价格。': t('升級的價格。', 'Upgrade prices.', 'アップグレードの料金。', '업그레이드 가격.', 'Precios de las ampliaciones.', 'Prix des options.', 'Preise für Upgrades.',
                   'Preços dos upgrades.', 'Цены на апгрейды.'),
    '在基础配置上加内存、加硬盘，或换核心更多的处理器版本，每月的加价如下。': t(
        '在基本規格上加記憶體、加硬碟，或換核心更多的處理器版本，每月的加價如下。',
        'What it costs per month to add memory or storage to the base configuration, or to choose a processor version with more cores.',
        '基本構成にメモリやストレージを追加したり、コア数の多いプロセッサに変えたりする場合の、月あたりの追加料金です。',
        '기본 구성에 메모리나 저장 공간을 추가하거나 코어가 더 많은 프로세서로 바꿀 때의 월 추가 요금입니다.',
        'Lo que cuesta al mes añadir memoria o disco a la configuración base, o elegir una versión del procesador con más núcleos.',
        'Ce que coûte par mois l’ajout de mémoire ou de stockage à la configuration de base, ou le choix d’un processeur avec plus de cœurs.',
        'So viel kostet es pro Monat, der Grundkonfiguration mehr Arbeitsspeicher oder SSD hinzuzufügen oder eine Prozessorversion mit mehr Kernen zu wählen.',
        'Quanto custa por mês acrescentar memória ou disco à configuração básica, ou escolher uma versão do processador com mais núcleos.',
        'Сколько в месяц стоит добавить память или накопитель к базовой конфигурации или выбрать процессор с большим числом ядер.'),
    '加价按月计，和机器租金一起享受租期折扣。标 * 的内存只能搭配指定的处理器版本，可选的组合以选配页为准。': t(
        '加價按月計，和機器租金一起享有租期折扣。標 * 的記憶體只能搭配指定的處理器版本，可選的組合以自訂規格頁為準。',
        'Upgrades are charged per month and get the same term discount as the rent. Memory marked * only comes with a specific processor version; the configuration page shows which combinations are available.',
        '追加料金は月額で、マシン料金と同じ期間割引が適用されます。* の付いたメモリは特定のプロセッサとの組み合わせに限られます。選べる組み合わせはカスタマイズページの表示に従います。',
        '추가 요금은 월 단위이며 임대료와 똑같이 기간 할인이 적용됩니다. *가 붙은 메모리는 특정 프로세서 버전과만 조합할 수 있으며, 가능한 조합은 구성 페이지를 기준으로 합니다.',
        'Las ampliaciones se cobran al mes y tienen el mismo descuento por plazo que el alquiler. La memoria marcada con * solo va con una versión concreta del procesador; las combinaciones posibles son las de la página de configuración.',
        'Les options sont facturées au mois et bénéficient de la même remise selon la durée que le loyer. La mémoire marquée * n’existe qu’avec une version précise du processeur ; les combinaisons possibles sont celles de la page de configuration.',
        'Upgrades werden monatlich berechnet und bekommen denselben Laufzeitrabatt wie die Miete. Mit * markierter Arbeitsspeicher gibt es nur mit einer bestimmten Prozessorversion; welche Kombinationen möglich sind, zeigt die Konfigurationsseite.',
        'Os upgrades são cobrados por mês e têm o mesmo desconto por prazo que o aluguel. A memória marcada com * só vem com uma versão específica do processador; as combinações possíveis são as da página de configuração.',
        'Доплаты начисляются помесячно, и на них действует та же скидка за срок, что и на аренду. Память со звёздочкой (*) доступна только с определённой версией процессора; допустимые сочетания — на странице конфигурации.'),
    '月租里包含什么。': t('月租裡包含什麼。', 'What the rent includes.', '月額料金に含まれるもの。', '월 요금에 포함된 것.', 'Qué incluye el alquiler.', 'Ce que comprend le loyer.',
                       'Was die Miete enthält.', 'O que o aluguel inclui.', 'Что входит в аренду.'),
    '下面这些都在月租里，不另外收费。': t(
        '以下這些都在月租裡，不另外收費。', 'All of this is in the monthly rent, at no extra charge.', '次のものはすべて月額料金に含まれ、追加料金はかかりません。',
        '아래 항목은 모두 월 요금에 포함되어 있어 추가 요금이 없습니다.', 'Todo esto va incluido en el alquiler mensual, sin coste extra.',
        'Tout ceci est compris dans le loyer mensuel, sans supplément.', 'All das steckt in der Monatsmiete, ohne Aufpreis.',
        'Tudo isto está no aluguel mensal, sem custo extra.', 'Всё это входит в месячную аренду без доплат.'),
    '整台实体机': t('整台實體機', 'A whole physical machine', '物理マシンを1台まるごと', '물리 기기 한 대 전체', 'Una máquina física completa', 'Une machine physique entière',
                 'Eine ganze physische Maschine', 'Uma máquina física inteira', 'Целая физическая машина'),
    '整台 Mac 只给你用，不做虚拟化，处理器、内存和硬盘都不和别人共享。': t(
        '整台 Mac 只給你用，不做虛擬化，處理器、記憶體和硬碟都不和別人共享。',
        'The whole Mac is yours, with no virtualization: the processor, memory and drive aren’t shared with anyone.',
        'Mac は1台まるごとお客様専用で、仮想化はしません。プロセッサ、メモリ、ストレージを誰とも共有しません。',
        'Mac 한 대를 통째로 혼자 쓰며 가상화하지 않습니다. 프로세서, 메모리, 저장 공간을 다른 사람과 공유하지 않습니다.',
        'El Mac entero es tuyo, sin virtualización: el procesador, la memoria y el disco no se comparten con nadie.',
        'Le Mac entier est à vous, sans virtualisation : processeur, mémoire et disque ne sont partagés avec personne.',
        'Der ganze Mac gehört dir, ohne Virtualisierung: Prozessor, Arbeitsspeicher und SSD teilst du mit niemandem.',
        'O Mac inteiro é seu, sem virtualização: processador, memória e disco não são compartilhados com ninguém.',
        'Весь Mac ваш, без виртуализации: процессор, память и накопитель ни с кем не делятся.'),
    '每台单独一条金边本地的千兆家庭宽带，配一个独立 IP。': t(
        '每台單獨一條金邊本地的 1G 家用寬頻，配一個獨立 IP。', 'Each Mac has its own local gigabit residential line in Phnom Penh and a dedicated IP.',
        '1台ごとにプノンペンのギガビット家庭用回線を1本と、専用 IP を1つ用意します。', '기기마다 프놈펜 현지의 기가 가정용 인터넷 회선 하나와 전용 IP 하나가 있습니다.',
        'Cada Mac tiene su propia línea residencial de 1 Gbps en Phnom Penh y una IP dedicada.', 'Chaque Mac a sa propre ligne résidentielle à 1 Gbit/s à Phnom Penh et une IP dédiée.',
        'Jeder Mac hat einen eigenen Gigabit-Privatkundenanschluss in Phnom Penh und eine eigene IP.', 'Cada Mac tem sua própria linha residencial de 1 Gbps em Phnom Penh e um IP dedicado.',
        'У каждого Mac свой гигабитный домашний канал в Пномпене и выделенный IP.'),
    '电费和网络': t('電費和網路', 'Power and network', '電気代とネットワーク', '전기 요금과 네트워크', 'Electricidad y red', 'Électricité et réseau', 'Strom und Netzwerk',
                 'Energia e rede', 'Электричество и сеть'),
    '月租就是全部费用，电费和网络不另外收取。': t(
        '月租就是全部費用，電費和網路不另外收取。', 'The rent is the whole cost; power and network aren’t charged separately.',
        '月額料金がすべてで、電気代とネットワーク費用は別途かかりません。', '월 요금이 전부이며 전기 요금과 네트워크 비용은 따로 받지 않습니다.',
        'El alquiler es el coste total: la electricidad y la red no se cobran aparte.', 'Le loyer est le coût total : électricité et réseau ne sont pas facturés en plus.',
        'Die Miete ist alles: Strom und Netzwerk werden nicht extra berechnet.', 'O aluguel é o custo total: energia e rede não são cobradas à parte.',
        'Аренда — это вся стоимость: электричество и сеть отдельно не оплачиваются.'),
    '机房运维': t('機房維運', 'Data center operations', 'データセンターの運用', '데이터센터 운영', 'Operación del centro de datos', 'Exploitation du datacenter',
               'Betrieb im Rechenzentrum', 'Operação do data center', 'Обслуживание в дата-центре'),
    '断电恢复、死机重启和硬件故障换机，都由我们处理。': t(
        '斷電恢復、當機重新啟動和硬體故障換機，都由我們處理。', 'We handle power restoration, reboots after a freeze and replacements for hardware faults.',
        '停電からの復旧、フリーズ時の再起動、故障時のマシン交換は当社が対応します。', '정전 후 복구, 멈춤 시 재시작, 하드웨어 고장 시 교체는 저희가 처리합니다.',
        'Nos encargamos de recuperar el equipo tras un corte de luz, reiniciarlo si se cuelga y cambiarlo si falla el hardware.',
        'Nous gérons la remise en route après coupure, le redémarrage en cas de blocage et le remplacement en cas de panne matérielle.',
        'Wiederanlauf nach Stromausfall, Neustart bei Absturz und Austausch bei Hardwaredefekt übernehmen wir.',
        'Cuidamos da recuperação após queda de energia, da reinicialização em travamentos e da troca em falhas de hardware.',
        'Восстановление после отключения питания, перезагрузку при зависании и замену при поломке берём на себя.'),
    '其他服务的价格。': t('其他服務的價格。', 'Prices of our other services.', 'その他のサービスの料金。', '다른 서비스 가격.', 'Precios de otros servicios.',
                       'Prix des autres services.', 'Preise der anderen Leistungen.', 'Preços de outros serviços.', 'Цены на другие услуги.'),
    '设备托管、AI 订阅和 Claude 商品，价格都在这里。': t(
        '主機代管、AI 訂閱和 Claude 商品，價格都在這裡。', 'Colocation, AI subscriptions and Claude products, all in one place.',
        'ハウジング、AI サブスクリプション、Claude 関連商品の料金はこちら。', '코로케이션, AI 구독, Claude 상품 가격을 한곳에 모았습니다.',
        'Colocation, suscripciones de IA y productos de Claude, todo aquí.', 'Colocation, abonnements IA et produits Claude, tout est ici.',
        'Colocation, KI-Abos und Claude-Produkte – alles hier.', 'Colocation, assinaturas de IA e produtos do Claude, tudo aqui.',
        'Колокация, подписки на ИИ и товары Claude — всё здесь.'),
    '宽带、独立 IP 和电费全含。': t('寬頻、獨立 IP 和電費全包。', 'Broadband, dedicated IP and power included.', '回線、専用 IP、電気代込み。', '인터넷, 전용 IP, 전기 요금 포함.',
                              'Banda ancha, IP dedicada y electricidad incluidas.', 'Ligne, IP dédiée et électricité comprises.', 'Anschluss, eigene IP und Strom inklusive.',
                              'Banda larga, IP dedicado e energia incluídos.', 'Канал, выделенный IP и электричество включены.'),
    '了解设备托管 ›': t('瞭解主機代管 ›', 'About colocation ›', 'ハウジングについて ›', '코로케이션 알아보기 ›', 'Sobre la colocation ›', 'En savoir plus sur la colocation ›',
                     'Mehr zur Colocation ›', 'Sobre a colocation ›', 'Подробнее о колокации ›'),
    '随租用加购 Claude 订阅': t('隨租用加購 Claude 訂閱', 'Claude with your rental', 'レンタルと一緒に Claude を追加', '임대와 함께 Claude 구독 추가',
                             'Claude junto con el alquiler', 'Claude avec votre location', 'Claude zur Miete dazu', 'Claude junto com o aluguel', 'Claude вместе с арендой'),
    '比较开通方式 ›': t('比較開通方式 ›', 'Compare ways to get Claude ›', '利用方法を比較 ›', '이용 방법 비교 ›', 'Comparar formas de tenerlo ›', 'Comparer les options ›',
                     'Wege vergleichen ›', 'Comparar formas de ter ›', 'Сравнить способы ›'),
    'Claude 代开和成品号': t('Claude 代開和成品帳號', 'Claude Activation and ready-to-use accounts', 'Claude 開通代行と設定済みアカウント', 'Claude 개통 대행과 설정 완료 계정',
                         'Activación de Claude y cuentas listas para usar', 'Activation Claude et comptes prêts à l’emploi', 'Claude-Aktivierung und einsatzbereite Konten',
                         'Ativação do Claude e contas prontas para uso', 'Подключение Claude и готовые аккаунты'),
    '单独购买，不用租机器。每个商品的价格、适用范围和发货时间写在商品页上。': t(
        '單獨購買，不用租機器。每個商品的價格、適用範圍和出貨時間寫在商品頁上。',
        'Bought on their own, no machine needed. Each product page shows its price, what it covers and when it’s delivered.',
        'マシンを借りなくても単独で購入できます。価格、対象範囲、お届け時期は各商品ページに記載しています。',
        '기기를 빌리지 않아도 따로 살 수 있습니다. 가격, 적용 범위, 발송 시점은 각 상품 페이지에 있습니다.',
        'Se compran por separado, sin alquilar máquina. Cada página de producto indica precio, cobertura y plazo de entrega.',
        'Ils s’achètent seuls, sans louer de machine. Chaque fiche produit indique le prix, ce qui est couvert et le délai de livraison.',
        'Einzeln kaufbar, ohne Maschine zu mieten. Preis, Umfang und Lieferzeit stehen auf jeder Produktseite.',
        'Comprados à parte, sem alugar máquina. Cada página de produto mostra preço, cobertura e prazo de entrega.',
        'Покупаются отдельно, без аренды машины. Цена, условия и срок выдачи указаны на странице каждого товара.'),
    '付款和退款。': t('付款和退款。', 'Payment and refunds.', 'お支払いと返金。', '결제와 환불.', 'Pago y reembolsos.', 'Paiement et remboursements.', 'Zahlung und Erstattung.',
                   'Pagamento e reembolsos.', 'Оплата и возвраты.'),
    '付款方式和退款条件都写在退款规则和服务条款里，下面是要点。': t(
        '付款方式和退款條件都寫在退款規則和服務條款裡，以下是重點。', 'Payment methods and refund conditions are set out in the Refund Policy and Terms of Service. Here are the key points.',
        'お支払い方法と返金の条件は返金ポリシーと利用規約に記載しています。要点は次のとおりです。', '결제 방법과 환불 조건은 환불 규정과 서비스 약관에 있습니다. 핵심만 정리하면 다음과 같습니다.',
        'Los medios de pago y las condiciones de reembolso están en la Política de reembolsos y las Condiciones del servicio. Estos son los puntos clave.',
        'Les moyens de paiement et les conditions de remboursement figurent dans la Politique de remboursement et les Conditions d’utilisation. Voici l’essentiel.',
        'Zahlungsarten und Erstattungsbedingungen stehen in den Erstattungsregeln und den Nutzungsbedingungen. Hier das Wichtigste.',
        'As formas de pagamento e as condições de reembolso estão na Política de Reembolso e nos Termos de Serviço. Estes são os pontos principais.',
        'Способы оплаты и условия возврата описаны в Правилах возврата и Условиях обслуживания. Вот главное.'),
    '价格以美元标示。用支付宝付款时，按页面显示的汇率换算成人民币；用 USDT 付款时，支付等值的 USDT。按所选租期一次付清。': t(
        '價格以美元標示。用支付寶付款時，依頁面顯示的匯率換算成人民幣；用 USDT 付款時，支付等值的 USDT。依所選租期一次付清。',
        'Prices are in US dollars. With Alipay you pay in Chinese yuan at the rate shown on the page; with USDT you pay the equivalent in USDT. The chosen term is paid up front.',
        '価格は米ドル建てです。Alipay の場合はページに表示されたレートで人民元に換算し、USDT の場合は同額の USDT でお支払いいただきます。選んだ期間の分を一括でお支払いいただきます。',
        '가격은 미국 달러 기준입니다. 알리페이로 결제하면 페이지에 표시된 환율로 위안화로 환산하고, USDT로 결제하면 같은 금액의 USDT를 냅니다. 선택한 기간만큼 한 번에 결제합니다.',
        'Los precios están en dólares estadounidenses. Con Alipay pagas en yuanes al tipo que muestra la página; con USDT pagas el equivalente en USDT. El plazo elegido se paga por adelantado.',
        'Les prix sont en dollars américains. Avec Alipay, vous payez en yuans au taux affiché ; en USDT, vous payez l’équivalent en USDT. La durée choisie se paie d’avance.',
        'Die Preise sind in US-Dollar. Mit Alipay zahlst du in Yuan zum angezeigten Kurs, mit USDT den Gegenwert in USDT. Die gewählte Laufzeit zahlst du im Voraus.',
        'Os preços são em dólares americanos. Com Alipay você paga em yuans pela taxa mostrada; com USDT paga o equivalente em USDT. O prazo escolhido é pago adiantado.',
        'Цены указаны в долларах США. Через Alipay вы платите в юанях по курсу на странице, в USDT — эквивалентную сумму. Выбранный срок оплачивается сразу.'),
    '交付前取消，全额退款': t('交付前取消，全額退款', 'Cancel before delivery, full refund', '納品前のキャンセルは全額返金', '개통 전 취소는 전액 환불',
                          'Cancela antes de la entrega y te lo devolvemos todo', 'Annulation avant livraison : remboursement intégral',
                          'Storno vor der Bereitstellung: volle Erstattung', 'Cancelou antes da entrega, reembolso integral', 'Отмена до передачи — полный возврат'),
    '付款后、设备交付前，可以随时取消订单并全额退款。': t(
        '付款後、設備交付前，可以隨時取消訂單並全額退款。', 'After paying and before the machine is delivered, you can cancel at any time for a full refund.',
        'お支払い後、マシンの納品前であれば、いつでも注文をキャンセルして全額返金を受けられます。', '결제 후 기기가 개통되기 전에는 언제든 주문을 취소하고 전액 환불받을 수 있습니다.',
        'Después de pagar y antes de que se entregue la máquina, puedes cancelar cuando quieras y recuperar todo el importe.',
        'Après paiement et avant la livraison de la machine, vous pouvez annuler à tout moment et être intégralement remboursé.',
        'Nach der Zahlung und vor der Bereitstellung kannst du jederzeit stornieren und bekommst alles zurück.',
        'Depois de pagar e antes da entrega da máquina, você pode cancelar quando quiser e receber o valor integral.',
        'После оплаты и до передачи машины заказ можно отменить в любой момент с полным возвратом.'),
    '因我们的原因用不了，全额退款': t('因我們的原因用不了，全額退款', 'Unusable because of us, full refund', '当社の原因で使えなければ全額返金', '저희 때문에 못 쓰면 전액 환불',
                               'Si no funciona por nuestra culpa, reembolso total', 'Inutilisable de notre fait : remboursement intégral',
                               'Durch uns unbrauchbar: volle Erstattung', 'Inutilizável por nossa causa, reembolso integral', 'Не работает по нашей вине — полный возврат'),
    '交付后 [无理由退款时限] 内，因我们的原因导致设备无法正常使用、又没能及时解决的，全额退款。': t(
        '交付後 [無條件退款期限] 內，因我們的原因導致設備無法正常使用、又未能及時解決的，全額退款。',
        'Within [no-questions refund period] of delivery, if the machine can’t be used normally because of us and we don’t fix it promptly, you get a full refund.',
        '納品後 [無条件返金の期限] 以内に、当社の原因でマシンを正常に使えず、速やかに解決できなかった場合は、全額を返金します。',
        '개통 후 [무조건 환불 기한] 안에 저희 쪽 원인으로 기기를 정상적으로 쓸 수 없고 제때 해결하지 못하면 전액 환불합니다.',
        'Si, en un plazo de [plazo de reembolso sin condiciones] desde la entrega, la máquina no funciona con normalidad por nuestra culpa y no lo resolvemos a tiempo, te devolvemos el importe íntegro.',
        'Dans un délai de [délai de remboursement sans motif] après la livraison, si la machine ne peut pas être utilisée normalement de notre fait et que nous ne réglons pas le problème rapidement, vous êtes intégralement remboursé.',
        'Ist die Maschine innerhalb von [Frist für Erstattung ohne Angabe von Gründen] nach der Bereitstellung durch unser Verschulden nicht normal nutzbar und beheben wir das nicht rechtzeitig, bekommst du alles zurück.',
        'Se, em até [prazo de reembolso sem justificativa] após a entrega, a máquina não puder ser usada normalmente por nossa causa e não resolvermos a tempo, o reembolso é integral.',
        'Если в течение [срок безусловного возврата] после передачи машиной нельзя нормально пользоваться по нашей вине и мы не устраняем проблему вовремя, вы получаете полный возврат.'),
    '中途退租，按天结算': t('中途退租，按天結算', 'End early, pay by the day', '途中解約は日割りで精算', '중도 해지는 일할 정산', 'Si lo dejas antes, pagas por días',
                         'Arrêt anticipé : calcul au jour près', 'Vorzeitig beenden, tageweise abrechnen', 'Encerrou antes, paga por dia', 'Досрочный отказ — расчёт по дням'),
    '已使用的时间按天计费，日费是月付价格的 1/30，剩余费用退还；享受了租期折扣的，已用部分按月付价格重新计算。': t(
        '已使用的時間按天計費，日費是月繳價格的 1/30，剩餘費用退還；享有租期折扣的，已用部分依月繳價格重新計算。',
        'Time used is charged by the day at 1/30 of the monthly price and the rest is refunded. If you had a term discount, the time used is recalculated at the monthly price.',
        '利用済みの期間は日割りで、日額は月払い料金の1/30です。残りは返金します。期間割引を受けていた場合、利用済みの分は月払い料金で計算し直します。',
        '사용한 기간은 일 단위로 계산하며 하루 요금은 월 결제 가격의 1/30이고, 나머지는 환불합니다. 기간 할인을 받았다면 사용한 부분은 월 결제 가격으로 다시 계산합니다.',
        'El tiempo usado se cobra por días, a 1/30 del precio mensual, y el resto se devuelve. Si tenías descuento por plazo, lo usado se recalcula al precio mensual.',
        'Le temps utilisé est facturé au jour, à 1/30 du prix mensuel, et le reste est remboursé. Si vous aviez une remise de durée, la partie utilisée est recalculée au prix mensuel.',
        'Die genutzte Zeit wird tageweise zu 1/30 des Monatspreises berechnet, der Rest erstattet. Hattest du einen Laufzeitrabatt, wird die genutzte Zeit zum Monatspreis neu berechnet.',
        'O tempo usado é cobrado por dia, a 1/30 do preço mensal, e o restante é devolvido. Se você teve desconto por prazo, o uso é recalculado pelo preço mensal.',
        'Использованное время оплачивается посуточно — 1/30 месячной цены, остаток возвращается. Если была скидка за срок, использованная часть пересчитывается по месячной цене.'),
    '退款规则 ›': t('退款規則 ›', 'Refund Policy ›', '返金ポリシー ›', '환불 규정 ›', 'Política de reembolsos ›', 'Politique de remboursement ›', 'Erstattungsregeln ›',
                 'Política de Reembolso ›', 'Правила возврата ›'),
    '服务条款 ›': t('服務條款 ›', 'Terms of Service ›', '利用規約 ›', '서비스 약관 ›', 'Condiciones del servicio ›', 'Conditions d’utilisation ›', 'Nutzungsbedingungen ›',
                 'Termos de Serviço ›', 'Условия обслуживания ›'),
    '选好芯片，就去配一台。': t('選好晶片，就去配一台。', 'Pick a chip and configure your Mac.', 'チップを選んだら、構成しましょう。', '칩을 골랐다면 구성해 보세요.',
                           'Elige un chip y configura tu Mac.', 'Choisissez une puce et configurez votre Mac.', 'Chip gewählt? Dann konfigurier deinen Mac.',
                           'Escolha um chip e configure seu Mac.', 'Выберите чип и настройте свой Mac.'),
    '各租期折合每月的价格': t('各租期折合每月的價格', 'Price per month for each term', '期間ごとの月あたり料金', '기간별 월 환산 가격', 'Precio al mes según el plazo',
                          'Prix mensuel selon la durée', 'Monatspreis je Laufzeit', 'Preço por mês em cada prazo', 'Цена в месяц для каждого срока'),
    '升级的每月加价': t('升級的每月加價', 'Monthly price of upgrades', 'アップグレードの月額追加料金', '업그레이드 월 추가 요금', 'Precio mensual de las ampliaciones',
                     'Prix mensuel des options', 'Monatlicher Aufpreis für Upgrades', 'Preço mensal dos upgrades', 'Месячная доплата за апгрейды'),
}

NAMED = {
    'meta.pricing.title': n(
        'Mac 租用价格：Mac mini 和 Mac Studio 月租、租期折扣与升级价格 – MacYun',
        'Mac 租用價格：Mac mini 和 Mac Studio 月租、租期折扣與升級價格 – MacYun',
        'Mac Rental Pricing: Mac mini and Mac Studio per Month – MacYun',
        'Mac のレンタル料金：Mac mini と Mac Studio の月額と割引 – MacYun',
        'Mac 임대 가격: Mac mini와 Mac Studio 월 요금과 할인 – MacYun',
        'Precios de alquiler de Mac: Mac mini y Mac Studio al mes – MacYun',
        'Prix de location des Mac : Mac mini et Mac Studio au mois – MacYun',
        'Mac-Mietpreise: Mac mini und Mac Studio pro Monat – MacYun',
        'Preços de aluguel de Mac: Mac mini e Mac Studio por mês – MacYun',
        'Цены на аренду Mac: Mac mini и Mac Studio в месяц – MacYun'),
    'meta.pricing.desc': n(
        'Mac mini 和 Mac Studio 每款芯片的月租、季付到年付的折扣价、内存和硬盘的升级价格，以及托管和 Claude 订阅的价格。电费、宽带和独立 IP 全含。',
        'Mac mini 和 Mac Studio 每款晶片的月租、季繳到年繳的折扣價、記憶體和硬碟的升級價格，以及代管和 Claude 訂閱的價格。電費、寬頻和獨立 IP 全包。',
        'Monthly rent for every Mac mini and Mac Studio chip, discounted 3- to 12-month prices, memory and storage upgrades, plus colocation and Claude. Power, broadband and IP included.',
        'Mac mini と Mac Studio の各チップの月額、3か月〜年払いの割引料金、メモリとストレージの追加料金、ハウジングと Claude の料金。電気代・回線・専用 IP 込み。',
        'Mac mini와 Mac Studio 칩별 월 요금, 분기~연 결제 할인가, 메모리와 저장 공간 업그레이드 가격, 코로케이션과 Claude 가격. 전기 요금, 인터넷, 전용 IP 포함.',
        'Alquiler mensual de cada chip de Mac mini y Mac Studio, precios con descuento de 3 a 12 meses, ampliaciones de memoria y disco, colocation y Claude. Luz, red e IP incluidas.',
        'Loyer mensuel de chaque puce Mac mini et Mac Studio, prix remisés de 3 à 12 mois, options de mémoire et de stockage, colocation et Claude. Électricité, ligne et IP comprises.',
        'Monatsmiete jedes Mac-mini- und Mac-Studio-Chips, rabattierte Preise für 3 bis 12 Monate, Upgrades, Colocation und Claude. Strom, Anschluss und IP inklusive.',
        'Aluguel mensal de cada chip do Mac mini e do Mac Studio, preços com desconto de 3 a 12 meses, upgrades de memória e disco, colocation e Claude. Energia, rede e IP incluídos.',
        'Месячная аренда каждого чипа Mac mini и Mac Studio, цены со скидкой на 3–12 месяцев, апгрейды памяти и накопителя, колокация и Claude. Электричество, канал и IP включены.'),
    'meta.pricing.kw': n(
        'Mac 租用价格,Mac mini 租用价格,Mac Studio 租用价格,云 Mac 价格,Mac mini 月租,远程 Mac 多少钱,Mac 服务器价格,Mac 托管价格',
        'Mac 租用價格,Mac mini 租用價格,Mac Studio 租用價格,雲端 Mac 價格,Mac mini 月租,遠端 Mac 多少錢,Mac 伺服器價格,Mac 代管價格',
        'Mac rental pricing,Mac mini rental price,Mac Studio rental price,cloud Mac pricing,Mac mini monthly rent,remote Mac cost,Mac server price,Mac colocation price',
        'Mac レンタル 料金,Mac mini レンタル 料金,Mac Studio レンタル 料金,クラウド Mac 料金,Mac mini 月額,リモート Mac 料金,Mac サーバー 料金,Mac ハウジング 料金',
        'Mac 임대 가격,Mac mini 임대 가격,Mac Studio 임대 가격,클라우드 Mac 가격,Mac mini 월 요금,원격 Mac 요금,Mac 서버 가격,Mac 코로케이션 가격',
        'precio alquiler Mac,precio alquiler Mac mini,precio alquiler Mac Studio,precio Mac en la nube,Mac mini al mes,cuánto cuesta un Mac remoto,precio servidor Mac,precio colocation Mac',
        'prix location Mac,prix location Mac mini,prix location Mac Studio,prix Mac cloud,Mac mini au mois,coût d’un Mac distant,prix serveur Mac,prix colocation Mac',
        'Mac mieten Preis,Mac mini mieten Preis,Mac Studio mieten Preis,Cloud-Mac Preis,Mac mini Monatsmiete,Remote-Mac Kosten,Mac-Server Preis,Mac Colocation Preis',
        'preço aluguel Mac,preço aluguel Mac mini,preço aluguel Mac Studio,preço Mac na nuvem,Mac mini por mês,quanto custa Mac remoto,preço servidor Mac,preço colocation Mac',
        'аренда Mac цена,аренда Mac mini цена,аренда Mac Studio цена,облачный Mac цена,Mac mini в месяц,стоимость удалённого Mac,цена Mac-сервера,колокация Mac цена'),
    'price.cpu_gpu': n('{c} 核 CPU、{g} 核 GPU', '{c} 核 CPU、{g} 核 GPU', '{c}-core CPU, {g}-core GPU', '{c}コアCPU、{g}コアGPU', '{c}코어 CPU, {g}코어 GPU',
                       'CPU de {c} núcleos, GPU de {g} núcleos', 'CPU {c} cœurs, GPU {g} cœurs', '{c}-Core-CPU, {g}-Core-GPU', 'CPU de {c} núcleos, GPU de {g} núcleos',
                       '{c}-ядерный CPU, {g}-ядерный GPU'),
    'price.spec': n('{chip}、{mem} 统一内存、{ssd} 固态硬盘', '{chip}、{mem} 統一記憶體、{ssd} SSD', '{chip}, {mem} unified memory, {ssd} SSD',
                    '{chip}、{mem}ユニファイドメモリ、{ssd} SSD', '{chip}, {mem} 통합 메모리, {ssd} SSD', '{chip}, {mem} de memoria unificada, SSD de {ssd}',
                    '{chip}, {mem} de mémoire unifiée, SSD de {ssd}', '{chip}, {mem} gemeinsamer Arbeitsspeicher, {ssd} SSD', '{chip}, {mem} de memória unificada, SSD de {ssd}',
                    '{chip}, {mem} объединённой памяти, SSD {ssd}'),
    'price.add': n('{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}', '{o} +{p}'),
    'price.no_upgrade': n('无可选升级', '無可選升級', 'No upgrades', 'アップグレードなし', '업그레이드 없음', 'Sin ampliaciones', 'Aucune option', 'Keine Upgrades', 'Sem upgrades', 'Без апгрейдов'),
    'price.desktop': n('台式电脑', '桌上型電腦', 'Desktop PC', 'デスクトップ PC', '데스크톱 PC', 'Ordenador de sobremesa', 'Ordinateur de bureau', 'Desktop-PC', 'Computador de mesa', 'Настольный ПК'),
    'pricefaq.1.q': n(
        '月租里包含电费和网络吗？', '月租裡包含電費和網路嗎？', 'Does the rent include power and network?', '月額料金に電気代とネットワーク費用は含まれますか？',
        '월 요금에 전기 요금과 네트워크 비용이 포함되나요?', '¿El alquiler incluye electricidad y red?', 'Le loyer comprend-il l’électricité et le réseau ?',
        'Sind Strom und Netzwerk in der Miete enthalten?', 'O aluguel inclui energia e rede?', 'Входят ли электричество и сеть в аренду?'),
    'pricefaq.1.a': n(
        '包含。月租就是全部费用：整台机器、独享家庭宽带、独立 IP 和电费都在里面，不另外收费。',
        '包含。月租就是全部費用：整台機器、獨享家用寬頻、獨立 IP 和電費都在裡面，不另外收費。',
        'Yes. The rent is the whole cost: the machine, a dedicated residential line, a dedicated IP and power are all included, with no extra charges.',
        '含まれます。月額料金がすべてで、マシン、専用の家庭用回線、専用 IP、電気代がすべて入っており、追加料金はかかりません。',
        '포함됩니다. 월 요금이 전부로, 기기, 전용 가정용 인터넷, 전용 IP, 전기 요금이 모두 들어 있어 추가 요금이 없습니다.',
        'Sí. El alquiler es el coste total: la máquina, una línea residencial dedicada, una IP dedicada y la electricidad van incluidas, sin cargos extra.',
        'Oui. Le loyer est le coût total : la machine, une ligne résidentielle dédiée, une IP dédiée et l’électricité sont comprises, sans frais supplémentaires.',
        'Ja. Die Miete ist alles: Maschine, eigener Privatkundenanschluss, eigene IP und Strom sind enthalten, ohne Zusatzkosten.',
        'Sim. O aluguel é o custo total: a máquina, uma linha residencial dedicada, um IP dedicado e a energia estão incluídos, sem cobranças extras.',
        'Да. Аренда — это вся стоимость: машина, выделенный домашний канал, выделенный IP и электричество включены без доплат.'),
    'pricefaq.2.q': n(
        '可以先按月付，之后再改成年付吗？', '可以先按月繳，之後再改成年繳嗎？', 'Can I start monthly and switch to yearly later?', 'まず月払いにして、あとで年払いに変えられますか？',
        '처음엔 월 결제로 하고 나중에 연 결제로 바꿀 수 있나요?', '¿Puedo empezar pagando al mes y pasar a anual después?', 'Puis-je commencer au mois et passer à l’année ensuite ?',
        'Kann ich monatlich starten und später auf jährlich wechseln?', 'Posso começar no mensal e mudar para o anual depois?', 'Можно начать с помесячной оплаты, а потом перейти на годовую?'),
    'pricefaq.2.a': n(
        '可以。续费时可以重新选租期，选季付、半年付或年付，就按对应的折扣计算。',
        '可以。續費時可以重新選租期，選季繳、半年繳或年繳，就按對應的折扣計算。',
        'Yes. You choose the term again each time you renew; pick 3, 6 or 12 months and the matching discount applies.',
        'できます。更新のたびに期間を選び直せ、3か月・6か月・年払いを選べば、それぞれの割引が適用されます。',
        '네. 연장할 때마다 기간을 다시 고를 수 있고, 분기·반기·연 결제를 고르면 해당 할인이 적용됩니다.',
        'Sí. Al renovar vuelves a elegir el plazo; si eliges 3, 6 o 12 meses, se aplica el descuento correspondiente.',
        'Oui. Vous choisissez la durée à chaque renouvellement ; avec 3, 6 ou 12 mois, la remise correspondante s’applique.',
        'Ja. Bei jeder Verlängerung wählst du die Laufzeit neu; mit 3, 6 oder 12 Monaten gilt der passende Rabatt.',
        'Sim. A cada renovação você escolhe o prazo de novo; com 3, 6 ou 12 meses, vale o desconto correspondente.',
        'Да. При каждом продлении срок выбирается заново: при оплате за 3, 6 или 12 месяцев действует соответствующая скидка.'),
    'pricefaq.3.q': n(
        '用什么付款？', '用什麼付款？', 'How can I pay?', '支払い方法は？', '어떻게 결제하나요?', '¿Cómo puedo pagar?', 'Comment payer ?', 'Wie kann ich bezahlen?', 'Como posso pagar?', 'Как оплатить?'),
    'pricefaq.3.a': n(
        '支付宝、USDT 或账户余额。价格以美元标示，用支付宝付款时按下单时页面显示的汇率换算成人民币；订单生成后，应付金额不再随汇率变动。',
        '支付寶、USDT 或帳號餘額。價格以美元標示，用支付寶付款時依下單時頁面顯示的匯率換算成人民幣；訂單成立後，應付金額不再隨匯率變動。',
        'Alipay, USDT or your account balance. Prices are in US dollars; with Alipay you pay in Chinese yuan at the rate shown when you order, and once the order is created the amount no longer changes with the exchange rate.',
        'Alipay、USDT、アカウント残高のいずれかです。価格は米ドル建てで、Alipay の場合は注文時にページに表示されたレートで人民元に換算します。注文が作成されたあとは、為替レートが変わっても支払額は変わりません。',
        '알리페이, USDT, 계정 잔액으로 결제할 수 있습니다. 가격은 미국 달러 기준이며, 알리페이로 결제하면 주문 시 페이지에 표시된 환율로 위안화로 환산합니다. 주문이 생성된 뒤에는 환율이 바뀌어도 결제 금액은 바뀌지 않습니다.',
        'Con Alipay, USDT o el saldo de tu cuenta. Los precios están en dólares; con Alipay pagas en yuanes al tipo que muestra la página al hacer el pedido, y una vez creado el pedido el importe ya no cambia con el tipo de cambio.',
        'Par Alipay, en USDT ou avec le solde de votre compte. Les prix sont en dollars ; avec Alipay, vous payez en yuans au taux affiché lors de la commande, et une fois la commande créée, le montant ne varie plus avec le change.',
        'Mit Alipay, USDT oder deinem Guthaben. Die Preise sind in US-Dollar; mit Alipay zahlst du in Yuan zum Kurs, der bei der Bestellung angezeigt wird, und nach dem Anlegen der Bestellung ändert sich der Betrag nicht mehr mit dem Wechselkurs.',
        'Com Alipay, USDT ou o saldo da conta. Os preços são em dólares; com Alipay você paga em yuans pela taxa mostrada no pedido, e depois que o pedido é criado o valor não muda mais com o câmbio.',
        'Через Alipay, в USDT или с баланса аккаунта. Цены указаны в долларах; через Alipay вы платите в юанях по курсу, показанному при заказе, а после создания заказа сумма уже не зависит от курса.'),
    'pricefaq.4.q': n(
        '中途不用了，能退款吗？', '中途不用了，能退款嗎？', 'Can I get a refund if I stop early?', '途中でやめたら返金されますか？', '도중에 그만두면 환불되나요?',
        '¿Me devolvéis el dinero si lo dejo antes?', 'Suis-je remboursé si j’arrête avant la fin ?', 'Bekomme ich Geld zurück, wenn ich vorzeitig aufhöre?',
        'Tenho reembolso se parar antes?', 'Можно ли вернуть деньги, если прекратить аренду досрочно?'),
    'pricefaq.4.a': n(
        '能申请退租。已使用的时间按天计费，日费是月付价格的 1/30，不足一天按一天算，剩余费用退还。享受了季付到年付折扣的，已用部分按月付价格重新计算。',
        '能申請退租。已使用的時間按天計費，日費是月繳價格的 1/30，不足一天以一天計，剩餘費用退還。享有季繳到年繳折扣的，已用部分依月繳價格重新計算。',
        'Yes, you can ask to end the rental. Time used is charged by the day at 1/30 of the monthly price, with part days counted as full days, and the rest is refunded. If you had a 3- to 12-month discount, the time used is recalculated at the monthly price.',
        '解約を申請できます。利用済みの期間は日割りで、日額は月払い料金の1/30、1日未満は1日として計算し、残りを返金します。3か月〜年払いの割引を受けていた場合、利用済みの分は月払い料金で計算し直します。',
        '해지를 신청할 수 있습니다. 사용한 기간은 일 단위로, 하루 요금은 월 결제 가격의 1/30이며 하루가 안 되면 하루로 계산하고, 나머지는 환불합니다. 분기~연 결제 할인을 받았다면 사용한 부분은 월 결제 가격으로 다시 계산합니다.',
        'Sí, puedes pedir la baja. El tiempo usado se cobra por días a 1/30 del precio mensual, contando las fracciones como día completo, y el resto se devuelve. Si tenías descuento de 3 a 12 meses, lo usado se recalcula al precio mensual.',
        'Oui, vous pouvez demander à résilier. Le temps utilisé est facturé au jour, à 1/30 du prix mensuel, toute journée entamée étant due, et le reste est remboursé. Si vous aviez une remise de 3 à 12 mois, la partie utilisée est recalculée au prix mensuel.',
        'Ja, du kannst die Kündigung beantragen. Die genutzte Zeit wird tageweise zu 1/30 des Monatspreises berechnet, angefangene Tage zählen voll, der Rest wird erstattet. Hattest du einen Rabatt für 3 bis 12 Monate, wird die genutzte Zeit zum Monatspreis neu berechnet.',
        'Sim, você pode pedir o encerramento. O tempo usado é cobrado por dia, a 1/30 do preço mensal, contando fração como dia inteiro, e o restante é devolvido. Se teve desconto de 3 a 12 meses, o uso é recalculado pelo preço mensal.',
        'Да, можно подать заявку на досрочное прекращение. Использованное время оплачивается посуточно — 1/30 месячной цены, неполный день считается целым, остаток возвращается. Если была скидка за 3–12 месяцев, использованная часть пересчитывается по месячной цене.'),
    'pricefaq.5.q': n(
        '折扣码怎么用？', '折扣碼怎麼用？', 'How do discount codes work?', '割引コードの使い方は？', '할인 코드는 어떻게 쓰나요?', '¿Cómo funcionan los códigos de descuento?',
        'Comment fonctionnent les codes de réduction ?', 'Wie funktionieren Rabattcodes?', 'Como funcionam os códigos de desconto?', 'Как работают промокоды?'),
    'pricefaq.5.a': n(
        '折扣码只能抵扣机器租金，不能抵扣 AI 订阅和账号保障的费用，每个订单只能用一个。有效期、适用机型、最短租期和使用次数，以发放时的说明为准。',
        '折扣碼只能折抵機器租金，不能折抵 AI 訂閱和帳號保障的費用，每筆訂單只能用一個。有效期限、適用機型、最短租期和使用次數，以發放時的說明為準。',
        'A discount code only reduces the machine rent, not AI subscriptions or the account guarantee, and each order can use one code. Validity, eligible models, minimum term and number of uses are as stated when the code is issued.',
        '割引コードはマシンの料金にのみ使え、AI サブスクリプションやアカウント停止補償には使えません。1つの注文に使えるのは1つだけです。有効期限、対象機種、最短期間、使用回数は配布時の説明に従います。',
        '할인 코드는 기기 임대료에만 쓸 수 있고 AI 구독과 계정 정지 보상에는 쓸 수 없으며, 주문당 하나만 쓸 수 있습니다. 유효 기간, 적용 기종, 최소 기간, 사용 횟수는 발급 시 안내를 따릅니다.',
        'Un código de descuento solo rebaja el alquiler de la máquina, no las suscripciones de IA ni la garantía de la cuenta, y cada pedido admite uno. Validez, modelos, plazo mínimo y número de usos son los indicados al emitirlo.',
        'Un code de réduction ne s’applique qu’au loyer de la machine, pas aux abonnements IA ni à la garantie du compte, et chaque commande n’en accepte qu’un. Validité, modèles concernés, durée minimale et nombre d’utilisations sont ceux indiqués à l’émission.',
        'Ein Rabattcode gilt nur für die Miete der Maschine, nicht für KI-Abos oder die Kontogarantie, und pro Bestellung geht einer. Gültigkeit, Modelle, Mindestlaufzeit und Anzahl der Nutzungen stehen bei der Ausgabe dabei.',
        'Um código de desconto só abate o aluguel da máquina, não as assinaturas de IA nem a garantia da conta, e cada pedido aceita um. Validade, modelos, prazo mínimo e número de usos são os informados na emissão.',
        'Промокод снижает только аренду машины, но не подписки на ИИ и не гарантию аккаунта; в заказе можно использовать один код. Срок действия, модели, минимальный срок и число использований указываются при выдаче.'),
}


def main():
    d = l10n_apply.DIR
    master = {v: k for k, v in _read(os.path.join(d, 'master.tsv')).items()}
    for lang in ['zh-CN'] + LANGS:
        e = {'@' + k: v[lang] for k, v in NAMED.items() if lang in v}
        if lang != 'zh-CN':
            for zh, by_lang in SEG.items():
                if zh not in master:
                    raise SystemExit('not in master (number the template text first): ' + zh[:40])
                e[master[zh]] = by_lang[lang]
        l10n_apply.write(os.path.join(d, lang + '.tsv'), e, HEAD)
        print(lang, len(e), 'strings')


if __name__ == '__main__':
    main()
