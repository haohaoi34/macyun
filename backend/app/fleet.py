"""Fleet: the macyun agent on every Mac (app/agent/agent.sh) and what the server does with it.

The agent calls out to us (the Macs sit on home broadband without a public address): it registers once with the
enrolment key, then sends a heartbeat every 30 seconds with its resource figures and receives at most one job at a
time. Jobs are a fixed list (JOB_KINDS); the agent never runs commands it is sent. New passwords and remote codes
are made on the Mac and reported back; they are stored encrypted on the machine row, never in the job table.

Life cycle of a Mac:
  factory reset + install agent -> register (status 初始化中, job `setup`) -> set-up done -> 空闲
  delivered to a customer -> 出租中 (remote access open)
  rental expires -> job `lock` (remote access closed, UU code replaced) -> renewal -> job `unlock` (new codes)
  released after the retention days -> 待清理 -> staff erase the Mac and run the installer again
"""
import base64
import hashlib
import logging
import os
import re
import secrets
from datetime import datetime, timedelta
from urllib.parse import quote, urlsplit

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session as DB

from . import mailer, notify, pricing, store
from .config import settings
from .models import AuditLog, Device, Machine, MachineJob, MachineMetric, MachineMetricHourly, User, now, spec_key
from .security import seal

log = logging.getLogger('macyun.fleet')

AGENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agent')
METRIC_DAYS = 8

JOB_KINDS = {
    'setup': '初始化',            # install software, create the customer account, open remote access
    'remote': '重新配置远程',      # start UU / 向日葵 again and report fresh codes
    'rotate': '更换连接密码',      # new UU code and a new password for the customer account
    'lock': '锁定',               # close remote access (expiry): UU off with a random code, 向日葵 stopped, SSH blocked
    'unlock': '解锁',             # open remote access again with new codes (renewal)
    'reboot': '重启',
    'shutdown': '关机',           # real power-off: someone has to press the power button to start it again
    'refresh': '刷新状态',
    'probe': '诊断',
    'update': '更新代理',
    'reset': '重置客户环境',       # delete the customer account with all its files, make a fresh one, new passwords and codes
}
JOB_STATUS = {'queued': ('排队中', 'gray'), 'sent': ('执行中', 'blue'), 'done': ('完成', 'green'), 'failed': ('失败', 'red'),
              'cancelled': ('已取消', 'gray')}
REASONS = {'manual': '手动', 'batch': '批量', 'registered': '新登记', 'expired': '到期', 'renewed': '续费', 'released': '回收',
           'swapped': '换机', 'refunded': '退款', 'extended': '延长到期', 'delivered': '交付', 'auto': '自动',
           'customer': '客户自助'}
# Jobs that may take a reboot and a person granting permissions on the Mac before they finish.
LONG_JOBS = {'setup': 90, 'remote': 60, 'update': 15, 'reset': 90}
CUSTOMER_JOBS = {'reboot': '1.0', 'reset': '1.2.0'}     # what customers may start themselves, and the agent version it needs
SECRET_KEYS = ('tenant_password', 'uu_code', 'sunlogin_code')


def _alert(db, subject, body):
    """Machine problems: mail to the alert address and a Telegram 异常提醒."""
    mailer.notify_admin_fleet(db, subject, body)
    notify.alert(db, '<b>%s</b>\n%s' % (notify.e(subject), notify.e(body)))


# ---------- settings ----------

def interval(db):
    try:
        return max(10, min(300, int(store.get(db, 'agent_interval'))))
    except ValueError:
        return 30


def offline_minutes(db):
    try:
        return max(1, min(1440, int(store.get(db, 'agent_offline_minutes'))))
    except ValueError:
        return 5


def online(m: Machine, minutes=5):
    return bool(m.agent_seen_at and now() - m.agent_seen_at < timedelta(minutes=minutes))


KEY_HOURS = (1, 24, 72, 168)


def enroll_key_until(db):
    """When the enrolment key stops working, or None when there is no key."""
    try:
        return datetime.fromisoformat(store.get(db, 'agent_enroll_key_until'))
    except (TypeError, ValueError):
        return None


def enroll_key(db, create=False, hours=24):
    """The enrolment key while it is valid, else ''. A key works for a limited time only: the install command ends up
    in a shell history on the Mac, and whoever has a valid key can register a Mac of their own."""
    k = store.get(db, 'agent_enroll_key')
    until = enroll_key_until(db)
    if k and until and until > now():
        return k
    if create:
        return new_enroll_key(db, hours)
    return ''


