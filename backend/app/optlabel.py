"""How an option of a shop product (CardSku) is named on a page, in an email or on a receipt.

The back office enters an option in Chinese and, optionally, in English. A membership length entered as "1 个月",
"3 个月" … is written out in every language by itself ("1 か月", "3개월", "3 Monate", "3 месяца"), so nobody has to
type ten versions; anything else (a face value such as $10) shows the Chinese text on zh-CN pages and the English text,
when there is one, on all the others."""
import re

_MONTHS = re.compile(r'^\s*(\d{1,3})\s*(?:个月|個月|months?|mo)\s*$', re.I)


def _ru(n):
    if n % 10 == 1 and n % 100 != 11:
        return '%d месяц' % n
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return '%d месяца' % n
    return '%d месяцев' % n


MONTHS = {
    'zh-CN': lambda n: '%d 个月' % n,
    'zh-TW': lambda n: '%d 個月' % n,
    'en': lambda n: '1 month' if n == 1 else '%d months' % n,
    'ja': lambda n: '%d か月' % n,
    'ko': lambda n: '%d개월' % n,
    'es': lambda n: '1 mes' if n == 1 else '%d meses' % n,
    'pt': lambda n: '1 mês' if n == 1 else '%d meses' % n,
    'fr': lambda n: '%d mois' % n,
    'de': lambda n: '1 Monat' if n == 1 else '%d Monate' % n,
    'ru': _ru,
}


def label(zh, en, lang):
    """The option's name in this language. zh is the Chinese text, en the English one (may be empty)."""
    m = _MONTHS.match(zh or '') or _MONTHS.match(en or '')
    if m and lang in MONTHS:
        return MONTHS[lang](int(m.group(1)))
    return zh if lang == 'zh-CN' else (en or zh)
