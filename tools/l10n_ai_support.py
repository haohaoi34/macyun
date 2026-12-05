# Two changes of 2026-12, in ten languages: Claude is the only AI subscription sold with a machine (ChatGPT and Gemini
# left the configurator, the home page, the Mac mini and Mac Studio pages and the terms), and the floating support
# button at the bottom right of every page, which opens the support Telegram.
# Run after build.py has numbered the Chinese text, after l10n_review.py, l10n_shop.py and l10n_partners.py:
#   python3 build.py && python3 l10n_review.py && python3 l10n_shop.py && python3 l10n_partners.py && python3 l10n_ai_support.py && python3 build.py
# Terms follow what each language already uses for the account guarantee (帳號保障 / account guarantee /
# アカウント停止補償 / 계정 정지 보상 / garantía contra bloqueos / garantie contre la suspension / Garantie bei Kontosperre /
# garantia contra suspensão / гарантия от блокировки).
import os
import l10n_apply
from l10n_review import _read

HEAD = 'Claude-only AI add-on and the support button (2026-12)'
LANGS = ['zh-TW', 'en', 'ja', 'ko', 'es', 'fr', 'de', 'pt', 'ru']


def t(*texts):
    return dict(zip(LANGS, texts))


SEG = {
    # the AI tile on the home page
    'Claude 官方订阅，租 Mac 时一起开通。': t(
        'Claude 官方訂閱，租 Mac 時一起開通。', 'Add Claude when you rent a Mac.', 'Claude を Mac のレンタルと一緒に開通。',
        'Claude를 Mac 임대와 함께 개통하세요.', 'Añade Claude al alquilar tu Mac.', 'Ajoutez Claude à la location de votre Mac.',
        'Claude gleich zur Mac-Miete dazubuchen.', 'Inclua o Claude ao alugar seu Mac.', 'Подключите Claude вместе с арендой Mac.'),
    # the add-on section of the Mac mini and Mac Studio pages
    '选配时可以加购 Claude 官方订阅，由我们直接在你的机器上开通。再加购账号保障，订阅期内账号被服务商停用，我们免费换一个新的。': t(
        '選配時可以加購 Claude 官方訂閱，由我們直接在你的機器上開通。再加購帳號保障，訂閱期間帳號被服務商停用，我們免費換一個新的。',
        'Add an official Claude subscription when you configure your Mac, and we activate it directly on your machine. Add the account guarantee as well: if the provider suspends the account during your subscription, we replace it free.',
        '構成を選ぶときに、Claude の公式サブスクリプションを追加できます。お客様のマシン上で当社が直接開通します。アカウント停止補償も追加すれば、契約期間中にアカウントが停止されても、無料で新しいアカウントに交換します。',
        '구성을 고를 때 Claude 공식 구독을 추가할 수 있으며, 구독은 저희가 고객님의 기기에서 직접 개통해 드립니다. 계정 정지 보상도 추가하면 구독 기간 중 서비스 제공사가 계정을 정지해도 새 계정으로 무료 교체해 드립니다.',
        'Al configurar puedes añadir una suscripción oficial de Claude, que activamos nosotros directamente en tu máquina. Añade también la garantía contra bloqueos: si el proveedor suspende la cuenta durante la suscripción, te damos otra sin coste.',
        'Lors de la configuration, vous pouvez ajouter un abonnement Claude officiel, que nous activons directement sur votre machine. Ajoutez aussi la garantie contre la suspension : si le fournisseur suspend le compte pendant l’abonnement, nous le remplaçons gratuitement.',
        'Bei der Konfiguration kannst du ein offizielles Claude-Abo dazubuchen – wir richten es direkt auf deinem Mac ein. Buch die Garantie bei Kontosperre gleich mit: Sperrt der Anbieter das Konto während der Laufzeit, bekommst du kostenlos ein neues.',
        'Na configuração, você pode incluir uma assinatura oficial do Claude, que nós ativamos direto na sua máquina. Inclua também a garantia contra suspensão: se o fornecedor suspender a conta durante a assinatura, trocamos por outra sem custo.',
        'При выборе конфигурации можно добавить официальную подписку Claude — мы активируем её прямо на вашей машине. Добавьте и гарантию от блокировки: если сервис заблокирует аккаунт в период подписки, мы бесплатно заменим его новым.'),
    # the AI step of the configurator
    '可选。订阅由我们直接在你的机器上开通；选好档位后，还可以加购账号保障。': t(
        '可選。訂閱由我們直接在你的機器上開通；選好方案後，還可以加購帳號保障。',
        'Optional. We activate the subscription directly on your machine. Once you pick a tier, you can add the account guarantee.',
        '任意です。サブスクリプションは当社がお客様のマシン上で直接開通します。プランを選ぶと、アカウント停止補償も追加できます。',
        '선택 사항입니다. 구독은 저희가 고객님의 기기에서 직접 개통하며, 요금제를 고르면 계정 정지 보상도 추가할 수 있습니다.',
        'Opcional. Activamos la suscripción directamente en tu máquina. Cuando elijas el plan, podrás añadir la garantía contra bloqueos.',
        'Facultatif. Nous activons l’abonnement directement sur votre machine. Une fois la formule choisie, vous pouvez ajouter la garantie contre la suspension.',
        'Optional. Wir richten das Abo direkt auf deinem Mac ein. Sobald du eine Stufe gewählt hast, kannst du die Garantie bei Kontosperre dazubuchen.',
        'Opcional. Nós ativamos a assinatura direto na sua máquina. Depois de escolher o plano, dá para incluir a garantia contra suspensão.',
        'Необязательно. Подписку мы активируем прямо на вашей машине. После выбора тарифа можно добавить гарантию от блокировки.'),
    # the floating support button: its label, and its name for screen readers
    '客服': t('客服', 'Support', 'サポート', '고객센터', 'Soporte', 'Assistance', 'Support', 'Suporte', 'Поддержка'),
    '在 Telegram 上联系客服': t(
        '在 Telegram 上聯絡客服', 'Contact support on Telegram', 'Telegram でサポートに問い合わせる', '텔레그램으로 고객센터에 문의하기',
        'Contactar con soporte por Telegram', 'Contacter l’assistance sur Telegram', 'Support über Telegram kontaktieren',
        'Falar com o suporte pelo Telegram', 'Написать в поддержку в Telegram'),
}

