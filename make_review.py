import csv,re
L={'jewish':'Jewish','meditation':'Meditation','thinktanks':'Think tank'}
JARGON=re.compile(r'probe|tribe|ical|discover|json|\.txt|api|JSON-LD|httperror|webflow|squarespace|wordpress|saved|find/|script|http\b|\bhtml\b|widget|render|files?\b|403|404|cloudflare|wix|iframe|feed|rss|robots',re.I)
def problem(s):
    if 'wrong or dead' in s: return 'Wrong or dead address'
    if 'PDF' in s: return 'PDF calendar only'
    if 'not the DC area' in s: return 'Outside DC area'
    if 'recurring but no usable' in s: return 'Recurring but no usable rule'
    return 'No public calendar'
def clean(t):
    t=re.sub(r'\([^)]*(find/|\.json|\.txt)[^)]*\)','',t)
    t=re.sub(r'(find|discover)/[\w./-]+( and (\.\w+|[\w./-]+))*:?','',t)
    return t
def saw(p,st,notes):
    m=re.search(r'second check:(.*)',notes)
    if m:
        t=m.group(1).split('; RECURRING')[0]
        t=clean(t)
        sents=[x.strip() for x in re.split(r'(?<=[.!?])\s+|;\s+',t) if x.strip()]
        good=[x for x in sents if not JARGON.search(x)]
        out=' '.join(good)
        out=re.sub(r'WRONG ADDRESS[:.]?|Not flagged WRONG ADDRESS:?|UNVERIFIED,?|\bthe seed\b|\bSeed\b','The address we had',out)
        out=re.sub(r'\s+([,.;])',r'\1',out); out=re.sub(r'\s+',' ',out).strip()
        out=re.sub(r'^(is|the|a|an|has|holds)\b ',lambda m:'The page '+m.group(1)+' ' if m.group(1) in('is','has','holds') else m.group(1).capitalize()+' ',out) if out[:1].islower() else out
        if len(out.split())<4 and p=='Recurring but no usable rule':
            out=re.search(r'\): (.*)',st).group(1)
            out='Meets regularly, but '+out
        if len(out.split())>=4:
            w=out.split()
            return ' '.join(w[:24]).rstrip(',;:')+('...' if len(w)>24 else '')
    fb={'No public calendar':'No dated events or event calendar found on the site.',
        'Wrong or dead address':"The address we have does not lead to this group's events.",
        'PDF calendar only':'Calendar is posted only as monthly PDFs, which we could not read.',
        'Outside DC area':'This organization is based in Chicago, not the DC area.',
        'Recurring but no usable rule':'Meets regularly but the schedule is incomplete.'}
    return fb[p]
rows=[]
for f,l in L.items():
    for x in csv.DictReader(open(f+'_methods.csv')):
        if x['status'].startswith('EMPTY'):
            p=problem(x['status'])
            rows.append(['FALSE',l,x['name'],p,x['url'],saw(p,x['status'],x['notes']),'',''])
order={'Wrong or dead address':0,'No public calendar':1,'PDF calendar only':2,'Outside DC area':3,'Recurring but no usable rule':4}
rows.sort(key=lambda r:(order[r[3]],r[1],r[2].lower()))
w=csv.writer(open('review.csv','w',newline=''))
w.writerow(['Fixed','List','Group','Problem','Address we tried','What we saw','Correct calendar URL',"Eric's note"])
w.writerows(rows)
import collections;print(len(rows),collections.Counter(r[3] for r in rows))
