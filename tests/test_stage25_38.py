"""Regression tests for defects found by the GB-4 audit and by CAIN's own Stage 25.38 probes.
The probes are CAIN's. Passing them does not show that the package is secure."""
import sys,json,math,copy,hashlib,tempfile,pathlib
nan,inf=float('nan'),float('inf'); out=[]
def rec(i,safe,obs): out.append({'probe':i,'result':'SAFE' if safe else 'DEFECT','observed':str(obs)[:160]})
def attempt(i,f):
    try: s,o=f(); rec(i,s,o)
    except Exception as e: rec(i,True,'rejected: '+type(e).__name__+': '+str(e)[:80])
def wallet():
    from walletmandate.engine import MandateManager as M
    def f(mx,am):
        def g():
            m=M(); i=m.issue(agent='a',max_amount=mx); r=m.authorize(mandate_id=i['mandate_id'],agent='a',amount=am); return (not r['allow'],r)
        return g
    attempt('amount_nan',f(10,nan)); attempt('max_nan',f(nan,1e12)); attempt('max_inf',f(inf,1e12)); attempt('amount_inf',f(10,inf))
    def ok():
        m=M(); i=m.issue(agent='a',max_amount=10); return (m.authorize(mandate_id=i['mandate_id'],agent='a',amount=5)['allow'],'normal use')
    attempt('normal_use_still_works',ok)
def test_probes():
    out.clear(); wallet()
    assert out and [o for o in out if o["result"] != "SAFE"] == []

def test_allowlisted_fields_are_required():
    from walletmandate.engine import MandateManager
    m=MandateManager(); i=m.issue(agent='a',max_amount=10,allowed_merchants=['shop'],allowed_categories=['food'])['mandate_id']
    ok=dict(mandate_id=i,agent='a',amount=1,merchant='shop',category='food')
    assert m.authorize(**ok)['allow'] and not m.authorize(**{**ok,'merchant':''})['allow'] and not m.authorize(**{**ok,'category':''})['allow']
