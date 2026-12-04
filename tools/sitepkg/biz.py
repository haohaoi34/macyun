# Business facts that the pages and the legal texts quote: company, contacts, bandwidth, service hours, legal venue,
# the time limits the terms promise. They are kept in ONE place, tools/site.config.json ("business"), and written into
# every language here, in that language's grammar (dates, plurals, German dative, Russian genitive, French and Portuguese
# prepositions before place names ...).
#
# In the page texts each fact is still marked by its bracketed label, e.g. "[客服邮箱]", "[support email]", "[Support-E-Mail]".
# fill() swaps every known label for the rendered value. A fact that is not configured keeps its label, is recorded in
# MISSING, and site_build.py reports it, so a page can never go live with a half-filled sentence unnoticed.
import datetime, json, os, re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NBSP = ' '
MISSING = {}        # lang -> set of keys still showing their label
UNKNOWN = {}        # lang -> set of bracketed labels that are not in LABELS (should stay empty)

KEYS = ['company', 'bandwidth', 'email', 'hours', 'im', 'date', 'retention_days', 'grace_days', 'hosting_reply', 'privacy_reply',
        'deletion', 'refund_window', 'refund_processing', 'outage', 'law', 'venue', 'region']

# The label of each fact in each language, in the order of KEYS.
LABELS = {
    'zh-CN': ['[公司主体 / 备案号]', '[下行 / 上行速率]', '[客服邮箱]', '[客服时间]', '[微信 / Telegram 账号]', '[生效日期]', '[保留天数]', '[宽限天数]',
              '[响应时间]', '[响应时限]', '[删除时限]', '[无理由退款时限]', '[处理时限]', '[故障阈值]', '[适用法律]', '[管辖法院或仲裁机构]', '[数据存储地区]'],
    'zh-TW': ['[公司名稱 / 統一編號]', '[下載 / 上傳速率]', '[客服信箱]', '[客服時間]', '[微信 / Telegram 帳號]', '[生效日期]', '[保留天數]', '[寬限天數]',
              '[回覆時間]', '[回覆期限]', '[刪除期限]', '[無條件退款期限]', '[處理期限]', '[故障門檻]', '[準據法]', '[管轄法院或仲裁機構]', '[資料儲存地區]'],
    'en': ['[Company name / registration no.]', '[download / upload speed]', '[support email]', '[support hours]', '[WeChat / Telegram handle]',
           '[effective date]', '[retention days]', '[grace period]', '[response time]', '[response period]', '[deletion period]',
           '[no-questions refund period]', '[processing time]', '[outage threshold]', '[governing law]', '[court or arbitration body]', '[data storage region]'],
    'ja': ['[会社名 / 登録番号]', '[下り / 上りの速度]', '[サポート用メールアドレス]', '[サポート対応時間]', '[WeChat / Telegramのアカウント]', '[施行日]',
           '[保持日数]', '[猶予日数]', '[回答時間]', '[回答期限]', '[削除期限]', '[無条件返金の期限]', '[処理期限]', '[障害時間の基準]', '[準拠法]',
           '[管轄裁判所または仲裁機関]', '[データ保管地域]'],
    'ko': ['[회사명 / 사업자등록번호]', '[다운로드 / 업로드 속도]', '[고객센터 이메일]', '[고객센터 운영 시간]', '[WeChat / Telegram 계정]', '[시행일]',
           '[보관 일수]', '[유예 일수]', '[응답 시간]', '[답변 기한]', '[삭제 기한]', '[무조건 환불 기한]', '[처리 기한]', '[장애 기준 시간]', '[준거법]',
           '[관할 법원 또는 중재 기관]', '[데이터 저장 지역]'],
    'es': ['[Razón social / n.º de registro]', '[velocidad de bajada / subida]', '[correo de soporte]', '[horario de soporte]', '[cuenta de WeChat / Telegram]',
           '[fecha de entrada en vigor]', '[días de conservación]', '[días de gracia]', '[plazo de respuesta]', '[plazo de respuesta a solicitudes]',
           '[plazo de eliminación]', '[plazo de reembolso sin condiciones]', '[plazo de tramitación]', '[umbral de interrupción]', '[ley aplicable]',
           '[tribunal competente u órgano de arbitraje]', '[región de almacenamiento de datos]'],
    'fr': ['[Raison sociale / n° d’immatriculation]', '[débit descendant / montant]', '[e-mail de l’assistance]', '[horaires de l’assistance]',
           '[compte WeChat / Telegram]', '[date d’entrée en vigueur]', '[jours de conservation]', '[jours de tolérance]', '[délai de réponse]',
           '[délai de réponse aux demandes]', '[délai de suppression]', '[délai de remboursement sans motif]', '[délai de traitement]',
           '[seuil d’interruption]', '[droit applicable]', '[tribunal compétent ou organisme d’arbitrage]', '[lieu de stockage des données]'],
    'de': ['[Firmenname / Registernummer]', '[Download / Upload]', '[Support-E-Mail]', '[Supportzeiten]', '[WeChat- / Telegram-Konto]',
           '[Datum des Inkrafttretens]', '[Aufbewahrungstage]', '[Karenztage]', '[Antwortzeit]', '[Antwortfrist]', '[Löschfrist]',
           '[Frist für Erstattung ohne Angabe von Gründen]', '[Bearbeitungsfrist]', '[Ausfallschwelle]', '[anwendbares Recht]',
           '[zuständiges Gericht oder Schiedsstelle]', '[Speicherort der Daten]'],
    'pt': ['[Razão social / nº de registro]', '[download / upload]', '[e-mail do suporte]', '[horário do suporte]', '[conta do WeChat / Telegram]',
           '[data de vigência]', '[dias de retenção]', '[dias de tolerância]', '[prazo de resposta]', '[prazo de resposta às solicitações]',
           '[prazo de exclusão]', '[prazo de reembolso sem justificativa]', '[prazo de processamento]', '[limite de interrupção]', '[lei aplicável]',
           '[foro competente ou câmara de arbitragem]', '[região de armazenamento dos dados]'],
    'ru': ['[Название компании / регистрационный номер]', '[входящая / исходящая скорость]', '[почта поддержки]', '[часы работы поддержки]',
           '[аккаунт WeChat / Telegram]', '[дата вступления в силу]', '[срок хранения]', '[льготный период]', '[время ответа]', '[срок ответа]',
           '[срок удаления]', '[срок безусловного возврата]', '[срок обработки]', '[порог простоя]', '[применимое право]', '[суд или арбитражный орган]',
           '[регион хранения данных]'],
}
LABEL_KEY = {lang: dict(zip(labels, KEYS)) for lang, labels in LABELS.items()}

