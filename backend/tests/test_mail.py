"""Customer email: HTML + text, unsubscribe and settings links, retries and bounces, the new lifecycle mails, the admin pages."""
import email
import re
import smtplib
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import select

from app import fulfill, mail_render, mail_samples, mailer
from app.config import settings
from app.mail_texts import T
from app.models import AuditLog, Device, HostingRequest, MailSuppression, Machine, Order, OutMail, User, now
from test_flow import M4, add_machine, admin_login, csrf, signup


def mails(db, **where):
    db.expire_all()
    q = select(OutMail).order_by(OutMail.id)
    for k, v in where.items():
        q = q.where(getattr(OutMail, k) == v)
    return db.execute(q).scalars().all()


def rent(client, db, lang='en', months=1):
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=months, lang=lang)).json()['no']
    client.post('/api/dev/pay/' + no)
    db.expire_all()
    return db.execute(select(Device)).scalars().first()


def qs(url):
    return {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}


# ---------- rendering ----------

def test_every_sample_renders_in_every_language():
    for lang in T:
        for e in mail_samples.CATALOG:
            subject, text, html = mail_samples.render(lang, e[0], to='a@example.com', user_id=7)
            assert subject and text and html.startswith('<!DOCTYPE html>'), (lang, e[0])
            assert '{' not in subject and '{' not in text, (lang, e[0], text)
            assert 'lang="%s"' % mail_render.HTML_LANG.get(lang, lang) in html
            assert 'color-scheme' in html and 'prefers-color-scheme: dark' not in html      # white only, no dark variant
            assert mail_render.QUOTE not in text and mail_render.QUOTE not in html
    # Korean keeps whole words together
    assert 'word-break:keep-all' in mail_samples.render('ko', 'delivered', to='a@example.com', user_id=7)[2]


def test_delivered_mail_is_multipart_with_html_and_no_secrets(client, db):
    signup(client, db, lang='ja')
    rent(client, db, lang='ja')
    m = mails(db, kind='delivered')[0]
    assert m.html and m.user_id and m.pref is None
    assert 'ssh-secret' not in m.body and 'ssh-secret' not in m.html
    msg = email.message_from_bytes(bytes(mailer.message(m)))
    assert msg.get_content_type() == 'multipart/alternative'
    parts = [p.get_content_type() for p in msg.walk() if not p.is_multipart()]
    assert parts == ['text/plain', 'text/html']
    assert msg['Auto-Submitted'] == 'auto-generated' and msg['Message-ID'] and msg['Date']
    assert msg['List-Unsubscribe'] is None                       # a delivery notice is not optional
    assert '注文番号' in m.html                                    # the order number sits under the heading


def test_optional_mail_carries_one_click_unsubscribe(client, db):
    signup(client, db, lang='en')
    d = rent(client, db)
    d.ends_at = now() + timedelta(days=2, hours=12)
    db.commit()
    assert fulfill.remind_expiring(db) == 1
    db.commit()
    m = mails(db, kind='expiring')[0]
    assert m.pref == 'expiry'
    msg = mailer.message(m)
    assert msg['List-Unsubscribe-Post'] == 'List-Unsubscribe=One-Click'
    url = msg['List-Unsubscribe'].strip('<>')
    assert url.startswith(settings.site_url + '/api/mail/unsubscribe?')
    assert 'Unsubscribe' in m.html and 'Email settings' in m.html


# ---------- unsubscribe and settings ----------

