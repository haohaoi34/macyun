"""Command line:
  python -m app.cli create-admin you@example.com
  python -m app.cli reset-2fa you@example.com      (an admin who lost the phone signs in with the password, then sets it up again)
  python -m app.cli reset-password you@example.com (an admin's password: email codes cannot reset admin accounts)
  python -m app.cli admins                         (lists admins and whether two-step sign-in is on)
  python -m app.cli alert "text"                   (a Telegram security message; deploy/backup.sh uses it)
  python -m app.cli backup-ok NAME BYTES yes|no    (deploy/backup.sh records a finished backup)
  python -m app.cli shop-texts [--overwrite]       (draft page texts for the usual shop products, see app/shop_drafts.py)
  python -m app.cli init-db                        (quick local trials only; production uses alembic)"""
import getpass
import json
import sys

from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import ApiKey, AuditLog, Session, User, now
from .security import hash_password, password_ok


def create_admin(email):
    email = email.strip().lower()
    pw = getpass.getpass('密码（至少 12 位，包含字母和数字）：')
    if not password_ok(pw) or len(pw) < 12:
        sys.exit('管理员密码太弱：至少 12 位，并且同时包含字母和数字。')
    if pw != getpass.getpass('再输入一次：'):
        sys.exit('两次输入的密码不一致。')
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if u:
        u.role, u.status, u.password_hash = 'admin', 'active', hash_password(pw)
        u.admin_role = 'owner'
        db.query(Session).filter(Session.user_id == u.id).delete()
        db.query(ApiKey).filter(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None)).update({ApiKey.revoked_at: now()})
        print('已把现有账户 %s 设为管理员，并更新了密码。' % email)
    else:
        db.add(User(email=email, password_hash=hash_password(pw), role='admin', admin_role='owner', lang='zh-CN'))
        print('已创建管理员 %s。' % email)
    db.commit()


def reset_2fa(email):
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == email.strip().lower())).scalar_one_or_none()
    if not u:
        sys.exit('没有这个账户。')
    u.totp_enabled, u.totp_secret, u.totp_last = False, None, None
    db.query(Session).filter(Session.user_id == u.id).delete()
    db.add(AuditLog(action='admin_2fa_reset', target=u.email, detail='server CLI'))
    db.commit()
    print('已重置 %s 的两步验证，并退出了它的所有登录。下次登录后台时需要重新设置。' % u.email)


def reset_password(email):
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == email.strip().lower())).scalar_one_or_none()
    if not u:
        sys.exit('没有这个账户。')
    pw = getpass.getpass('新密码（至少 12 位，包含字母和数字）：')
    if not password_ok(pw) or len(pw) < 12:
        sys.exit('密码太弱：至少 12 位，并且同时包含字母和数字。')
    if pw != getpass.getpass('再输入一次：'):
        sys.exit('两次输入的密码不一致。')
    u.password_hash = hash_password(pw)
    db.query(Session).filter(Session.user_id == u.id).delete()
    db.query(ApiKey).filter(ApiKey.user_id == u.id, ApiKey.revoked_at.is_(None)).update({ApiKey.revoked_at: now()})
    db.add(AuditLog(action='user_reset_password', target=u.email, detail='server CLI'))
    db.commit()
    print('已重设 %s 的密码，并退出了它的所有登录。' % u.email)


def alert(text):
    from . import notify
    db = SessionLocal()
    notify.security(db, notify.e(text[:1000]))
    db.commit()


def backup_ok(name, size, offsite):
    from . import store
    from .models import now
    db = SessionLocal()
    store.put(db, 'last_backup', json.dumps({'at': now().isoformat(), 'name': name[:120], 'bytes': int(size), 'offsite': offsite == 'yes'}))
    db.commit()


def admins():
    db = SessionLocal()
    rows = db.execute(select(User).where(User.role == 'admin').order_by(User.id)).scalars().all()
    for u in rows:
        print('%s\t%s\t两步验证%s' % (u.email, '正常' if u.status == 'active' else '已停用', '已开启' if u.totp_enabled else '未开启'))
    if not rows:
        print('还没有管理员。')
        sys.exit(2)


def init_db():
    """For quick local trials only; production uses `alembic upgrade head`."""
    Base.metadata.create_all(engine)
    print('tables created')


def shop_texts(overwrite=False):
    from . import shop_drafts
    db = SessionLocal()
    done = shop_drafts.apply(db, overwrite)
    db.commit()
    for slug, lang, fields in done:
        print('%-16s %-6s %s' % (slug, lang, ', '.join(fields)))
    print('写入了 %d 处商品页内容。' % len(done) if done else '没有需要写入的内容（商品不存在，或已经填好了）。')


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'create-admin':
        create_admin(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == 'reset-2fa':
        reset_2fa(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == 'reset-password':
        reset_password(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == 'alert':
        alert(sys.argv[2])
    elif len(sys.argv) == 5 and sys.argv[1] == 'backup-ok':
        backup_ok(*sys.argv[2:])
    elif len(sys.argv) == 2 and sys.argv[1] == 'admins':
        admins()
    elif len(sys.argv) in (2, 3) and sys.argv[1] == 'shop-texts' and sys.argv[2:] in ([], ['--overwrite']):
        shop_texts(sys.argv[2:] == ['--overwrite'])
    elif len(sys.argv) == 2 and sys.argv[1] == 'init-db':
        init_db()
    else:
        sys.exit(__doc__)