# ---------------------------------------------------------------- the words each value is written with

MONTHS = {
    'en': 'January February March April May June July August September October November December'.split(),
    'es': 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(),
    'fr': 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split(),
    'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
    'pt': 'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(),
    'ru': 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split(),
}

# Durations as they are used in the texts: after "within / innerhalb von / в течение / longer than".
# German takes the dative plural there (Tagen, Werktagen), Russian the genitive (часов, рабочих дней).
UNITS = {
    'zh-CN': {'h': '{n} 小时', 'd': '{n} 天', 'bd': '{n} 个工作日'},
    'zh-TW': {'h': '{n} 小時', 'd': '{n} 天', 'bd': '{n} 個工作天'},
    'ja': {'h': '{n}時間', 'd': '{n}日', 'bd': '{n}営業日'},
    'ko': {'h': '{n}시간', 'd': '{n}일', 'bd': '영업일 기준 {n}일'},
    'en': {'h': ('{n} hour', '{n} hours'), 'd': ('{n} day', '{n} days'), 'bd': ('{n} business day', '{n} business days')},
    'es': {'h': ('{n} hora', '{n} horas'), 'd': ('{n} día', '{n} días'), 'bd': ('{n} día hábil', '{n} días hábiles')},
    'fr': {'h': ('{n} heure', '{n} heures'), 'd': ('{n} jour', '{n} jours'), 'bd': ('{n} jour ouvré', '{n} jours ouvrés')},
    'de': {'h': ('{n} Stunde', '{n} Stunden'), 'd': ('{n} Tag', '{n} Tagen'), 'bd': ('{n} Werktag', '{n} Werktagen')},
    'pt': {'h': ('{n} hora', '{n} horas'), 'd': ('{n} dia', '{n} dias'), 'bd': ('{n} dia útil', '{n} dias úteis')},
    'ru': {'h': ('{n} часа', '{n} часов'), 'd': ('{n} дня', '{n} дней'), 'bd': ('{n} рабочего дня', '{n} рабочих дней')},
}