def test_unsubscribe_link_asks_first_and_one_click_post_works(client, db):
    signup(client, db, lang='fr')
    uid = db.execute(select(User.id)).scalar_one()
    p = qs(mail_render.unsubscribe_url(uid, 'expiry'))
    fresh = client.__class__(client.app)                         # mail clients send no X-MB header and no cookie
    r = fresh.get('/api/mail/unsubscribe', params=p)
    assert r.status_code == 200 and 'noindex' in r.text and "default-src 'none'" in r.headers['content-security-policy']
    assert '/fr/account/?tab=settings' in r.text and '/api/mail/prefs?' not in r.text
    db.expire_all()
    assert (db.get(User, uid).notify or {}).get('expiry', True) is True          # a GET (link scanners) changes nothing
    r = fresh.post('/api/mail/unsubscribe', params=p, data={'List-Unsubscribe': 'One-Click'})
    assert r.status_code == 200
    assert '/fr/account/?tab=settings' in r.text and '/api/mail/prefs?' not in r.text
    db.expire_all()
    assert db.get(User, uid).notify['expiry'] is False
    assert db.execute(select(AuditLog).where(AuditLog.action == 'mail_unsubscribe')).scalar_one()
    # a link for another key, or a tampered signature, does nothing
    bad = dict(p, k='signin')
    assert fresh.post('/api/mail/unsubscribe', params=bad).status_code == 400
    assert fresh.post('/api/mail/unsubscribe', params=dict(p, s='x' + p['s'][1:])).status_code == 400
    assert fresh.post('/api/mail/unsubscribe', params=dict(p, k='admin')).status_code == 400
    db.expire_all()
    assert db.get(User, uid).notify.get('signin', True) is True


def test_settings_page_saves_choices_and_mail_respects_them(client, db):
    signup(client, db, lang='de')
    u = db.execute(select(User)).scalar_one()
    p = qs(mail_render.prefs_url(u.id))
    fresh = client.__class__(client.app)
    page = fresh.get('/api/mail/prefs', params=p)
    assert page.status_code == 200 and 'E-Mail-Einstellungen' in page.text and 'lang="de"' in page.text
    r = fresh.post('/api/mail/prefs', params=p, data={'expiry': '1'})
    assert r.status_code == 200
    db.expire_all()
    u = db.get(User, u.id)
    assert u.notify == {'expiry': True, 'signin': False, 'service': False}
    assert not mailer.wants(u, 'signin') and mailer.wants(u, 'expiry')
    assert fresh.get('/api/mail/prefs', params=dict(p, s='nope')).status_code == 400


# ---------- delivery: retries and bounces ----------

class FakeSMTP:
    def __init__(self, fail=None):
        self.fail, self.sent = fail, []

    def send_message(self, msg):
        if self.fail:
            raise self.fail
        self.sent.append(msg)

    def quit(self):
        pass

    def close(self):
        pass


@pytest.fixture
def smtp(monkeypatch):
    box = {'conn': FakeSMTP()}
    monkeypatch.setattr(settings, 'smtp_host', 'smtp.example.com')
    monkeypatch.setattr(mailer, '_smtp', lambda: box['conn'])
    return box


def test_temporary_failure_backs_off_then_sends(client, db, smtp):
    mailer.queue(db, 'x@example.com', 'Hello', 'Body', 'admin')
    db.commit()
    smtp['conn'] = FakeSMTP(smtplib.SMTPServerDisconnected('Connection unexpectedly closed'))
    assert mailer.deliver(db) == 0
    db.commit()
    m = mails(db)[0]
    assert m.status == 'queued' and m.attempts == 1 and m.next_try_at > now() + timedelta(seconds=50)
    assert mailer.deliver(db) == 0                                # not due yet: nothing tried
    db.commit()
    assert mails(db)[0].attempts == 1
    m.next_try_at = now() - timedelta(seconds=1)
    db.commit()
    smtp['conn'] = FakeSMTP()
    assert mailer.deliver(db) == 1
    db.commit()
    m = mails(db)[0]
    assert m.status == 'sent' and m.attempts == 2 and m.next_try_at is None and m.error is None


def test_missing_smtp_in_production_keeps_mail_for_retry(db, monkeypatch, caplog):
    monkeypatch.setattr(settings, 'dev_mode', False)
    monkeypatch.setattr(settings, 'smtp_host', None)
    mailer.queue(db, 'test@example.test', 'Verification', 'private message fixture', 'code')
    with caplog.at_level('INFO'):
        db.commit()
        assert mailer.deliver(db) == 0
    db.commit()
    m = mails(db)[0]
    assert m.status == 'queued' and m.sent_at is None and m.next_try_at > now()
    assert 'private message fixture' not in caplog.text


