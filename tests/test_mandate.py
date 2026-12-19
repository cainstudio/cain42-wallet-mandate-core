import pytest
from walletmandate.engine import MandateManager

def test_authorize_and_limits():
    m=MandateManager()
    mand=m.issue(agent='a', max_amount=100, currency='USD', allowed_merchants=['shop*'], allowed_categories=['food'], ttl_seconds=100, max_uses=2, now=0)
    r=m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=50, merchant='shop1', category='food', now=1)
    assert r['allow'] is True
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=150, merchant='shop1', category='food', now=2)['reason']=='amount exceeds max_amount'
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=20, merchant='evil', category='food', now=2)['reason']=='merchant not allowed'
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=20, merchant='shop1', category='food', now=3)['allow'] is True
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=20, merchant='shop1', category='food', now=4)['reason']=='max uses exceeded'


def test_expire_revoke_mismatch():
    m=MandateManager(); mand=m.issue(agent='a', max_amount=100, ttl_seconds=10, now=0)
    assert m.authorize(mandate_id=mand['mandate_id'], agent='b', amount=10, now=1)['reason']=='agent mismatch'
    m.revoke(mand['mandate_id'], now=2)
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=10, now=3)['reason']=='mandate revoked'
    mand2=m.issue(agent='a', max_amount=100, ttl_seconds=1, now=0)
    assert m.authorize(mandate_id=mand2['mandate_id'], agent='a', amount=10, now=2)['reason']=='mandate expired'


def test_stress():
    m=MandateManager(); mand=m.issue(agent='a', max_amount=1000, ttl_seconds=999999, now=0)
    for i in range(2000):
        r=m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=1, now=1+i)
        assert r['allow'] is True
    # max_amount still per tx
    assert m.authorize(mandate_id=mand['mandate_id'], agent='a', amount=1001, now=5000)['allow'] is False