def new_enroll_key(db, hours=24, serial=''):
    if not settings.dev_mode:
        serial = serial.strip().upper()
        if not re.fullmatch(r'[A-Z0-9]{6,32}', serial):
            raise ValueError('bad_serial')
        hours = 1
    from .models import Setting
    db.get(Setting, 'agent_enroll_key', with_for_update=True)
    k = 'mk_' + secrets.token_urlsafe(24)
    store.put(db, 'agent_enroll_key', k)
    store.put(db, 'agent_enroll_key_until', (now() + timedelta(hours=hours)).isoformat())
    store.put(db, 'agent_enroll_serial', serial)
    return k


def install_command(db):
    return enroll_key(db) if settings.dev_mode else ''


def authorize_enrollment(db, fields):
    from .models import Setting
    if not settings.dev_mode:
        db.get(Setting, 'agent_enroll_key', with_for_update=True, populate_existing=True)
        serial = (fields.get('serial') or '').strip().upper()
        if not serial or serial != store.get(db, 'agent_enroll_serial'):
            return False
    key = enroll_key(db)
    if not key or not secrets.compare_digest((fields.get('key') or '').encode(), key.encode()):
        return False
    if not settings.dev_mode:
        store.put(db, 'agent_enroll_key_until', '')
        store.put(db, 'agent_enroll_serial', '')
    return True


# ---------- the agent script itself ----------

_script_cache = {}


def agent_script():
    """(text, version, sha256) of app/agent/agent.sh, re-read when the file changes."""
    path = os.path.join(AGENT_DIR, 'agent.sh')
    mtime = os.path.getmtime(path)
    if _script_cache.get('mtime') != mtime:
        text = open(path, encoding='utf-8').read().replace('\r\n', '\n')    # a Windows editor must not break bash
        m = re.search(r'^AGENT_VERSION="([^"]+)"', text, re.M)
        _script_cache.update(mtime=mtime, text=text, version=m.group(1) if m else '0',
                             sha=hashlib.sha256(text.encode('utf-8')).hexdigest())
    return _script_cache['text'], _script_cache['version'], _script_cache['sha']


def install_script():
    text = open(os.path.join(AGENT_DIR, 'install.sh'), encoding='utf-8').read().replace('\r\n', '\n')
    _, version, sha = agent_script()
    return text.replace('__SERVER__', settings.site_url).replace('__AGENT_SHA256__', sha).replace('__AGENT_VERSION__', version)


# ---------- installers the agent downloads ----------

_sha_cache = {}


def _file_sha(path):
    st = os.stat(path)
    key = (path, st.st_mtime, st.st_size)
    if key not in _sha_cache:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        _sha_cache[key] = h.hexdigest()
    return _sha_cache[key]


def package_files():
    """Installers found in the packages folder: [(name, bytes)]."""
    d = settings.agent_packages_dir
    if not os.path.isdir(d):
        return []
    out = []
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if os.path.isfile(p) and not name.startswith('.') and name.lower().endswith(('.dmg', '.pkg', '.zip')):
            out.append((name, os.path.getsize(p)))
    return out


def resolve_package(source):
    """A package setting is either an https:// link or the name of a file in the packages folder.
    Returns (url, sha256 or '-', problem or None)."""
    source = (source or '').strip()
    if not source:
        return None, None, None
    if source.startswith(('https://', 'http://')):
        # Software from another site is installed as root on every Mac: only with the checksum written next to the link.
        parts = source.split()
        link = parts[0]
        sha = parts[1].lower().removeprefix('sha256=') if len(parts) == 2 else ''
        if not (link.startswith('https://') or settings.dev_mode):
            return None, None, '只能用 https 链接'
        if not re.fullmatch(r'[0-9a-f]{64}', sha):
            return None, None, '外部链接后面要加一个空格和安装包的 SHA-256 校验值（在 Mac 上用 shasum -a 256 文件名 算出）'
        return link, sha, None
    if '/' in source or '\\' in source or source.startswith('.'):
        return None, None, '文件名不能包含路径'
    path = os.path.join(settings.agent_packages_dir, source)
    if not os.path.isfile(path):
        return None, None, '服务器上找不到这个文件'
    return '%s/agent-files/%s' % (settings.site_url, quote(source)), _file_sha(path), None


def packages(db, *, approved_pair=False):
    """[(id, url, sha256)] in install order: UU, 向日葵, then the extra lines."""
    out = []
    items = [('uu', store.get(db, 'agent_pkg_uu')), ('sunlogin', store.get(db, 'agent_pkg_sunlogin'))]
    if not approved_pair:
        items += [('extra%d' % i, line) for i, line in enumerate((store.get(db, 'agent_pkg_extra') or '').splitlines()) if line.strip()]
    for pid, src in items:
        url, sha, problem = resolve_package(src)
        if url and (not approved_pair or paired_installer_url(url, sha)):
            out.append((pid, url, sha))
    return out


