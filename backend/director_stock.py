"""Explicit per-scene search and transparent metadata ranking; no auto downloads."""
import re
from stock_providers import search as commercial
from visual_stock import search as commons

def candidates(provider,kind,query):
    q=' '.join(str(query or '').split())
    if not 2<=len(q)<=100:raise ValueError('Enter a search phrase')
    result=commons(q) if provider=='commons' else commercial(provider,kind,q)
    terms=set(re.findall(r'\w+',q.casefold()))
    def score(r):
        text=set(re.findall(r'\w+',r.get('title','').casefold()))
        overlap=len(terms&text)/max(1,len(terms))
        pixels=min(1,(r.get('width') or 0)*(r.get('height') or 0)/(1920*1080))
        return round(.85*overlap+.15*pixels,3)
    rows=[{**r,'metadataRank':score(r)} for r in result['items']]
    rows.sort(key=lambda r:r['metadataRank'],reverse=True)
    return {'items':rows[:12],'query':q,'provider':provider,'kind':kind,'note':'Metadata relevance only; visually review source and license before selection.'}