def test_gives_up_after_the_last_retry(client, db, smtp):
    mailer.queue(db, 'x@example.com', 'Hello', 'Body', 'admin')
    db.commit()
    smtp['conn'] = FakeSMTP(smtplib.SMTPConnectError(421, b'busy'))
    for _ in range(len(mailer.RETRY_MINUTES) + 1):
        db.execute(OutMail.__table__.update().values(next_try_at=None))
        db.commit()
        mailer.deliver(db)
        db.commit()
    m = mails(db)[0]
    assert m.status == 'failed' and m.attempts == len(mailer.RETRY_MINUTES) + 1


def test_hard_bounce_stops_mail_to_that_address(client, db, smtp):
    signup(client, db, email='gone@example.com', lang='en')
    db.execute(OutMail.__table__.delete())
    u = db.execute(select(User)).scalar_one()
    mailer.send_welcome(db, u)
    mailer.queue(db, 'gone@example.com', 'Admin copy', 'x', 'admin')
    db.commit()
    smtp['conn'] = FakeSMTP(smtplib.SMTPRecipientsRefused({'gone@example.com': (550, b'5.1.1 User unknown')}))
    mailer.deliver(db)
    db.commit()
    welcome = mails(db, kind='welcome')[0]
    assert welcome.status == 'failed' and welcome.attempts == 1                    # no point retrying
    assert db.get(MailSuppression, 'gone@example.com').source == 'bounce'
    # from now on customer mail to it is not even attempted; verification codes still are
    mailer.send_welcome(db, u)
    mailer.queue(db, 'gone@example.com', 'Code', '123456', 'code')
    db.commit()
    assert [m.status for m in mails(db, kind='welcome')] == ['failed', 'suppressed']
    assert mails(db, kind='code')[-1].status == 'queued'


def test_retry_is_refused_while_the_address_is_blocked(client, db):
    admin_login(client, db)
    db.add(MailSuppression(email='gone@example.com', reason='550', source='bounce'))
    m = OutMail(to='gone@example.com', subject='Hi', body='x', kind='welcome', status='suppressed', attempts=0)
    db.add(m)
    db.commit()
    t = csrf(client, '/admin/mail/%d' % m.id)
    r = client.post('/admin/mail/%d/retry' % m.id, data={'csrf': t})
    db.expire_all()
    assert db.get(OutMail, m.id).status == 'suppressed'
    t = csrf(client, '/admin/mail/blocked')
    client.post('/admin/mail/blocked', data={'csrf': t, 'action': 'remove', 'email': 'gone@example.com'})
    client.post('/admin/mail/%d/retry' % m.id, data={'csrf': t})
    db.expire_all()
    assert db.get(MailSuppression, 'gone@example.com') is None
    m = db.get(OutMail, m.id)
    assert m.status == 'queued' and m.next_try_at is None
    assert r.status_code in (200, 303)


# ---------- the lifecycle mails ----------

def test_unpaid_reminder_then_cancellation(client, db):
    signup(client, db, lang='es')
    no = client.post('/api/orders', json=dict(M4, months=1, lang='es')).json()['no']
    o = db.execute(select(Order).where(Order.no == no)).scalar_one()
    o.created_at = now() - timedelta(minutes=settings.unpaid_minutes / 2 + 1)
    db.commit()
    assert fulfill.remind_unpaid(db) == 1
    db.commit()
    assert fulfill.remind_unpaid(db) == 0                         # once
    m = mails(db, kind='unpaid')[0]
    assert no in m.subject and 'orders/?no=' + no in m.body and 'Pagar ahora' in m.html
    o.created_at = now() - timedelta(minutes=settings.unpaid_minutes + 1)
    db.commit()
    assert fulfill.cancel_stale(db) == 1
    db.commit()
    c = mails(db, kind='cancelled')[0]
    assert no in c.subject + c.body and c.html