BANDWIDTH = {
    'zh-CN': '下行 {d} Mbps / 上行 {u} Mbps', 'zh-TW': '下載 {d} Mbps / 上傳 {u} Mbps', 'ja': '下り {d} Mbps / 上り {u} Mbps',
    'ko': '다운로드 {d}Mbps / 업로드 {u}Mbps', 'en': '{d} Mbps down / {u} Mbps up', 'es': '{d} Mbps de bajada / {u} Mbps de subida',
    'fr': '{d} Mbit/s en réception / {u} Mbit/s en émission', 'de': '{d} Mbit/s Download / {u} Mbit/s Upload',
    'pt': '{d} Mbps de download / {u} Mbps de upload', 'ru': '{d} Мбит/с входящая / {u} Мбит/с исходящая',
}

GIGABIT = {
    'zh-CN': '千兆（1000 Mbps）', 'zh-TW': '1 Gbps', 'ja': '1Gbps', 'ko': '1Gbps(기가 인터넷)', 'en': '1 Gbps (gigabit)',
    'es': '1 Gbps', 'fr': '1 Gbit/s', 'de': '1 Gbit/s (Gigabit)', 'pt': '1 Gbps', 'ru': '1 Гбит/с',
}

# Service hours. {t} is the time range written the local way, {z} the time zone.
HOURS = {
    'zh-CN': {'daily': '每天 {t}（{z}）', 'weekdays': '周一至周五 {t}（{z}）', 'always': '全年无休，24 小时'},
    'zh-TW': {'daily': '每天 {t}（{z}）', 'weekdays': '週一至週五 {t}（{z}）', 'always': '全年無休，24 小時'},
    'ja': {'daily': '毎日 {t}（{z}）', 'weekdays': '平日 {t}（{z}）', 'always': '24時間年中無休'},
    'ko': {'daily': '매일 {t}({z})', 'weekdays': '평일 {t}({z})', 'always': '연중무휴 24시간'},
    'en': {'daily': 'daily, {t} ({z})', 'weekdays': 'Monday to Friday, {t} ({z})', 'always': '24/7'},
    'es': {'daily': 'todos los días, {t} ({z})', 'weekdays': 'de lunes a viernes, {t} ({z})', 'always': 'todos los días, las 24 horas'},
    'fr': {'daily': 'tous les jours, {t} ({z})', 'weekdays': 'du lundi au vendredi, {t} ({z})', 'always': '24 h/24, 7 j/7'},
    'de': {'daily': 'täglich {t} ({z})', 'weekdays': 'Montag bis Freitag {t} ({z})', 'always': 'rund um die Uhr, sieben Tage die Woche'},
    'pt': {'daily': 'todos os dias, {t} ({z})', 'weekdays': 'de segunda a sexta, {t} ({z})', 'always': '24 horas por dia, 7 dias por semana'},
    'ru': {'daily': 'ежедневно {t} ({z})', 'weekdays': 'по будням {t} ({z})', 'always': 'круглосуточно, без выходных'},
}

IM_LABEL = {'zh-CN': ('微信：', 'Telegram：'), 'zh-TW': ('微信：', 'Telegram：'), 'ja': ('WeChat：', 'Telegram：'), 'fr': ('WeChat : ', 'Telegram : ')}

