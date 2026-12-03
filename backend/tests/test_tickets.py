"""Support tickets: opened from My Devices, answered in the back office, followed up by both sides."""
import re

from sqlalchemy import select

from app.models import OutMail, Ticket
from test_flow import M4, add_machine, admin_login, csrf, signup


def rent(client, db):
    add_machine(db)
    no = client.post('/api/orders', json=dict(M4, months=1)).json()['no']
    client.post('/api/dev/pay/' + no)
    return client.get('/api/devices').json()['devices'][0]['id']


def test_ticket_lifecycle(client, db):
    signup(client, db, email='buyer@example.com', lang='fr')
    dev = rent(client, db)
    r = client.post('/api/tickets', json={'category': 'network', 'device_id': dev, 'lang': 'fr',
                                          'body': 'Depuis ce matin, la connexion SSH est très lente.'})
    assert r.status_code == 200, r.text
    t = r.json()['ticket']
    assert t['status'] == 'open' and t['device']['id'] == dev and t['messages'][0]['staff'] is False
    no = t['no']
    assert re.fullmatch(r'T\d{14}', no)
    assert [x['no'] for x in client.get('/api/tickets').json()['tickets']] == [no]
    db.expire_all()
    staff_mail = db.execute(select(OutMail).where(OutMail.to == 'ops@minibay.test', OutMail.subject.contains(no))).scalars().one()
    assert '新工单' in staff_mail.subject and '网络与速度' in staff_mail.subject and 'SSH' in staff_mail.body

    # staff reply from the back office: the customer gets it by email, in French
    client.post('/api/auth/logout')
    admin_login(client, db)
    assert no in client.get('/admin/tickets').text
    page = client.get('/admin/tickets/' + no)
    assert page.status_code == 200 and 'buyer@example.com' in page.text and 'Mac mini' in page.text
    assert '工单' in client.get('/admin/').text
    r = client.post('/admin/tickets/' + no, data={'csrf': csrf(client, '/admin/tickets/' + no), 'action': 'reply',
                                                  'body': 'Une liaison était saturée, tout est rétabli. Pouvez-vous refaire un test ?'},
                    follow_redirects=False)
    assert r.status_code == 303
    db.expire_all()
    assert db.execute(select(Ticket)).scalar_one().status == 'answered'
    mail = db.execute(select(OutMail).where(OutMail.kind == 'ticket')).scalars().one()
    assert mail.to == 'buyer@example.com' and mail.subject == 'Nouvelle réponse à votre ticket ' + no
    assert 'tout est rétabli' in mail.body and '/fr/account/?tab=tickets' in mail.body and '{' not in mail.body
    # a reply without text is refused, and nothing is sent
    r = client.post('/admin/tickets/' + no, data={'csrf': csrf(client, '/admin/tickets/' + no), 'action': 'reply', 'body': ' '},
                    follow_redirects=False)
    assert 'err=' in r.headers['location']
    client.post('/admin/logout', data={'csrf': csrf(client, '/admin/')})

    # the customer answers, closes, and reopens by replying again
    r = client.post('/api/auth/login', json={'email': 'buyer@example.com', 'password': 'goodpass123'})
    assert r.status_code == 200, r.text
    t = client.get('/api/tickets').json()['tickets'][0]
    assert [m['staff'] for m in t['messages']] == [False, True] and t['status'] == 'answered'
    t = client.post('/api/tickets/%s/reply' % no, json={'body': 'Toujours lent, environ 50 Mbit/s.'}).json()['ticket']
    assert t['status'] == 'open' and len(t['messages']) == 3
    assert client.post('/api/tickets/%s/close' % no).json()['ticket']['status'] == 'closed'
    t = client.post('/api/tickets/%s/reply' % no, json={'body': 'Le problème est revenu ce soir.'}).json()['ticket']
    assert t['status'] == 'open'
    db.expire_all()
    assert db.execute(select(OutMail).where(OutMail.to == 'ops@minibay.test', OutMail.subject.contains('工单有新回复'))).scalars().all()


def test_ticket_checks_and_other_customers(client, db):
    signup(client, db, email='a@example.com')
    dev = rent(client, db)
    assert client.post('/api/tickets', json={'category': 'network', 'body': 'abc'}).json()['error'] == 'ticket_short'
    assert client.post('/api/tickets', json={'category': 'nonsense', 'body': 'Something is wrong here.'}).status_code == 400
    assert client.post('/api/tickets', json={'category': 'other', 'body': 'No device involved here.'}).json()['ticket']['device'] is None
    no = client.post('/api/tickets', json={'category': 'hardware', 'device_id': dev, 'body': 'The fan is very loud.'}).json()['ticket']['no']
    r = client.post('/api/tickets', json={'category': 'other', 'body': 'x' * 10}, headers={'X-MB': ''})
    assert r.status_code == 400          # state-changing calls need the X-MB header
    client.post('/api/auth/logout')

    # someone else can neither see nor touch these tickets, nor open one about a device that is not theirs
    signup(client, db, email='b@example.com')
    assert client.get('/api/tickets').json()['tickets'] == []
    assert client.post('/api/tickets/%s/reply' % no, json={'body': 'Let me in please.'}).status_code == 404
    assert client.post('/api/tickets/%s/close' % no).status_code == 404
    assert client.post('/api/tickets', json={'category': 'hardware', 'device_id': dev, 'body': 'Not my device at all.'}).status_code == 404
    client.post('/api/auth/logout')
    assert client.get('/api/tickets').status_code == 401

    # flooding is stopped
    signup(client, db, email='c@example.com')
    codes = [client.post('/api/tickets', json={'category': 'other', 'body': 'Message number %d here.' % i}).status_code for i in range(7)]
    assert codes[:5] == [200] * 5 and codes[5] == 429
    db.expire_all()
    t = db.execute(select(Ticket).where(Ticket.no == no)).scalar_one()
    assert len(t.messages) == 1 and t.status == 'open'


def test_long_messages_are_cut(client, db):
    signup(client, db, email='d@example.com')
    t = client.post('/api/tickets', json={'category': 'other', 'body': 'y' * 9000}).json()['ticket']
    assert len(t['messages'][0]['body']) == 4000


def test_reply_mail_in_every_language(client, db):
    from app import mailer
    from app.mail_texts import T
    signup(client, db, email='e@example.com')
    no = client.post('/api/tickets', json={'category': 'connect', 'body': 'Cannot reach the machine.'}).json()['ticket']['no']
    db.expire_all()
    t = db.execute(select(Ticket).where(Ticket.no == no)).scalar_one()
    for lang in T:
        t.lang = lang
        mailer.send_ticket_reply(t, 'Reply text 123')
    db.flush()
    mails = db.execute(select(OutMail).where(OutMail.kind == 'ticket')).scalars().all()
    assert len(mails) == len(T)
    for m in mails:
        assert no in m.subject and 'Reply text 123' in m.body and '{' not in m.body + m.subject, m.body
    db.rollback()
