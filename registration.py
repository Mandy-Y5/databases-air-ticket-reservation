"""Registration checks. No external lookup unless the applicant selects it."""
import gzip, hashlib, json, os, re, threading, time, unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import phonenumbers as phones
from flask import request
from services import InputError

PASSWORD_HINT = '8–128 characters, including at least one letter (A–Z or a–z) and one digit (0–9).'
PASSPORT_HINT = '5–15 letters (A–Z) or digits. No spaces or punctuation.'
PHONE_HINT = 'Enter a mainland China number, or start with + and the international calling code, e.g. +1 212 555 0123.'


def norm(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


@lru_cache(maxsize=1)
def directory():
    with gzip.open(Path(__file__).parent / 'data/places.json.gz', 'rt', encoding='utf8') as f:
        countries, regions, cities = json.load(f)
    by_city = {}
    for key, names in cities.items():
        for name in names:
            if name:
                by_city.setdefault(norm(name), set()).add(key)
    return sorted(countries.values()), regions, by_city


def check_password(value):
    if not 8 <= len(value) <= 128 or not re.search('[a-zA-Z]',value) or not re.search('[0-9]',value):
        raise InputError('password', PASSWORD_HINT)


def check_phone(value):
    try:
        if not re.fullmatch(r'\+?[0-9 ()-]+',value):
            raise ValueError
        number = phones.parse(value, 'CN')
        if not phones.is_valid_number(number):
            raise ValueError
    except (phones.NumberParseException, ValueError):
        raise InputError('phone_number','Check the length and calling code. '+PHONE_HINT)


SAMPLE_ROADS = json.loads((Path(__file__).parent/'data/streets.json').read_text(encoding='utf8'))
SAMPLE_CITIES = {'CN.23':{'shanghai','上海','上海市'}, 'CN.22':{'beijing','北京','北京市'},
                 'US.NY':{'new york','new york city'}, 'GB.ENG':{'london'}}


def listed_road(keys,city,street):
    return any(norm(city) in SAMPLE_CITIES.get(k,set()) and norm(street) in map(norm,SAMPLE_ROADS[k])
               for k in keys)


_lock = threading.Lock()
_cache = {}
_last = 0.0


def street_match(street, city, state, codes):
    """User-initiated public road lookup. Cache only digests and outcomes."""
    global _last
    endpoint = os.environ.get('WAYPOINT_GEOCODER','https://nominatim.openstreetmap.org/search')
    params = dict(street=street, city=city, countrycodes=','.join(sorted(codes)),
                  format='jsonv2', limit=5, addressdetails=1, namedetails=1)
    if norm(city)!=norm(state):
        params['state']=state
    url=endpoint+'?'+urlencode(params)
    key=hashlib.sha256(url.encode()).digest()
    with _lock:
        if key in _cache:
            return _cache[key]
        if not endpoint or time.monotonic()-_last < 1.1:
            raise ValueError
        _last=time.monotonic()
        req=Request(url,headers={'User-Agent':'WaypointClassroom/1.0 (github.com/Mandy-Y5/databases-air-ticket-reservation)'})
        with urlopen(req,timeout=5) as response:
            hits=json.load(response)
        if not isinstance(hits,list):
            raise ValueError
        found=False
        for hit in hits:
            names=hit.get('namedetails') or {}
            road=hit.get('address',{}).get('road','')
            candidates=[road]
            if hit.get('category')=='highway':
                candidates.extend([hit.get('name',''), *names.values()])
            if any(norm(street)==norm(s) for s in candidates if isinstance(s,str)):
                found=True
                break
        if len(_cache)>=512:
            _cache.clear()
        _cache[key]=found
        return found


def check_customer(data):
    countries, regions, cities=directory()
    country=next((c for c in countries if norm(c)==norm(data['passport_country'])),None)
    if not country:
        raise InputError('passport_country','Choose a listed issuing country or territory.')
    data['passport_country']=country
    if not re.fullmatch('[A-Za-z0-9]{5,15}',data['passport_number']):
        raise InputError('passport_number',PASSPORT_HINT)
    data['passport_number']=data['passport_number'].upper()
    check_phone(data['phone_number'])
    city,state,street=(data[k] for k in ('city','state','street'))
    keys=cities.get(norm(city),set())
    if not keys:
        raise InputError('city','City not found in the offline directory. Try its English spelling or nearest listed municipality.')
    matches=[k for k in keys if norm(state) in map(norm,regions[k])]
    if not matches:
        raise InputError('state','This city and state do not match our directory. Try the full province or region name.')
    if not any(c.isalpha() for c in street) or any(not (c.isalnum() or c in " .,-’'()/&") for c in street):
        raise InputError('street','Enter a street name with letters. Keep the building number separate.')
    choice=request.form.get('street_check')
    if choice not in (None,'local','manual','online'):
        raise InputError('street','Select a street check method.')
    if choice=='online':
        try:
            found=street_match(street,city,state,{k[:2].lower() for k in matches})
        except (OSError,ValueError):
            raise InputError('street','Map lookup unavailable or busy. Retry later or confirm manually.')
        if not found:
            raise InputError('street','No matching street found on the map. Check spelling or confirm manually if the map is incomplete.')
    elif choice!='manual' and not listed_road(matches,city,street):
        raise InputError('street','Street not in the offline sample. Check spelling, then select map lookup or confirm the address manually.')