def paired_installer_url(url, sha):
    """New paired Macs accept only explicit HTTPS installer artifacts with a checksum."""
    try:
        parsed = urlsplit(url)
        path = parsed.path.lower()
        return (parsed.scheme == 'https' and bool(parsed.hostname) and parsed.username is None
                and parsed.password is None and not parsed.fragment and '|' not in url
                and path.endswith(('.pkg', '.dmg', '.zip')) and bool(re.fullmatch(r'[0-9a-f]{64}', sha or '')))
    except ValueError:
        return False


# ---------- hardware ----------

STORAGE_SIZES = (128, 256, 512, 1024, 2048, 4096, 8192, 16384)


def nominal_storage(disk_bytes):
    """Apple's marketing size from the SSD's size in bytes (a "512GB" SSD reports about 500.3 GB)."""
    try:
        gb = int(disk_bytes) / 1e9
    except (TypeError, ValueError):
        return None
    for s in STORAGE_SIZES:
        if gb <= s * 1.0 + 1 and gb >= s * 0.85:
            return s
    return None


def parse_hw(hw='', gpu='', disk_bytes='', mem_bytes=''):
    """Model, chip, cores, memory and storage from `system_profiler SPHardwareDataType` and friends."""
    def find(pattern, text):
        m = re.search(pattern, text or '', re.I | re.M)
        return m.group(1).strip() if m else None
    out = {'model': find(r'^\s*Model Name:\s*(.+)$', hw), 'hw_model': find(r'^\s*Model Identifier:\s*(\S+)', hw),
           'serial': find(r'^\s*Serial Number \(system\):\s*(\S+)', hw)}
    chip = find(r'^\s*Chip:\s*(.+)$', hw)
    out['chip'] = re.sub(r'^Apple\s+', '', chip) if chip else None
    cores = find(r'^\s*Total Number of Cores:\s*(\d+)', hw)
    out['cpu'] = int(cores) if cores else None
    g = find(r'Total Number of Cores:\s*(\d+)', gpu)
    out['gpu'] = int(g) if g else None
    mem = find(r'^\s*Memory:\s*(\d+)\s*GB', hw)
    if mem:
        out['memory_gb'] = int(mem)
    else:
        try:
            out['memory_gb'] = round(int(mem_bytes) / (1 << 30))
        except (TypeError, ValueError):
            out['memory_gb'] = None
    out['storage_gb'] = nominal_storage(disk_bytes)
    lock = find(r'^\s*Activation Lock Status:\s*(\w+)', hw)
    out['activation_lock'] = None if lock is None else lock.lower() == 'enabled'
    return out


def spec_of(hw):
    keys = ('model', 'chip', 'cpu', 'gpu', 'memory_gb', 'storage_gb')
    return tuple(hw.get(k) for k in keys) if all(hw.get(k) for k in keys) else None


def sellable(spec):
    return spec is not None and tuple(spec) in set(pricing.all_specs())


# ---------- jobs ----------

def enqueue(db: DB, m: Machine, kind, reason='manual', actor_id=None, args=None):
    """Queue a job for the agent on this Mac. Returns the job, or None when the Mac has no agent."""
    if kind not in JOB_KINDS or not m.agent_token:
        return None
    pending = db.execute(select(MachineJob).where(MachineJob.machine_id == m.id, MachineJob.kind == kind,
                                                  MachineJob.status == 'queued')).scalars().first()
    if pending:
        return pending
    opposite = {'lock': 'unlock', 'unlock': 'lock'}.get(kind)
    if opposite:
        for j in db.execute(select(MachineJob).where(MachineJob.machine_id == m.id, MachineJob.kind == opposite,
                                                     MachineJob.status == 'queued')).scalars():
            j.status, j.done_at, j.message = 'cancelled', now(), '被后来的「%s」取代' % JOB_KINDS[kind]
    j = MachineJob(machine_id=m.id, kind=kind, reason=reason, actor_id=actor_id, args=args or {}, status='queued')
    db.add(j)
    db.flush()
    return j


def cancel_pending(db: DB, m: Machine, why):
    for j in db.execute(select(MachineJob).where(MachineJob.machine_id == m.id, MachineJob.status.in_(('queued', 'sent')))).scalars():
        j.status, j.done_at, j.message = 'cancelled', now(), why


def lock(db: DB, m: Machine | None, reason, actor_id=None):
    """Close remote access for the customer (rental ended, machine released or swapped)."""
    if m is not None and m.agent_token:
        return enqueue(db, m, 'lock', reason, actor_id)


def unlock(db: DB, m: Machine | None, reason, actor_id=None):
    """Open remote access again with new codes (renewal, end date moved forward). Only needed after a lock."""
    if m is None or not m.agent_token:
        return None
    if m.access == 'locked' or _queued(db, m, 'lock'):
        return enqueue(db, m, 'unlock', reason, actor_id)


def _queued(db, m, kind):
    return db.execute(select(MachineJob.id).where(MachineJob.machine_id == m.id, MachineJob.kind == kind,
                                                  MachineJob.status.in_(('queued', 'sent')))).first() is not None


