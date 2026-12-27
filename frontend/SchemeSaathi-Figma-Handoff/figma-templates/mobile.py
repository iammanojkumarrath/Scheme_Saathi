"""Generate new 390 by 844 vector templates and the editable layer descriptions."""
from pathlib import Path
from xml.sax.saxutils import escape
from contextlib import contextmanager
out=Path(__file__).parent
ink,green,muted,paper,mint,amber,edge,white='#172B32','#126B5A','#52655B','#F7F8F5','#E7F3EC','#F3AD44','#788D82','#FFFFFF'
screens={}
def rect(x,y,w,h,c,r=0,line=None):
    group.append(['r',x,y,w,h,c,r,line])
def txt(x,y,s,n=16,b=0,c=ink,align='start'):
    group.append(['t',x,y,s,n,b,c,align])
def lines(x,y,ss,n=16,c=muted,dy=23):
    for i,s in enumerate(ss):txt(x,y+dy*i,s,n,0,c)
def vector(d,c=green,w=2):
    group.append(['p',d,c,w])
@contextmanager
def part(name):
    global group
    group=[]
    items.append([name,group])
    yield
def start(key,back):
    global items
    screens[key]=items=[]
    with part('AppHeader'):
        rect(0,0,390,72,paper)
        rect(0,71,390,1,'#DCE5DF')
        rect(22,18,34,34,green,11)
        vector('M33 28V42 M39 24V42 M45 30V42',white,2.3)
        txt(66,41,'SchemeSaathi',19,1)
        txt(292,41,'English',15,1)
        vector('M352 34L357 39L362 34',ink)
    with part('Back / '+back):
        vector('M34 92L26 100L34 108 M26 100H43')
        txt(54,105,back,15,1,green)
def step(i,name,title,subtitle):
    with part('Progress / '+str(i)):
        txt(24,157,'Step '+str(i)+' of 4',15,1,green)
        txt(366,157,name,15,1,muted,'end')
        for j in range(4):rect(24+88*j,172,78,6,green if j<i else '#D8E2DC',3)
    with part('Question'):
        txt(24,228,title,26,1)
        lines(24,261,subtitle)
def button(y,s,style=0,x=24,w=342):
    with part(('Primary / ','Outline / ','Link / ')[style]+s):
        if style!=2:rect(x,y,w,52,white if style else green,12,edge if style else None)
        txt(x+w/2,y+32,s,16,1,green if style else white,'middle')
def field(y,label,value,select=True):
    with part('Field / '+label):
        txt(24,y,label,15,1)
        rect(24,y+12,342,54,white,11,edge)
        txt(40,y+45,value,16,0,ink if select else muted)
        if select:vector(f'M328 {y+36}l6 6 6 -6')
def notice(y,title,body,warn=False):
    with part('Notice / '+title):
        col='#794D10' if warn else green
        rect(24,y,342,59+len(body)*21,'#FFF1D9' if warn else mint,14)
        rect(40,y+16,20,20,col,10)
        txt(50,y+31,'!' if warn else 'i',15,1,white,'middle')
        txt(70,y+31,title,15,1,col)
        lines(40,y+58,body,15,ink,21)
def symbol(kind):
    with part('Status / '+kind):
        rect(24,157,66,66,'#FBEACC' if kind=='error' else '#DDEFE5',21)
        if kind=='search':vector('M64 185A13 13 0 1 1 38 185A13 13 0 1 1 64 185 M61 195L75 209 M46 185H56',green,2.8)
        if kind=='error':vector('M39 182Q55 167 75 182 M47 191Q55 182 67 191 M55 200H57 M39 171L76 209','#80510E',3)
        if kind=='mail':vector('M40 178H74V202H40Z M40 179L57 192L74 179')
        if kind=='source':vector('M44 171H62L72 181V208H44Z M62 171V181H72 M51 188H65 M51 195H61')
        if kind=='loading':vector('M72 190A15 15 0 1 1 57 175 M57 181V190L64 195',green,3)
        rect(81,150,12,12,amber,6)
def title(y,t,body):
    with part('Page heading'):
        for i,s in enumerate(t):txt(24,y+i*34,s,27,1)
        lines(24,y+len(t)*34,body)
def nav():
    button(682,'Continue')
    button(744,'Skip for now',2)
start('optional-login','Back to home')
title(176,['Welcome back'],['Explore schemes without signing in.','You won’t need an Aadhaar number.'])
button(258,'Continue without account')
with part('Account divider'):
    rect(24,352,74,1,edge);rect(292,352,74,1,edge);txt(195,357,'Optional sign-in',15,1,muted,'middle')