# Governing law and venue. The sentence around them is fixed per language, so every value is written to fit it:
# Spanish and French take the court or the arbitration as an object of "someter a / soumettre à", Portuguese keeps
# its own preposition ("regidos pela"), German puts the venue in the dative, Korean values end in 법 for the particle 으로.
LAW = {
    'kh': {'zh-CN': '柬埔寨王国法律', 'zh-TW': '柬埔寨王國法律', 'en': 'the laws of the Kingdom of Cambodia', 'ja': 'カンボジア王国の法律',
           'ko': '캄보디아 왕국 법', 'es': 'las leyes del Reino de Camboya', 'fr': 'le droit du Royaume du Cambodge',
           'de': 'das Recht des Königreichs Kambodscha', 'pt': 'pela legislação do Reino do Camboja', 'ru': 'право Королевства Камбоджа'},
    'hk': {'zh-CN': '香港特别行政区法律', 'zh-TW': '香港特別行政區法律', 'en': 'the laws of the Hong Kong Special Administrative Region',
           'ja': '香港特別行政区の法律', 'ko': '홍콩특별행정구 법', 'es': 'las leyes de la Región Administrativa Especial de Hong Kong',
           'fr': 'le droit de la Région administrative spéciale de Hong Kong', 'de': 'das Recht der Sonderverwaltungszone Hongkong',
           'pt': 'pela legislação da Região Administrativa Especial de Hong Kong', 'ru': 'право Специального административного района Гонконг'},
    'tw': {'zh-CN': '台湾现行法律', 'zh-TW': '中華民國法律', 'en': 'the laws of Taiwan', 'ja': '台湾の法律', 'ko': '대만 법',
           'es': 'las leyes de Taiwán', 'fr': 'le droit taïwanais', 'de': 'das Recht Taiwans', 'pt': 'pela legislação de Taiwan', 'ru': 'право Тайваня'},
    'sg': {'zh-CN': '新加坡法律', 'zh-TW': '新加坡法律', 'en': 'the laws of Singapore', 'ja': 'シンガポールの法律', 'ko': '싱가포르 법',
           'es': 'las leyes de Singapur', 'fr': 'le droit singapourien', 'de': 'das Recht der Republik Singapur', 'pt': 'pela legislação de Singapura',
           'ru': 'право Сингапура'},
    'cn': {'zh-CN': '中华人民共和国法律', 'zh-TW': '中華人民共和國法律', 'en': 'the laws of the People’s Republic of China', 'ja': '中華人民共和国の法律',
           'ko': '중화인민공화국 법', 'es': 'las leyes de la República Popular China', 'fr': 'le droit de la République populaire de Chine',
           'de': 'das Recht der Volksrepublik China', 'pt': 'pela legislação da República Popular da China', 'ru': 'право Китайской Народной Республики'},
}
VENUE = {
    'kh': {'zh-CN': '柬埔寨金边有管辖权的法院', 'zh-TW': '柬埔寨金邊有管轄權的法院', 'en': 'the competent courts of Phnom Penh, Cambodia',
           'ja': 'カンボジア・プノンペンの管轄裁判所', 'ko': '캄보디아 프놈펜 관할 법원', 'es': 'la jurisdicción de los tribunales competentes de Phnom Penh (Camboya)',
           'fr': 'la compétence des tribunaux de Phnom Penh (Cambodge)', 'de': 'den zuständigen Gerichten in Phnom Penh (Kambodscha)',
           'pt': 'julgamento pelos tribunais competentes de Phnom Penh (Camboja)', 'ru': 'компетентный суд Пномпеня (Камбоджа)'},
    'hk': {'zh-CN': '香港国际仲裁中心仲裁', 'zh-TW': '香港國際仲裁中心仲裁', 'en': 'arbitration administered by the Hong Kong International Arbitration Centre (HKIAC)',
           'ja': '香港国際仲裁センター（HKIAC）による仲裁', 'ko': '홍콩국제중재센터(HKIAC)', 'es': 'arbitraje administrado por el Centro Internacional de Arbitraje de Hong Kong (HKIAC)',
           'fr': 'l’arbitrage du Centre international d’arbitrage de Hong Kong (HKIAC)', 'de': 'dem Hong Kong International Arbitration Centre (HKIAC) zur Entscheidung im Schiedsverfahren',
           'pt': 'arbitragem administrada pelo Centro Internacional de Arbitragem de Hong Kong (HKIAC)', 'ru': 'Гонконгский международный арбитражный центр (HKIAC)'},
    'tw': {'zh-CN': '台湾台北地方法院', 'zh-TW': '臺灣臺北地方法院', 'en': 'the Taipei District Court in Taiwan', 'ja': '台湾台北地方法院', 'ko': '대만 타이베이 지방법원',
           'es': 'la jurisdicción del Tribunal de Distrito de Taipéi (Taiwán)', 'fr': 'la compétence du tribunal de district de Taipei (Taïwan)',
           'de': 'dem Bezirksgericht Taipeh (Taiwan)', 'pt': 'julgamento pelo Tribunal Distrital de Taipé (Taiwan)', 'ru': 'Тайбэйский окружной суд (Тайвань)'},
    'sg': {'zh-CN': '新加坡国际仲裁中心仲裁', 'zh-TW': '新加坡國際仲裁中心仲裁', 'en': 'arbitration administered by the Singapore International Arbitration Centre (SIAC)',
           'ja': 'シンガポール国際仲裁センター（SIAC）による仲裁', 'ko': '싱가포르국제중재센터(SIAC)', 'es': 'arbitraje administrado por el Centro Internacional de Arbitraje de Singapur (SIAC)',
           'fr': 'l’arbitrage du Centre international d’arbitrage de Singapour (SIAC)', 'de': 'dem Singapore International Arbitration Centre (SIAC) zur Entscheidung im Schiedsverfahren',
           'pt': 'arbitragem administrada pelo Centro Internacional de Arbitragem de Singapura (SIAC)', 'ru': 'Сингапурский международный арбитражный центр (SIAC)'},
    'cn': {'zh-CN': '我方所在地有管辖权的人民法院', 'zh-TW': '我方所在地有管轄權的人民法院', 'en': 'the competent people’s court where we are based',
           'ja': '当社所在地を管轄する人民法院', 'ko': '회사 소재지를 관할하는 인민법원', 'es': 'la jurisdicción del tribunal popular competente del lugar donde tenemos nuestra sede',
           'fr': 'la compétence du tribunal populaire du lieu de notre siège', 'de': 'dem zuständigen Volksgericht an unserem Sitz',
           'pt': 'julgamento pelo tribunal popular competente do local da nossa sede', 'ru': 'народный суд по месту нахождения нашей компании'},
}
# Where the servers stand. French, German, Portuguese and Russian carry their own preposition (au Japon, in den USA, no Japão, на Тайване).
REGION = {
    'kh': {'zh-CN': '柬埔寨', 'zh-TW': '柬埔寨', 'en': 'Cambodia', 'ja': 'カンボジア', 'ko': '캄보디아', 'es': 'Camboya', 'fr': 'au Cambodge', 'de': 'in Kambodscha', 'pt': 'no Camboja', 'ru': 'в Камбодже'},
    'tw': {'zh-CN': '台湾', 'zh-TW': '臺灣', 'en': 'Taiwan', 'ja': '台湾', 'ko': '대만', 'es': 'Taiwán', 'fr': 'à Taïwan', 'de': 'in Taiwan', 'pt': 'em Taiwan', 'ru': 'на Тайване'},
    'hk': {'zh-CN': '香港', 'zh-TW': '香港', 'en': 'Hong Kong', 'ja': '香港', 'ko': '홍콩', 'es': 'Hong Kong', 'fr': 'à Hong Kong', 'de': 'in Hongkong', 'pt': 'em Hong Kong', 'ru': 'в Гонконге'},
    'sg': {'zh-CN': '新加坡', 'zh-TW': '新加坡', 'en': 'Singapore', 'ja': 'シンガポール', 'ko': '싱가포르', 'es': 'Singapur', 'fr': 'à Singapour', 'de': 'in Singapur', 'pt': 'em Singapura', 'ru': 'в Сингапуре'},
    'jp': {'zh-CN': '日本', 'zh-TW': '日本', 'en': 'Japan', 'ja': '日本', 'ko': '일본', 'es': 'Japón', 'fr': 'au Japon', 'de': 'in Japan', 'pt': 'no Japão', 'ru': 'в Японии'},
    'us': {'zh-CN': '美国', 'zh-TW': '美國', 'en': 'the United States', 'ja': '米国', 'ko': '미국', 'es': 'Estados Unidos', 'fr': 'aux États-Unis', 'de': 'in den USA', 'pt': 'nos Estados Unidos', 'ru': 'в США'},
    'cn': {'zh-CN': '中国大陆', 'zh-TW': '中國大陸', 'en': 'mainland China', 'ja': '中国本土', 'ko': '중국 본토', 'es': 'China continental', 'fr': 'en Chine continentale', 'de': 'in Festlandchina', 'pt': 'na China continental', 'ru': 'в материковом Китае'},
}