def test_preorder_ready_mail_differs_from_instant_delivery(client, db):
    signup(client, db, lang='en')
    no = client.post('/api/orders', json=dict(M4, months=1, lang='en')).json()['no']
    client.post('/api/dev/pay/' + no)
    add_machine(db)
    assert fulfill.serve_preorders(db) == 1
    db.commit()
    m = mails(db, kind='delivered')[0]
    assert m.subject == T['en']['ready_subject'].format(no=no)


def test_wipe_warning_and_release_mails(client, db, monkeypatch):
    monkeypatch.setattr(settings, 'retention_days', 7)
    signup(client, db, lang='zh-TW')
    d = rent(client, db, lang='zh-TW')
    d.ends_at = now() - timedelta(hours=2)
    db.commit()
    fulfill.expire(db)
    db.commit()
    assert fulfill.warn_wipe(db) == 0                             # far from the erase date
    d.ends_at = now() - timedelta(days=6, hours=2)
    db.commit()
    assert fulfill.warn_wipe(db) == 1
    db.commit()
    assert fulfill.warn_wipe(db) == 0
    assert len(mails(db, kind='wipe_soon')) == 1
    d.ends_at = now() - timedelta(days=8)
    db.commit()
    fulfill.expire(db)
    db.commit()
    db.expire_all()
    assert db.get(Device, d.id).status == 'released'
    assert len(mails(db, kind='released')) == 1


def test_admin_device_actions_tell_the_customer(client, db):
    signup(client, db, lang='ko')
    no = client.post('/api/orders', json=dict(M4, months=1, lang='ko', ai={'claude': {'tier': 1}})).json()['no']
    add_machine(db)
    client.post('/api/dev/pay/' + no)
    add_machine(db, label='TPE-02')
    client.post('/api/auth/logout')
    admin_login(client, db)
    d = db.execute(select(Device)).scalar_one()
    url = '/admin/devices/%d' % d.id
    t = csrf(client, url)
    client.post(url, data={'csrf': t, 'action': 'ai_on', 'provider': 'claude'})
    client.post(url, data={'csrf': t, 'action': 'ai_on', 'provider': 'claude'})          # already on: no second mail
    assert len(mails(db, kind='ai_ready')) == 1
    spare = db.execute(select(Machine).where(Machine.label == 'TPE-02')).scalar_one()
    client.post(url, data={'csrf': t, 'action': 'swap', 'machine_id': spare.id})
    assert len(mails(db, kind='swapped')) == 1
    client.post(url, data={'csrf': t, 'action': 'ends_at', 'ends_at': (now() + timedelta(days=60)).strftime('%Y-%m-%dT%H:%M')})
    ends = mails(db, kind='ends_changed')
    assert len(ends) == 1 and ends[0].to == 'buyer@example.com'
    client.post(url, data={'csrf': t, 'action': 'release'})
    assert len(mails(db, kind='released')) == 1
    assert all(m.html and '{' not in m.body for m in mails(db) if m.kind in ('ai_ready', 'swapped', 'ends_changed', 'released'))


def test_admin_cancel_sends_the_admin_wording(client, db):
    signup(client, db, lang='pt')
    no = client.post('/api/orders', json=dict(M4, months=1, lang='pt')).json()['no']
    client.post('/api/auth/logout')
    admin_login(client, db)
    t = csrf(client, '/admin/orders/' + no)
    client.post('/admin/orders/' + no, data={'csrf': t, 'action': 'cancel'})
    m = mails(db, kind='cancelled')[0]
    assert m.to == 'buyer@example.com' and no in m.subject + m.body


