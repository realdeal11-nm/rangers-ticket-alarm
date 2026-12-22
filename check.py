import os, re, sys, datetime, urllib.request
from html.parser import HTMLParser

URL = "https://tickets.rangers.co.uk/en-gb/categories/home-tickets"
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]; self.nodes=[]; self.hidden=0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.hidden+=1
        if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'):
            self.stack.append([tag,[]])
    def handle_endtag(self, tag):
        if tag in ('script','style'): self.hidden=max(0,self.hidden-1)
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                for t, parts in self.stack[i:]:
                    s=' '.join(parts)
                    if len(s)<2500: self.nodes.append(s)
                del self.stack[i:]
                break
    def handle_data(self,data):
        if not self.hidden and data.strip():
            for node in self.stack: node[1].append(data.strip())
def classify(html):
    p=Page(); p.feed(html)
    cards=[re.sub(r'\s+',' ',s.lower()) for s in p.nodes if re.search(r'\bceltic\b',s,re.I) and re.search(r'\brangers\b',s,re.I) and re.search(r'(?:3\s+(?:jan|january)|(?:jan|january)\s+3|0?3[./-]0?1[./-]2027)',s,re.I)]
    cards.sort(key=len)
    for s in cards:
        if 'sold out' in s: return 'sold_out'
        if re.search(r'\b(buy tickets|book now|buy now|select tickets|tickets available)\b',s): return 'possible_availability'
    return 'unknown'
def main():
    if datetime.datetime.now(datetime.timezone.utc)>=datetime.datetime(2027,1,3,12,tzinfo=datetime.timezone.utc):
        print('Monitoring period ended'); return
    with urllib.request.urlopen(urllib.request.Request(URL,headers={'User-Agent':'RangersTicketAvailabilityMonitor/1.0'}),timeout=25) as r:
        html=r.read(3000000).decode('utf-8','replace')
    state=classify(html); print('Fixture status:',state)
    if state=='unknown': sys.exit('Fixture status not verified; no alert sent')
    if state=='possible_availability':
        topic=os.environ.get('NTFY_TOPIC','').strip()
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',topic): sys.exit('Configure NTFY_TOPIC secret')
        req=urllib.request.Request('https://ntfy.sh/'+topic,data=b'Rangers v Celtic: ticket button may be available. Check now.',headers={'Title':'Rangers ticket alert','Priority':'5','Click':URL},method='POST')
        with urllib.request.urlopen(req,timeout=15) as r: print('Alert accepted:',r.status)
if __name__=='__main__': main()