# ---------------------------------------------------------------- configuration

_cfg = None


def config():
    global _cfg
    if _cfg is None:
        _cfg = json.load(open(os.path.join(HERE, 'site.config.json'), encoding='utf-8')).get('business', {})
    return _cfg


def _num(lang, n):
    s = '{:,}'.format(int(n))
    return s.replace(',', {'en': ',', 'ja': ',', 'ko': ',', 'zh-CN': ',', 'zh-TW': ',', 'de': '.', 'es': '.', 'pt': '.', 'fr': ' ', 'ru': ' '}[lang]) if int(n) >= 10000 or lang in ('en', 'ja', 'ko') else str(int(n))


def duration(lang, n, unit):
    n = int(n)
    form = UNITS[lang][unit]
    if isinstance(form, str):
        return form.format(n=n)
    if lang == 'ru':
        one = n % 10 == 1 and n % 100 != 11        # в течение 1 часа / 21 дня, but 2, 5, 11, 24 часов
        text = form[0 if one else 1]
    elif lang == 'fr':
        text = form[0 if n < 2 else 1]
    else:
        text = form[0 if n == 1 else 1]
    return text.format(n=n).replace(' ', NBSP, 1)


def date(lang, iso):
    d = datetime.date.fromisoformat(iso)
    if lang in ('zh-CN', 'zh-TW'):
        return '%d 年 %d 月 %d 日' % (d.year, d.month, d.day)
    if lang == 'ja':
        return '%d年%d月%d日' % (d.year, d.month, d.day)
    if lang == 'ko':
        return '%d년 %d월 %d일' % (d.year, d.month, d.day)
    m = MONTHS[lang][d.month - 1]
    return {'en': '%(m)s %(d)d, %(y)d', 'es': '%(d)d de %(m)s de %(y)d', 'fr': ('1er' if d.day == 1 else '%(d)d') + ' %(m)s %(y)d',
            'de': '%(d)d. %(m)s %(y)d', 'pt': '%(d)d de %(m)s de %(y)d', 'ru': '%(d)d %(m)s %(y)d г.'}[lang] % {'m': m, 'd': d.day, 'y': d.year}


