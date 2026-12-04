"""Small SVG charts drawn on the server. The back office allows no inline scripts (strict CSP), so the charts are
plain SVG with <title> tooltips. Colours follow the admin style (base.html)."""
from datetime import timedelta, timezone
from html import escape

from markupsafe import Markup

CST = timezone(timedelta(hours=8))
INK, SUB, LINE, BLUE = '#1d1d1f', '#6e6e73', '#e8e8ed', '#0071e3'


def _value(v):
    """A number, or None for None / missing template values."""
    try:
        return None if v is None else float(v)
    except Exception:
        return None


def rate(bps):
    """Bytes per second in words."""
    bps = _value(bps)
    if bps is None:
        return '—'
    v = bps * 8
    for unit in ('bps', 'Kbps', 'Mbps', 'Gbps'):
        if v < 1000 or unit == 'Gbps':
            return ('%.0f %s' if v >= 100 or unit == 'bps' else '%.1f %s') % (v, unit)
        v /= 1000


def nbytes(n):
    v = _value(n)
    if v is None:
        return '—'
    for unit in ('B', 'KB', 'MB', 'GB', 'TB'):
        if v < 1024 or unit == 'TB':
            return ('%.0f %s' if v >= 100 or unit == 'B' else '%.1f %s') % (v, unit)
        v /= 1024


def _nice(top):
    """A round axis maximum at or above top."""
    if top <= 0:
        return 1
    mag = 1
    while mag * 10 <= top:
        mag *= 10
    for f in (1, 2, 2.5, 5, 10):
        if f * mag >= top:
            return f * mag
    return 10 * mag


def line_chart(series, start, end, ymax=None, fmt=lambda v: '%.0f%%' % v, height=150, width=640, gap_seconds=240, label=''):
    """series: [(name, colour, [(datetime, value | None)])]; x runs from start to end. ymax None = scale to the data."""
    left, right, top, bottom = 70, 10, 10, 24
    w, h = width - left - right, height - top - bottom
    values = [v for _, _, pts in series for _, v in pts if v is not None]
    if ymax is None:
        ymax = _nice(max(values) if values else 1)
    span = max((end - start).total_seconds(), 1)
    x = lambda t: left + w * min(max((t - start).total_seconds() / span, 0), 1)
    y = lambda v: top + h - h * min(max(v / ymax, 0), 1)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="%s" style="display: block; max-width: %dpx">' % (
        width, height, escape(label), width)]
    for i in range(5):
        v = ymax * i / 4
        yy = y(v)
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>' % (left, width - right, yy, yy, LINE))
        out.append('<text x="%d" y="%.1f" font-size="11" fill="%s" text-anchor="end" dominant-baseline="middle">%s</text>' % (
            left - 6, yy, SUB, escape(fmt(v))))
    hours = span / 3600
    step = timedelta(hours=6) if hours <= 30 else timedelta(days=1) if hours <= 24 * 8 else timedelta(days=7)
    tick = start.astimezone(CST).replace(minute=0, second=0, microsecond=0)
    tick = tick.replace(hour=0) if step >= timedelta(days=1) else tick.replace(hour=tick.hour - tick.hour % 6)
    while tick <= end:
        if tick >= start:
            xx = x(tick)
            text = tick.strftime('%H:%M') if step < timedelta(days=1) else tick.strftime('%m-%d')
            out.append('<text x="%.1f" y="%d" font-size="11" fill="%s" text-anchor="middle">%s</text>' % (xx, height - 6, SUB, text))
        tick += step
    for name, colour, pts in series:
        segs, cur, last_t = [], [], None
        for t, v in pts:
            if v is None or (last_t is not None and (t - last_t).total_seconds() > gap_seconds):
                if cur:
                    segs.append(cur)
                cur = []
            if v is not None:
                cur.append((t, v))
            last_t = t
        if cur:
            segs.append(cur)
        for seg in segs:
            line = ' '.join('%.1f,%.1f' % (x(t), y(v)) for t, v in seg)
            if len(seg) > 1:
                area = '%.1f,%.1f %s %.1f,%.1f' % (x(seg[0][0]), top + h, line, x(seg[-1][0]), top + h)
                out.append('<polygon points="%s" fill="%s" fill-opacity="0.08"/>' % (area, colour))
                out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.6" stroke-linejoin="round"/>' % (line, colour))
            else:
                out.append('<circle cx="%.1f" cy="%.1f" r="2" fill="%s"/>' % (x(seg[0][0]), y(seg[0][1]), colour))
        if pts:
            t, v = next(((t, v) for t, v in reversed(pts) if v is not None), (None, None))
            if t is not None:
                out.append('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"><title>%s %s：%s</title></circle>' % (
                    x(t), y(v), colour, escape(name), t.astimezone(CST).strftime('%m-%d %H:%M'), escape(fmt(v))))
    if not values:
        out.append('<text x="%d" y="%d" font-size="12" fill="%s" text-anchor="middle">暂无数据</text>' % (
            left + w // 2, top + h // 2, SUB))
    out.append('</svg>')
    return Markup(''.join(out))


def bar_chart(months, fmt, height=200, width=720):
    """Stacked monthly bars: machine rent (dark) and AI subscriptions (light). months: revenue.monthly()."""
    left, right, top, bottom = 64, 10, 18, 26
    w, h = width - left - right, height - top - bottom
    ymax = _nice(max([m['total'] for m in months] or [1]) or 1)
    n = max(len(months), 1)
    slot = w / n
    bw = min(slot * 0.62, 40)
    y = lambda v: top + h - h * min(max(v / ymax, 0), 1)
    out = ['<svg viewBox="0 0 %d %d" width="100%%" role="img" aria-label="每月收款" style="display: block; max-width: %dpx">' % (
        width, height, width)]
    for i in range(5):
        v = ymax * i / 4
        yy = y(v)
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/>' % (left, width - right, yy, yy, LINE))
        out.append('<text x="%d" y="%.1f" font-size="11" fill="%s" text-anchor="end" dominant-baseline="middle">%s</text>' % (
            left - 6, yy, SUB, escape(fmt(v))))
    for i, m in enumerate(months):
        cx = left + slot * i + slot / 2
        x0 = cx - bw / 2
        tip = '%d年%s：收款 %s（机器租金 %s，AI 订阅 %s），%d 笔' % (m['year'], m['label'], fmt(m['total']), fmt(m['rent']), fmt(m['ai']), m['orders'])
        out.append('<g><title>%s</title>' % escape(tip))
        if m['rent']:
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="%s"/>' % (x0, y(m['rent']), bw, top + h - y(m['rent']), BLUE))
        if m['ai']:
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#9cc7f5"/>' % (x0, y(m['total']), bw, y(m['rent']) - y(m['total'])))
        out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="transparent"/></g>' % (cx - slot / 2, top, slot, h))
        out.append('<text x="%.1f" y="%d" font-size="11" fill="%s" text-anchor="middle">%s</text>' % (cx, height - 8, SUB, m['label']))
    out.append('</svg>')
    return Markup(''.join(out))


def meter(pct, warn=80, bad=92):
    """A thin usage bar for tables."""
    pct = _value(pct)
    if pct is None:
        return Markup('<span class="sub">—</span>')
    colour = '#d70015' if pct >= bad else '#b25000' if pct >= warn else '#1f8a3b'
    return Markup('<span class="meter" title="%.0f%%"><i style="width: %.0f%%; background: %s"></i></span> %.0f%%' % (
        pct, min(max(pct, 0), 100), colour, pct))