def common_args(db, m: Machine):
    """What every job needs to know, filled in when the job is handed out."""
    args = {'tenant': m.ssh_user or store.get(db, 'agent_tenant_user') or 'mac',
            'tenant_admin': '0', 'uu_app': '', 'uu_cli': '', 'sunlogin_app': ''}
    if settings.dev_mode:
        for key in ('tenant_admin', 'uu_app', 'uu_cli', 'sunlogin_app'):
            args[key] = store.get(db, 'agent_' + key)
    return args


def args_lines(args):
    """key=value lines; a list value becomes one line per item. Newlines inside values are dropped."""
    out = []
    for k, v in args.items():
        for item in (v if isinstance(v, list) else [v]):
            if item is None:
                continue
            out.append('%s=%s' % (k, str(item).replace('\n', ' ').replace('\r', ' ')))
    return '\n'.join(out) + '\n'


def b64(s):
    s = '' if s is None else str(s)
    return base64.b64encode(s.encode('utf-8')).decode() if s else '-'


# ---------- agent requests ----------

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def public_ip(ip):
    """The address as text when it is a public internet address, else None (private networks, loopback, test names)."""
    import ipaddress
    try:
        a = ipaddress.ip_address((ip or '').strip())
    except ValueError:
        return None
    return str(a) if a.is_global else None


def learn_ip(db: DB, m: Machine, ip):
    """The address customers connect to is the public address the Mac reports from, so nobody has to type it. Only while
    the Mac is not rented: a customer may run a VPN on it, and then it reports from the VPN's address. An address typed
    in the back office (ip_auto off) is never replaced."""
    pub = public_ip(ip)
    if not pub or m.status == 'rented' or m.ip == pub:
        return
    if m.ip is not None and not m.ip_auto:
        return                                   # typed in the back office: it stays
    old = m.ip
    m.ip, m.ip_auto = pub, True
    if old:
        db.add(AuditLog(action='agent_ip', target='machine:%d' % m.id, detail='%s -> %s' % (old, pub)))


def unique_label(db: DB, name, serial):
    """A name for a Mac that registered itself: its computer name, with the end of the serial number when another
    machine already has that name (fresh Macs are all called "Mac mini")."""
    name = (name or '').strip()[:80] or serial
    taken = lambda x: db.execute(select(Machine.id).where(Machine.label == x)).first() is not None
    if not taken(name):
        return name
    longer = '%s %s' % (name[:74], serial[-4:])
    return longer if not taken(longer) else serial


def machine_for_token(db: DB, token):
    if not token or len(token) > 200:
        return None
    return db.execute(select(Machine).where(Machine.agent_token == digest(token))).scalar_one_or_none()


def register(db: DB, f, ip, *, approved_pair=False):
    """A freshly installed agent. Returns (machine, token)."""
    hw = parse_hw(f.get('hw'), f.get('gpu_cores'), f.get('disk_bytes'), f.get('mem_bytes'))
    serial = (f.get('serial') or hw.get('serial') or '').strip()[:32]
    if not re.fullmatch(r'[A-Za-z0-9]{6,32}', serial):
        raise ValueError('bad_serial')
    spec = spec_of(hw)
    m = db.execute(select(Machine).where(Machine.serial == serial).with_for_update()).scalar_one_or_none()
    if m is not None and m.agent_token and (not settings.dev_mode or m.status != 'recycle'):
        # Enrolled already: only a Mac released for wiping may register again by itself. Anything else needs an admin to
        # 解除代理绑定 first, so a leaked enrolment key cannot take over a Mac that is listed or rented.
        raise ValueError('already_registered')
    created = m is None
    rented = bool(m and m.status == 'rented')
    if created:
        model, chip, cpu, gpu, mem, ssd = spec or (hw.get('model') or 'Mac', hw.get('chip') or '未知', hw.get('cpu') or 0,
                                                   hw.get('gpu') or 0, hw.get('memory_gb') or 0, hw.get('storage_gb') or 0)
        m = Machine(label=unique_label(db, f.get('hostname'), serial), serial=serial, model=model, chip=chip, cpu=cpu, gpu=gpu,
                    memory_gb=mem, storage_gb=ssd, status='setup', purchased_at=now(),
                    note=None if sellable(spec) else '自动识别的配置不在价目表里，请核对后手动修改配置')
        db.add(m)
    elif not rented and spec and sellable(spec) and m.spec_key != spec_key(*spec):
        old = m.spec_key
        m.model, m.chip, m.cpu, m.gpu, m.memory_gb, m.storage_gb = spec
        db.add(AuditLog(action='agent_spec', target='machine:%d' % m.id, detail='%s -> %s' % (old, m.spec_key)))
    token = 'ma_' + secrets.token_urlsafe(32)
    m.agent_token = digest(token)
    m.agent_version = (f.get('v') or '')[:32]
    m.agent_seen_at, m.agent_ip = now(), ip
    m.hostname = (f.get('hostname') or '')[:80] or None
    m.hw_model = hw.get('hw_model')
    m.os_version = (f.get('os') or '')[:40] or None
    m.activation_lock = hw.get('activation_lock')
    m.alerts = {}
    try:      # when macOS's set-up assistant last finished: newer than the last rental's end = the Mac was erased since
        m.setup_done_at = datetime.fromtimestamp(int(f.get('setup_done') or ''), tz=now().tzinfo) if f.get('setup_done') else None
    except (ValueError, OverflowError, OSError):
        m.setup_done_at = None
    db.flush()
    learn_ip(db, m, ip)
    cancel_pending(db, m, '代理重新登记，旧任务作废')
    if not rented:
        # A re-installed Mac: whatever was stored for it belongs to the previous installation.
        m.ssh_password = m.uu_password = m.sunlogin_code = None
        m.uu_code = m.sunlogin_id = None
        m.access, m.provisioned_at = None, None
        if m.status in ('recycle', 'maintenance', 'available'):
            m.status = 'setup'
        setup = {'list': '1'}
        if approved_pair:
            setup['paired_install'] = '1'
        enqueue(db, m, 'setup', 'registered', args=setup)
    db.add(AuditLog(action='agent_register', target='machine:%d' % m.id,
                    detail='%s %s%s' % (serial, '新机器' if created else '重新登记', '（出租中）' if rented else '')))
    if rented:
        _alert(db, '出租中的机器重新登记了代理：%s' % m.label,
                                  '机器 %s（序列号 %s）正在出租中，代理却重新登记了。可能有人在这台机器上重装了代理。\n'
                                  '请确认客户的连接信息是否仍然有效。' % (m.label, serial))
    return m, token