# Terms of Service, "AI 订阅代开通", first paragraph
LEGAL = {
    '加购的 Claude 订阅由 Anthropic 提供。我们只负责代为办理开通和续订，不是这项服务的提供方。': t(
        '加購的 Claude 訂閱由 Anthropic 提供。我們僅代為辦理開通與續訂，並非這項服務的提供者。',
        'Claude subscriptions added to an order are provided by Anthropic. We only arrange activation and renewal on your behalf; we are not the provider of that service.',
        '追加されたClaudeのサブスクリプションは、Anthropicが提供するものです。当社は開通と更新の手続きを代行するのみであり、このサービスの提供者ではありません。',
        '추가한 Claude 구독은 Anthropic이 제공합니다. 회사는 개통과 갱신 절차만 대행하며, 해당 서비스의 제공자가 아닙니다.',
        'Las suscripciones de Claude que añadas las presta Anthropic. Nosotros solo gestionamos su activación y renovación en tu nombre; no somos el proveedor de ese servicio.',
        'Les abonnements Claude ajoutés à une commande sont fournis par Anthropic. Nous nous chargeons uniquement de leur activation et de leur renouvellement pour votre compte ; nous ne sommes pas le fournisseur de ce service.',
        'Hinzugebuchte Claude-Abos werden von Anthropic bereitgestellt. Wir übernehmen lediglich die Aktivierung und Verlängerung in Ihrem Auftrag und sind nicht Anbieter dieses Dienstes.',
        'As assinaturas do Claude incluídas no pedido são fornecidas pela Anthropic. Nós apenas cuidamos da ativação e da renovação em seu nome; não somos o fornecedor desse serviço.',
        'Добавленные подписки Claude предоставляет Anthropic. Мы лишь оформляем подключение и продление по вашему поручению и не являемся поставщиком этого сервиса.'),
}


def main():
    d = l10n_apply.DIR
    master = {v: k for k, v in _read(os.path.join(d, 'master.tsv')).items()}
    legal = {v: k for k, v in _read(os.path.join(d, 'master.legal.tsv')).items()}
    for zh in list(SEG) + list(LEGAL):
        if zh not in (master if zh in SEG else legal):
            raise SystemExit('not in master (run build.py first): ' + zh[:40])
    for lang in LANGS:
        l10n_apply.write(os.path.join(d, lang + '.tsv'), {master[zh]: by[lang] for zh, by in SEG.items()}, HEAD)
        l10n_apply.write(os.path.join(d, lang + '.legal.tsv'), {legal[zh]: by[lang] for zh, by in LEGAL.items()}, HEAD)
        print(lang, len(SEG), 'strings,', len(LEGAL), 'legal')


if __name__ == '__main__':
    main()
