from __future__ import annotations
import hashlib, json, math, time, uuid, fnmatch
from typing import Any, Dict, List, Optional

def _finite(x) -> bool:
    """True only for a real, finite number. NaN compares False to everything, so it must never reach a limit check."""
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def _canon(o): return json.dumps(o, sort_keys=True, separators=(',',':')).encode()
def _h(o): return hashlib.sha256(_canon(o)).hexdigest()

class MandateManager:
    def __init__(self):
        self.mandates: Dict[str,Dict[str,Any]] = {}
        self.audit: List[Dict[str,Any]] = []

    def issue(self, *, agent:str, max_amount:float, currency:str='USD', allowed_merchants:List[str]=None, allowed_categories:List[str]=None, ttl_seconds:int=3600, max_uses:Optional[int]=None, now:Optional[float]=None) -> Dict[str,Any]:
        now=time.time() if now is None else now
        if not _finite(max_amount): raise ValueError('max_amount must be a finite number')
        if max_amount <= 0: raise ValueError('max_amount must be positive')
        mid='mand_'+uuid.uuid4().hex[:16]
        m={'mandate_id':mid,'agent':agent,'max_amount':float(max_amount),'currency':currency,
           'allowed_merchants':allowed_merchants or ['*'],'allowed_categories':allowed_categories or ['*'],
           'issued_at':now,'expires_at':now+int(ttl_seconds),'max_uses':max_uses,'uses':0,'spent':0.0,'status':'active'}
        m['hash']=_h(m); self.mandates[mid]=m
        self.audit.append({'event':'issue','mandate_id':mid,'ts':now})
        return dict(m)

    def revoke(self, mandate_id:str, *, reason:str='revoked', now:Optional[float]=None):
        now=time.time() if now is None else now
        m=self.mandates.get(mandate_id)
        if not m: raise KeyError('not found')
        m['status']='revoked'; m['revocation_reason']=reason; m['revoked_at']=now
        self.audit.append({'event':'revoke','mandate_id':mandate_id,'ts':now})
        return dict(m)

    def authorize(self, *, mandate_id:str, agent:str, amount:float, currency:str='USD', merchant:str='', category:str='', now:Optional[float]=None) -> Dict[str,Any]:
        now=time.time() if now is None else now
        m=self.mandates.get(mandate_id)
        if not m: return {'allow':False,'reason':'mandate not found'}
        if m['status']!='active': return {'allow':False,'reason':f"mandate {m['status']}"}
        if now >= float(m['expires_at']): m['status']='expired'; return {'allow':False,'reason':'mandate expired'}
        if agent != m['agent']: return {'allow':False,'reason':'agent mismatch'}
        if currency != m['currency']: return {'allow':False,'reason':'currency mismatch'}
        if not _finite(amount): return {'allow':False,'reason':'amount must be a finite number'}
        if amount <= 0: return {'allow':False,'reason':'amount must be positive'}
        if amount > float(m['max_amount']): return {'allow':False,'reason':'amount exceeds max_amount'}
        if m['max_uses'] is not None and int(m['uses']) >= int(m['max_uses']): m['status']='exhausted'; return {'allow':False,'reason':'max uses exceeded'}
        if m['allowed_merchants'] != ['*'] and not merchant: return {'allow':False,'reason':'merchant required by this mandate'}
        if merchant and not any(fnmatch.fnmatch(merchant,p) for p in m['allowed_merchants']): return {'allow':False,'reason':'merchant not allowed'}
        if m['allowed_categories'] != ['*'] and not category: return {'allow':False,'reason':'category required by this mandate'}
        if category and not any(fnmatch.fnmatch(category,p) for p in m['allowed_categories']): return {'allow':False,'reason':'category not allowed'}
        m['uses']=int(m['uses'])+1; m['spent']=float(m['spent'])+float(amount)
        self.audit.append({'event':'authorize','mandate_id':mandate_id,'amount':amount,'merchant':merchant,'ts':now})
        return {'allow':True,'reason':'authorized','mandate_id':mandate_id,'remaining_uses': (None if m['max_uses'] is None else int(m['max_uses'])-int(m['uses']))}