def _num(f, k, cast=float):
    try:
        v = cast(f.get(k))
        return v if v >= 0 else None
    except (TypeError, ValueError):
        return None


def _pct(used, total):
    return round(used * 100.0 / total, 1) if used is not None and total else None


def heartbeat(db: DB, m: Machine, f, ip):
    """Store what the agent reports and answer with its settings and at most one job. Returns response lines."""
    t = now()
    prev = dict(m.metrics or {})
    last_seen = m.agent_seen_at
    m.agent_seen_at, m.agent_ip = t, ip
    learn_ip(db, m, ip)
    m.agent_version = (f.get('v') or m.agent_version or '')[:32]
    for attr, key, n in (('lan_ip', 'lan_ip', 64), ('hostname', 'hostname', 80), ('os_version', 'os', 40), ('console_user', 'console', 64)):
        setattr(m, attr, (f.get(key) or '')[:n] or None)
    if f.get('hw'):
        hw = parse_hw(f.get('hw'), f.get('gpu_cores'), f.get('disk_bytes'), f.get('mem_bytes'))
        m.activation_lock = hw.get('activation_lock')
        m.hw_model = hw.get('hw_model') or m.hw_model
    m.tools = {k: (f.get(k) or '')[:200] for k in ('uu', 'uu_cli', 'sunlogin', 'ssh', 'tenant', 'access', 'resume', 'sha')}

    mem_used, mem_total = _num(f, 'mem_used', int), _num(f, 'mem_total', int)
    disk_used, disk_total = _num(f, 'disk_used', int), _num(f, 'disk_total', int)
    rx, tx = _num(f, 'rx', int), _num(f, 'tx', int)
    snap = {'at': t.isoformat(), 'cpu': _num(f, 'cpu'), 'gpu': _num(f, 'gpu'), 'mem_used': mem_used, 'mem_total': mem_total,
            'mem': _pct(mem_used, mem_total), 'disk_used': disk_used, 'disk_total': disk_total, 'disk': _pct(disk_used, disk_total),
            'uptime': _num(f, 'uptime', int), 'load': (f.get('load') or '')[:40], 'rx': rx, 'tx': tx, 'rx_bps': None, 'tx_bps': None,
            'sampled_at': prev.get('sampled_at')}
    try:
        dt = (t - datetime.fromisoformat(prev['at'])).total_seconds()
        if dt > 0 and rx is not None and prev.get('rx') is not None and rx >= prev['rx']:
            snap['rx_bps'] = int((rx - prev['rx']) / dt)
        if dt > 0 and tx is not None and prev.get('tx') is not None and tx >= prev['tx']:
            snap['tx_bps'] = int((tx - prev['tx']) / dt)
    except (KeyError, TypeError, ValueError):
        pass
    last = prev.get('sampled_at')
    try:
        due = not last or (t - datetime.fromisoformat(last)).total_seconds() >= 55
    except ValueError:
        due = True
    if due:
        db.add(MachineMetric(machine_id=m.id, at=t, cpu=snap['cpu'], mem=snap['mem'], disk=snap['disk'], gpu=snap['gpu'],
                             rx=snap['rx_bps'], tx=snap['tx_bps']))
        snap['sampled_at'] = t.isoformat()
    m.metrics = snap

    alerts = dict(m.alerts or {})
    was_offline, mailed = alerts.pop('offline', None), alerts.pop('offline_mailed', None)
    maint = _maint_until(alerts)
    if maint and maint < t:
        alerts.pop('maint_until', None)
    if was_offline and mailed:
        _alert(db, '机器恢复在线：%s' % m.label, '机器 %s 的代理已恢复联系。' % m.label)
    m.alerts = alerts

    _, version, sha = agent_script()
    lines = ['ok', 'interval %d' % interval(db), 'agent %s %s' % (version, sha), 'time %d' % int(t.timestamp())]
    outdated = (f.get('sha') and f['sha'] != sha) or (not f.get('sha') and m.agent_version and m.agent_version != version)
    if (settings.dev_mode and store.get(db, 'agent_auto_update') == '1' and outdated
            and not db.execute(select(MachineJob.id).where(MachineJob.machine_id == m.id, MachineJob.kind == 'update',
                                                           MachineJob.created_at > t - timedelta(hours=1))).first()):
        enqueue(db, m, 'update', 'auto')
    if not f.get('busy'):
        pending = select(MachineJob).where(MachineJob.machine_id == m.id, MachineJob.status == 'queued')
        if not settings.dev_mode:
            pending = pending.where(MachineJob.kind != 'update')
        j = db.execute(pending.order_by(MachineJob.id).limit(1).with_for_update()).scalars().first()
        if j:
            args = common_args(db, m)
            package_args = []
            if j.kind == 'setup':
                paired = (j.args or {}).get('paired_install') == '1'
                if paired or settings.dev_mode:
                    package_args = packages(db, approved_pair=paired)
            args['pkg'] = ['%s|%s|%s' % p for p in package_args]
            if j.kind == 'update':
                args['sha256'] = sha
            args.update({k: v for k, v in (j.args or {}).items() if k not in args})
            j.args = args
            j.status, j.sent_at = 'sent', t
            lines.append('job %d %s %s' % (j.id, j.kind, b64(args_lines(args))))
    return lines