def test_welcome_ticket_and_hosting_confirmations(client, db):
    signup(client, db, lang='ru')
    assert len(mails(db, kind='welcome')) == 1
    dev = rent(client, db, lang='ru').id
    r = client.post('/api/tickets', json={'category': 'network', 'device_id': dev, 'lang': 'ru', 'body': 'SSH работает очень медленно.'})
    no = r.json()['ticket']['no']
    m = mails(db, kind='ticket_open')[0]
    assert m.to == 'buyer@example.com' and no in m.subject + m.body
    # hosting: a confirmation only to the signed-in customer's own address
    client.post('/api/hosting', json={'device_type': 'Mac Studio', 'quantity': 3, 'email': 'stranger@example.org', 'lang': 'ru'})
    assert mails(db, kind='hosting') == []
    client.post('/api/hosting', json={'device_type': 'Mac Studio', 'quantity': 3, 'email': 'Buyer@Example.com', 'lang': 'ru'})
    h = mails(db, kind='hosting')
    assert len(h) == 1 and '3' in h[0].body
    client.post('/api/auth/logout')
    client.post('/api/hosting', json={'device_type': 'Mac mini', 'quantity': 1, 'email': 'buyer@example.com', 'lang': 'ru'})
    assert len(mails(db, kind='hosting')) == 1
    assert db.execute(select(HostingRequest)).scalars().all()


# ---------- the admin pages ----------

def test_admin_mail_pages(client, db):
    admin_login(client, db)
    mailer.queue(db, 'a@example.com', 'Your Mac is ready', 'Body text', 'delivered', html='<!DOCTYPE html><p>hi</p>')
    db.add(OutMail(to='b@example.com', subject='Oops', body='x', kind='welcome', status='failed', attempts=6, error='boom'))
    db.commit()
    r = client.get('/admin/mail')
    assert r.status_code == 200 and 'Your Mac is ready' in r.text and '24 小时内已发送' in r.text
    assert 'Oops' in client.get('/admin/mail?status=failed').text and 'Your Mac' not in client.get('/admin/mail?status=failed').text
    assert 'Oops' not in client.get('/admin/mail?q=a@example').text
    mid = mails(db)[0].id
    page = client.get('/admin/mail/%d' % mid)
    assert page.status_code == 200 and '/admin/mail/%d/html' % mid in page.text
    h = client.get('/admin/mail/%d/html' % mid)
    assert h.status_code == 200 and 'sandbox' in h.headers['content-security-policy'] and '<base target="_blank">' in h.text
    # templates: every entry and language previews
    r = client.get('/admin/mail/templates?id=expiring&lang=fr')
    assert r.status_code == 200 and 'Français' in r.text
    for e in mail_samples.CATALOG:
        assert client.get('/admin/mail/templates/%s/html?lang=ja' % e[0]).status_code == 200
    assert client.get('/admin/mail/templates/nope/html').status_code == 404
    t = csrf(client, '/admin/mail/templates')
    client.post('/admin/mail/templates/delivered/test', data={'csrf': t, 'lang': 'de'})
    test = mails(db, kind='test')
    assert len(test) == 1 and test[0].to == 'boss@minibay.test' and test[0].subject.startswith('[测试]') and test[0].html
    # block and unblock by hand
    client.post('/admin/mail/blocked', data={'csrf': t, 'action': 'add', 'email': 'Spam@Example.com', 'reason': '客户要求'})
    db.expire_all()
    assert db.get(MailSuppression, 'spam@example.com').source == 'manual'
    assert 'spam@example.com' in client.get('/admin/mail/blocked').text
    client.post('/admin/mail/blocked', data={'csrf': t, 'action': 'remove', 'email': 'spam@example.com'})
    db.expire_all()
    assert db.get(MailSuppression, 'spam@example.com') is None
    assert db.execute(select(AuditLog).where(AuditLog.action == 'mail_suppress')).scalar_one()


def test_verification_code_content_is_never_shown_in_admin(client, db):
    admin_login(client, db)
    client.post('/api/auth/code', json={'email': 'new@example.com', 'purpose': 'register', 'lang': 'en'})
    code = re.search(r'\d{6}', mails(db, kind='code')[0].body).group(0)
    assert code not in client.get('/admin/mail').text