def _clock(lang, hm):
    h, m = (int(x) for x in hm.split(':'))
    if lang == 'en':
        if h in (0, 24) and m == 0:
            return 'midnight'
        if h == 12 and m == 0:
            return 'noon'
        hh = h % 12 or 12
        return ('%d' % hh if m == 0 else '%d:%02d' % (hh, m)) + (' a.m.' if h < 12 or h == 24 else ' p.m.')
    if lang == 'fr':
        return '%d h' % h if m == 0 else '%d h %02d' % (h, m)
    if lang == 'pt':
        return '%dh' % h if m == 0 else '%dh%02d' % (h, m)
    if lang == 'de':
        return '%d' % h if m == 0 else '%d:%02d' % (h, m)
    if lang == 'ko':
        return '%02d:%02d' % (h, m)
    return '%d:%02d' % (h, m)


def hours(lang, spec):
    kind = spec.get('days', 'daily')
    a, b = _clock(lang, spec.get('from', '09:00')), _clock(lang, spec.get('to', '18:00'))
    rng = {'es': 'de %s a %s', 'fr': 'de %s à %s', 'de': 'von %s bis %s Uhr', 'pt': 'das %s às %s', 'ru': 'с %s до %s',
           'ja': '%s〜%s', 'ko': '%s~%s'}.get(lang, '%s–%s') % (a, b)
    off = float(spec.get('utc_offset', 8))
    z = 'UTC%+d' % off if off == int(off) else 'UTC%+d:%02d' % (int(off), abs(off - int(off)) * 60)
    return HOURS[lang][kind].format(t=rng, z=z)


def im(lang, wechat, telegram):
    wl, tl = IM_LABEL.get(lang, ('WeChat: ', 'Telegram: '))
    parts = []
    if wechat:
        parts.append(wl + _esc(wechat))
    if telegram:
        t = telegram.lstrip('@')
        parts.append('%s<a href="https://t.me/%s" rel="noopener">@%s</a>' % (tl, _esc(t), _esc(t)))
    return '<br>'.join(parts)