field(401,'Email address','name@example.com',False)
field(507,'Password','Enter your password',False)
button(581,'Forgot password?',2,24,160)
button(649,'Sign in',1)
notice(721,'Design preview',['Please leave these fields blank.'])
start('password-reset','Back to sign in')
symbol('mail')
title(273,['Reset your password'],['Use the email address you signed up','with to request a reset link.'])
field(398,'Email address','name@example.com',False)
button(493,'Send reset link')
notice(578,'Preview only',['No email will be sent. You can still','look for schemes as a guest.'])
button(738,'Continue without account',2)
start('questions','Back to home')
step(1,'Location','Where do you live?',['Your location helps us find schemes','available in your area.'])
field(342,'State or union territory','Odisha')
field(455,'District (optional)','Choose a district')
notice(555,'You can skip this step',['You may see fewer local schemes','if you leave your location blank.'])
nav()
start('question-about','Back to location')
step(2,'About you','A little about you',['Some schemes are for people in a','particular age group or type of work.'])
field(342,'Age range (optional)','Choose an age range')
field(455,'Occupation (optional)','Student')
notice(555,'No exact age needed',['A range is enough. You can change','these answers before you finish.'])
nav()
start('question-income','Back to your details')
step(3,'Income','Household income',['Some schemes have income limits.','Choose a range if you’d like us to','narrow down the examples.'])
field(378,'Yearly household income (optional)','Prefer not to say')
notice(488,'Your choice',['You can skip this question. We’ll flag','any income limits you need to check.'])
nav()
start('review-answers','Back to income')
step(4,'Review','Review your answers',['Check the details or edit any answer.'])
for j,(k,v) in enumerate([('State','Odisha'),('District','Skipped'),('Age range','Skipped'),('Occupation','Student'),('Yearly household income','Prefer not to say')]):
    y=292+j*72
    with part('Answer / '+k):
        rect(24,y,342,66,white,10,'#D6E2DA')
        txt(40,y+25,k,14,0,muted);txt(40,y+49,v,16,1)
        txt(331,y+39,'Edit',15,1,green,'middle')
button(682,'See possible matches')
button(744,'Clear answers',2)
start('empty-results','Back to matches')
symbol('search')
title(273,['No matches found'],['Try a broader search or remove a filter.','You can also change your answers.'])
notice(406,'Your options are still open',['An empty list doesn’t mean you’re','ineligible for support.'])
button(570,'Change answers')
button(636,'Clear all filters',1)
button(720,'Back to home',2)
start('loading-results','Back to answers')
symbol('loading')
title(273,['Finding possible','matches'],['We’re comparing your answers with','the available examples.'])
for i in range(2):
    y=417+i*116
    with part('Loading card '+str(i+1)):
        rect(24,y,342,103,white,14,'#D6E2DA')
        rect(42,y+19,34,34,mint,10)
        for x,dy,w in [(89,21,170),(89,42,114),(42,72,277)]:rect(x,y+dy,w,10,'#DEE8E1',5)
button(708,'Back to answers',1)
start('connection-error','Back to answers')
symbol('error')
title(273,['We couldn’t load','the schemes'],['Check your internet connection,','then try again.'])
notice(443,'Your answers are still here',['You can retry without answering','the questions again.'])
button(607,'Try again')
button(674,'Review answers',1)
start('source-status','Back to details')
symbol('source')
title(273,['Official source','unavailable'],['This example has no verified link.','We can’t confirm its requirements.'])
notice(429,'Source not verified',['Last checked date unavailable.','Check with the department before','using any information here.'],True)
with part('Eligibility note'):lines(24,606,['The government department makes','the final eligibility decision.'])
button(686,'Back to details')
button(748,'See other matches',2)

def render(layers):
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="390" height="844" viewBox="0 0 390 844"><rect width="390" height="844" fill="#F7F8F5"/>']
    for name,objects in layers:
        svg.append(f'<g id="{escape(name)}">')
        for typ,*args in objects:
            if typ=='t':
                x,y,s,n,b,c,a=args
                svg.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" text-anchor="{a}" font-size="{n}" font-weight="{700 if b else 400}" fill="{c}">{escape(s)}</text>')
            elif typ=='r':
                x,y,w,h,c,r,stroke=args
                svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke or "none"}"/>')
            else:
                d,c,w=args
                svg.append(f'<path d="{d}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        svg.append('</g>')
    return '\n'.join(svg+['</svg>'])
if __name__=='__main__':
    for k,l in screens.items():(out/f'mobile-{k}.svg').write_text(render(l))