def result(db: DB, m: Machine, f):
    """The agent's report on a job. stage=partial keeps the job running (set-up reports the account before rebooting)."""
    try:
        jid = int(f.get('job') or 0)
    except ValueError:
        return 'error bad_job'
    j = db.execute(select(MachineJob).where(MachineJob.id == jid, MachineJob.machine_id == m.id).with_for_update()).scalar_one_or_none()
    if not j or j.status != 'sent':
        return 'error unknown_job'
    ok = f.get('ok') == '1'
    partial = f.get('stage') == 'partial'
    msg = (f.get('msg') or '').strip()[:2000]
    changed = []
    # Credentials: stored encrypted on the machine; the job keeps only what changed.
    if f.get('tenant_user'):
        m.ssh_user = f['tenant_user'][:64]
        changed.append('ssh_user')
    if f.get('tenant_password'):
        m.ssh_password = seal(f['tenant_password'][:128])
        changed.append('ssh_password')
    if f.get('uu_id'):
        m.uu_code = f['uu_id'][:64]
        changed.append('uu_code')
    if f.get('uu_code') and j.kind != 'lock':
        m.uu_password = seal(f['uu_code'][:64])
        changed.append('uu_password')
    if f.get('sunlogin_id'):
        m.sunlogin_id = f['sunlogin_id'][:64]
        changed.append('sunlogin_id')
    if f.get('sunlogin_code'):
        m.sunlogin_code = seal(f['sunlogin_code'][:128])
        changed.append('sunlogin_code')
    if f.get('access') in ('open', 'locked'):
        m.access = f['access']
    res = dict(j.result or {})
    if changed:
        res['changed'] = sorted(set(res.get('changed', []) + changed))
    for k in ('uu_raw', 'sunlogin_raw', 'detail'):
        if f.get(k):
            res[k] = f[k][:4000]
    if f.get('probe'):
        res['probe'] = f['probe'][:60000]
    j.result = res
    j.message = msg or j.message
    if partial:
        j.sent_at = now()               # it is alive; the timeout starts again
        return 'ok'
    j.status = 'done' if ok else 'failed'
    j.done_at = now()
    if j.kind == 'reset':
        _reset_finished(db, m, j, ok, msg)
    if ok and j.kind in ('setup', 'remote', 'reset'):
        m.provisioned_at = now()
        m.access = 'open'
        if j.kind == 'setup' and (j.args or {}).get('list') == '1' and m.status == 'setup':
            dev_enrollment = settings.dev_mode and j.args.get('paired_install') != '1'
            auto = dev_enrollment and store.get(db, 'agent_auto_list') == '1'
            wiped = dev_enrollment and erased_since_last_rental(db, m)
            if wiped and m.dirty:
                m.dirty = False
                db.add(AuditLog(action='machine_wiped', target='machine:%d' % m.id, detail='代理检测到 macOS 已抹掉重装'))
            if auto and wiped and sellable((m.model, m.chip, m.cpu, m.gpu, m.memory_gb, m.storage_gb)) and not m.activation_lock:
                m.status = 'available'
                db.add(AuditLog(action='agent_listed', target='machine:%d' % m.id, detail='初始化完成，自动上架'))
                db.flush()
                from . import fulfill
                fulfill.serve_preorders(db)
            else:
                m.status = 'maintenance'
                j.message = (j.message or '') + '（未自动上架：%s）' % (
                    '自动上架已关闭' if not auto else '上一位客户用过，没有检测到抹掉重装' if not wiped
                    else '存在激活锁' if m.activation_lock else '配置不在价目表里')
    elif ok and j.kind == 'unlock':
        m.access = 'open'
    elif ok and j.kind == 'lock':
        m.access = 'locked'
    elif not ok and j.kind in ('lock', 'unlock'):
        _alert(db, '机器%s失败：%s' % (JOB_KINDS[j.kind], m.label),
                                  '机器 %s 的「%s」任务失败：%s\n请到后台机器页面查看。' % (m.label, JOB_KINDS[j.kind], msg or '没有说明'))
    return 'ok'


