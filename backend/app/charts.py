"""Number formatting for the back office templates. The charts themselves are drawn in the browser by
admin/static/charts.js (ECharts, self-hosted); the server only hands them JSON."""
from markupsafe import Markup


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


def meter(pct, warn=80, bad=92):
    """A thin usage bar for tables."""
    pct = _value(pct)
    if pct is None:
        return Markup('<span class="sub">—</span>')
    colour = 'var(--critical)' if pct >= bad else 'var(--warning)' if pct >= warn else 'var(--good)'
    return Markup('<span class="meter" title="%.0f%%"><i style="width: %.0f%%; background: %s"></i></span> %.0f%%' % (
        pct, min(max(pct, 0), 100), colour, pct))
