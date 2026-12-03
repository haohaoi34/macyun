"""Command line:
  python -m app.cli create-admin you@example.com
  python -m app.cli reset-2fa you@example.com      (an admin who lost the phone signs in with the password, then sets it up again)
  python -m app.cli admins                         (lists admins and whether two-step sign-in is on)
  python -m app.cli init-db                        (quick local trials only; production uses alembic)"""
import getpass
import sys

from sqlalchemy import select

from .db import Base, SessionLocal, engine
from .models import Session, User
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
        print('已把现有账户 %s 设为管理员，并更新了密码。' % email)
    else:
        db.add(User(email=email, password_hash=hash_password(pw), role='admin', lang='zh-CN'))
        print('已创建管理员 %s。' % email)
    db.commit()


def reset_2fa(email):
    db = SessionLocal()
    u = db.execute(select(User).where(User.email == email.strip().lower())).scalar_one_or_none()
    if not u:
        sys.exit('没有这个账户。')
    u.totp_enabled, u.totp_secret, u.totp_last = False, None, None
    db.query(Session).filter(Session.user_id == u.id).delete()
    db.commit()
    print('已重置 %s 的两步验证，并退出了它的所有登录。下次登录后台时需要重新设置。' % u.email)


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


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == 'create-admin':
        create_admin(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == 'reset-2fa':
        reset_2fa(sys.argv[2])
    elif len(sys.argv) == 2 and sys.argv[1] == 'admins':
        admins()
    elif len(sys.argv) == 2 and sys.argv[1] == 'init-db':
        init_db()
    else:
        sys.exit(__doc__)