def _reset_finished(db: DB, m: Machine, j: MachineJob, ok, msg):
    """A reset the customer started from the account page is over: tell them (new passwords are on the account page)."""
    d = db.execute(select(Device).where(Device.machine_id == m.id, Device.status == 'active').order_by(Device.id.desc())).scalars().first()
    if ok and d:
        mailer.send_reset_done(db, d)
        from . import webhooks
        webhooks.emit(db, d.user_id, 'device.reset', webhooks.device_data(d))
    elif not ok:
        _alert(db, '客户重置机器失败：%s' % m.label, '客户自己发起的「重置客户环境」没有完成：%s\n客户：%s\n请到后台机器页面查看，必要时到现场处理。' % (
            msg or '没有说明', d.user.email if d else '—'))


WINDOW = {'reboot': 15, 'reset': 120}      # minutes a customer's own restart / reset may take


def maintenance_window(m: Machine, kind):
    """The customer started a restart or reset: no offline alert until the window ends."""
    alerts = dict(m.alerts or {})
    alerts['maint_until'] = (now() + timedelta(minutes=WINDOW.get(kind, 15))).isoformat()
    m.alerts = alerts


def _maint_until(alerts):
    try:
        return datetime.fromisoformat((alerts or {}).get('maint_until') or '')
    except ValueError:
        return None


def version_at_least(v, want):
    def parts(x):
        return tuple(int(p) for p in re.findall(r'\d+', x or '')[:3]) or (0,)
    return parts(v) >= parts(want)


def customer_can(m: Machine | None, kind):
    """Whether a customer may start this job on their Mac from the account page right now. Returns None or a reason."""
    if m is None or not m.agent_token:
        return 'no_agent'
    if not version_at_least(m.agent_version, CUSTOMER_JOBS[kind]):
        return 'agent_old'
    if m.access == 'locked':
        return 'locked'
    return None


def erased_since_last_rental(db: DB, m: Machine):
    """True for a Mac nobody has rented, or one whose macOS was set up again after its last rental ended."""
    if not m.dirty:
        return True
    last = m.released_at or db.execute(select(func.max(Device.ends_at)).where(Device.machine_id == m.id)).scalar()
    return bool(m.setup_done_at and last and m.setup_done_at > last)


# ---------- background checks ----------

