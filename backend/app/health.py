"""Checks that run in the background and show on the dashboard: are backups recent, and does every account balance
still equal the sum of its ledger lines (and no ledger line ever changed afterwards)."""
import json
import logging
import time
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DB

from . import notify, store
from .config import settings
from .models import AuditLog, BalanceTxn, User, now

log = logging.getLogger('macyun.health')
BACKUP_MAX_AGE = timedelta(hours=3)          # backups run hourly; three missed in a row is a problem
_started = time.monotonic()


def backup_state(db: DB):
    """{'at', 'name', 'bytes', 'offsite', 'ok', 'problem'} of the last backup deploy/backup.sh reported."""
    try:
        b = json.loads(store.get(db, 'last_backup') or '{}')
        at = datetime.fromisoformat(b['at']) if b.get('at') else None
    except (ValueError, TypeError):
        b, at = {}, None
    b['at'] = at
    if at is None:
        b['problem'] = '还没有收到任何一次数据库备份的记录。请确认已经运行 deploy/server-setup.sh，并在 deploy/.env 填好 BACKUP_* 设置。'
    elif now() - at > BACKUP_MAX_AGE:
        b['problem'] = '最近一次数据库备份是 %d 小时前，备份可能停了。请查看服务器上的 /var/log/macyun-backup.log。' % ((now() - at).total_seconds() // 3600)
    elif not b.get('offsite'):
        b['problem'] = '最近的备份只存在服务器本机，没有传到异地。请在 deploy/.env 填好 BACKUP_S3_* 设置。'
    else:
        b['problem'] = None
    b['ok'] = not b['problem']
    return b


def check_backups(db: DB):
    if settings.dev_mode:
        return 0
    b = backup_state(db)
    if b['ok'] or (b['at'] is None and time.monotonic() - _started < BACKUP_MAX_AGE.total_seconds()):
        return 0
    notify.security_once('backup', '<b>数据库备份异常</b>\n' + notify.e(b['problem']), minutes=360)
    return 1


def reconcile(db: DB):
    """Users whose balance is not the sum of their ledger lines, or whose ledger lines do not chain (each line's
    balance_after must be the previous one plus its amount). Returns the list of e-mail addresses that do not add up."""
    sums = dict(db.execute(select(BalanceTxn.user_id, func.coalesce(func.sum(BalanceTxn.amount), 0)).group_by(BalanceTxn.user_id)).all())
    bad = []
    for uid, email, balance in db.execute(select(User.id, User.email, User.balance).where((User.balance != 0) | User.id.in_(list(sums) or [0]))).all():
        if int(sums.get(uid, 0)) != int(balance):
            bad.append((email, int(balance), int(sums.get(uid, 0))))
    # every line must continue from the previous one: a line edited in the database afterwards breaks the chain
    prev = {}
    for uid, amount, after in db.execute(select(BalanceTxn.user_id, BalanceTxn.amount, BalanceTxn.balance_after).order_by(BalanceTxn.id)).all():
        if prev.get(uid, 0) + int(amount) != int(after):
            email = db.execute(select(User.email).where(User.id == uid)).scalar_one()
            if all(b[0] != email for b in bad):
                bad.append((email, None, None))
        prev[uid] = int(after)
    if bad:
        detail = '; '.join('%s 余额 %s ≠ 流水合计 %s' % (e, b, s) if b is not None else '%s 流水前后接不上' % e for e, b, s in bad[:20])
        log.error('reconciliation: %s', detail)
        db.add(AuditLog(action='reconcile', target='%d accounts' % len(bad), detail=detail[:2000]))
        notify.security_once('reconcile', '<b>对账不平</b>\n%d 个账户的余额和余额明细对不上：\n%s\n\n这不该发生，可能有人直接改了数据库。请立即检查。'
                             % (len(bad), notify.e(detail[:1500])), minutes=360)
    return [b[0] for b in bad]