def _esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def value(lang, key):
    """The rendered fact, or None when it is not configured."""
    c = config()
    if key == 'company':
        name = (c.get('company_name_latin') if lang not in ('zh-CN', 'zh-TW', 'ja') and c.get('company_name_latin') else c.get('company_name')) or ''
        if not name:
            return None
        return _esc(name) + ((' · ' + _esc(c['registration'])) if c.get('registration') else '')
    if key == 'bandwidth':
        bw = c.get('bandwidth_mbps') or {}
        if not bw.get('down'):
            return None
        if not bw.get('up'):            # only the line speed is stated, e.g. gigabit
            return (GIGABIT[lang] if int(bw['down']) == 1000 else '{d} Mbps').format(d=_num(lang, bw['down']))
        return BANDWIDTH[lang].format(d=_num(lang, bw['down']), u=_num(lang, bw['up']))
    if key == 'email':
        e = c.get('support_email') or ''
        return ('<a href="mailto:%s">%s</a>' % (_esc(e), _esc(e))) if e else None
    if key == 'hours':
        return hours(lang, c['support_hours']) if c.get('support_hours') else None
    if key == 'im':
        return im(lang, c.get('wechat'), c.get('telegram')) if (c.get('wechat') or c.get('telegram')) else None
    if key == 'date':
        return date(lang, c['effective_date']) if c.get('effective_date') else None
    if key in ('retention_days', 'grace_days'):
        n = c.get({'retention_days': 'retention_days', 'grace_days': 'colocation_grace_days'}[key])
        return str(int(n)) if n else None
    if key in ('law', 'venue'):
        j = c.get('jurisdiction') or ''
        table = LAW if key == 'law' else VENUE
        return table[j][lang] if j in table else None
    if key == 'region':
        r = c.get('data_region') or ''
        return REGION[r][lang] if r in REGION else None
    unit_of = {'hosting_reply': ('hosting_reply_hours', 'h'), 'privacy_reply': ('privacy_reply_days', 'd'), 'deletion': ('account_deletion_days', 'd'),
               'refund_window': ('refund_window_hours', 'h'), 'refund_processing': ('refund_processing_business_days', 'bd'),
               'outage': ('outage_threshold_hours', 'h')}
    if key in unit_of:
        name, unit = unit_of[key]
        return duration(lang, c[name], unit) if c.get(name) else None
    raise KeyError(key)


CJK = re.compile('[぀-ヿ㐀-鿿가-힯]')
WIDE = re.compile('[\u3000-\u303f\uff00-\uffef]')
ASCII_START = re.compile(r'^(?:<a [^>]*>)?[A-Za-z0-9@]')
ASCII_END = re.compile(r'[A-Za-z0-9)](?:</a>)?$')


def fill(html, lang):
    """Swap every configured label in a localised page for its value. Records what is still missing."""
    labels = LABEL_KEY.get(lang, {})
    cache = {}

    def one(m):
        lead, label, trail = m.group(1), m.group(2), m.group(3)
        key = labels.get(label)
        if key is None:
            return m.group(0)
        if key not in cache:
            cache[key] = value(lang, key)
        v = cache[key]
        if v is None:
            MISSING.setdefault(lang, set()).add(key)
            return m.group(0)
        if lang in ('zh-CN', 'zh-TW', 'ja'):
            # Chinese and Japanese keep a space around the value only next to Latin text or digits (Chinese also between Han and Latin)
            p = html[:m.start(1)][-1:]
            n = html[m.end(3):][:1]
            asian_p, asian_n = bool(CJK.match(p) or WIDE.match(p)), bool(CJK.match(n) or WIDE.match(n))
            left = ' ' if (lead and not asian_p) or (lang != 'ja' and CJK.match(p) and ASCII_START.search(v)) else ''
            right = ' ' if (trail and not asian_n) or (lang != 'ja' and CJK.match(n) and ASCII_END.search(v)) else ''
            return left + v + right
        return lead + v + trail
    filled = re.sub(r'( ?)(\[[^\[\]<>]{2,80}\])( ?)', one, html)
    if 'company' in cache and cache['company'] is None:
        # Hide the unconfigured company field and its separator in the copyright line.
        company_label = LABELS[lang][0]
        filled = filled.replace(f' · {company_label}</p>', '</p>')
    footer_email = '@@FOOTER_SUPPORT_EMAIL@@'
    if footer_email in filled:
        filled = filled.replace(footer_email, value(lang, 'email') or '')
    return filled


def unknown(html, lang):
    """Bracketed labels left in a finished page that fill() does not know (a typo in a language file)."""
    found = set()
    text = re.sub(r'<script.*?</script>|<style.*?</style>|<pre.*?</pre>|<[^>]+>', ' ', html, flags=re.S)   # code samples are not labels
    for label in re.findall(r'\[[^\[\]\n]{2,80}\]', text):
        if label not in LABEL_KEY.get(lang, {}) and not re.match(r'^\[\d+\]$', label):
            found.add(label)
    if found:
        UNKNOWN.setdefault(lang, set()).update(found)
    return found


REQUIRED = {'company': '公司名称 company_name', 'email': '客服邮箱 support_email', 'im': '微信 wechat 或 Telegram telegram（至少一个）',
            'bandwidth': '带宽 bandwidth_mbps', 'date': '条款生效日期 effective_date', 'law': '适用法律与管辖 jurisdiction',
            'venue': '适用法律与管辖 jurisdiction', 'region': '数据存储地区 data_region'}