def maintenance(db: DB):
    """Every minute: time out jobs the agent never finished, raise alerts, drop old samples."""
    t = now()
    out = {'timeouts': 0, 'alerts': 0}
    for j in db.execute(select(MachineJob).where(MachineJob.status == 'sent')).scalars():
        limit = LONG_JOBS.get(j.kind, 15)
        if j.sent_at and j.sent_at < t - timedelta(minutes=limit):
            j.status, j.done_at = 'failed', t
            j.message = (j.message + '；' if j.message else '') + '超时：代理 %d 分钟内没有回报结果' % limit
            out['timeouts'] += 1
    off = timedelta(minutes=offline_minutes(db))
    rented = dict(db.execute(select(Device.machine_id, User.email).join(User)
                             .where(Device.status == 'active', Device.machine_id.is_not(None))).all())
    for m in db.execute(select(Machine).where(Machine.agent_token.is_not(None))).scalars():
        alerts = dict(m.alerts or {})
        before = dict(alerts)
        if m.agent_seen_at and t - m.agent_seen_at > off:
            if 'offline' not in alerts:
                alerts['offline'] = t.isoformat()
            maint = _maint_until(alerts)
            if m.id in rented and not alerts.get('offline_mailed') and not (maint and maint > t):
                alerts['offline_mailed'] = True
                _alert(db, '出租中的机器离线：%s' % m.label,
                                          '机器 %s 已经 %d 分钟没有联系服务器。\n客户：%s\n最后联系：%s\n\n'
                                          '可能是断电、断网或客户关了机，请尽快到现场查看。' % (
                                              m.label, int((t - m.agent_seen_at).total_seconds() // 60), rented[m.id],
                                              mailer.datetime_('zh-CN', m.agent_seen_at)))
                out['alerts'] += 1
        if m.activation_lock and not alerts.get('alock'):
            alerts['alock'] = t.isoformat()
            _alert(db, '机器开启了激活锁：%s' % m.label,
                                      '机器 %s 的「查找」/激活锁已开启。抹掉这台 Mac 后需要原 Apple 账户密码才能重新激活。\n'
                                      '%s请在客户退租前让对方在「系统设置 → Apple 账户 → 查找」里关闭。' % (
                                          m.label, '当前客户：%s\n' % rented[m.id] if m.id in rented else ''))
            out['alerts'] += 1
        elif not m.activation_lock:
            alerts.pop('alock', None)
        disk = (m.metrics or {}).get('disk')
        if disk is not None and disk >= 95 and m.id in rented and not alerts.get('disk'):
            alerts['disk'] = t.isoformat()
            _alert(db, '磁盘快满了：%s' % m.label, '机器 %s 的磁盘已用 %.0f%%。客户：%s' % (m.label, disk, rented[m.id]))
            out['alerts'] += 1
        elif disk is not None and disk < 90:
            alerts.pop('disk', None)
        if alerts != before:
            m.alerts = alerts
    db.execute(delete(MachineMetric).where(MachineMetric.at < t - timedelta(days=METRIC_DAYS)))
    return out


METRIC_HOURLY_DAYS = 120


def rollup(db: DB):
    """Fold the per-minute samples of every finished hour into machine_metrics_hourly (once per hour, from the hourly
    task), so the machine page can draw 30 and 90 days after the minute samples are gone. Returns the rows written."""
    from sqlalchemy import text
    t = now()
    last = db.execute(select(func.max(MachineMetricHourly.hour))).scalar_one_or_none()
    start = max(last + timedelta(hours=1) if last else t - timedelta(days=METRIC_DAYS), t - timedelta(days=METRIC_DAYS))
    end = t.replace(minute=0, second=0, microsecond=0)
    if start >= end:
        return 0
    n = db.execute(text(
        "INSERT INTO machine_metrics_hourly (machine_id, hour, samples, cpu, cpu_max, mem, disk, gpu, rx, tx) "
        "SELECT machine_id, date_trunc('hour', at), count(*), avg(cpu), max(cpu), avg(mem), max(disk), avg(gpu), avg(rx)::bigint, avg(tx)::bigint "
        "FROM machine_metrics WHERE at >= date_trunc('hour', CAST(:a AS timestamptz)) AND at < :b "
        "GROUP BY machine_id, date_trunc('hour', at) ON CONFLICT (machine_id, hour) DO NOTHING"), {'a': start, 'b': end}).rowcount
    db.execute(delete(MachineMetricHourly).where(MachineMetricHourly.hour < t - timedelta(days=METRIC_HOURLY_DAYS)))
    return n


# ---------- deliverable machines ----------

def not_deliverable(db: DB, m: Machine):
    """Why this machine cannot be handed to a customer right now, or None when it can (same rules as deliverable())."""
    if m.status != 'available':
        return '状态不是「空闲」'
    if m.spare:
        return '是备用机（只用来给客户换机）'
    if m.agent_token:
        if not online(m, offline_minutes(db)):
            return '代理离线'
        if m.access == 'locked':
            return '远程仍是锁定状态'
        if m.activation_lock:
            return '开着激活锁'
    return None


def deliverable(db: DB):
    """SQL condition: a machine that can be handed to a paying customer right now. Machines without an agent
    (entered by hand) count as before; with an agent they must be online, open and free of Activation Lock."""
    cutoff = now() - timedelta(minutes=offline_minutes(db))
    return and_(Machine.status == 'available', Machine.spare.is_(False),
                or_(Machine.agent_token.is_(None),
                    and_(Machine.agent_seen_at > cutoff,
                         or_(Machine.access.is_(None), Machine.access != 'locked'),
                         or_(Machine.activation_lock.is_(None), Machine.activation_lock.is_(False)))))
