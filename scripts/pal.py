import json,sys
from lib import call,time
def p(i,m,*a,t=30):
    r=call(9410+i,m,list(a),timeout=t)
    if 'error' in r: raise Exception(r['error'].get('message'))
    return r['result']
