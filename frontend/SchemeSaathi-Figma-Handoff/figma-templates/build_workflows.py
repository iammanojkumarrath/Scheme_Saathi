from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent
NAVY = "#172b32"
GREEN = "#126b5a"
MUTED = "#52655b"
LINE = "#e2e9e3"
BG = "#f7f8f5"

def text(x, y, value, size=14, weight=400, color=NAVY, family="Arial,sans-serif"):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(value)}</text>'

def base(title, eyebrow, content, footer="Your answers stay in this demo"):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="900" viewBox="0 0 1440 900">
<rect width="1440" height="900" fill="{BG}"/><rect width="1440" height="78" fill="{BG}"/><path d="M0 77.5H1440" stroke="{LINE}"/>
<rect x="99" y="23" width="31" height="31" rx="10" fill="{GREEN}"/><path d="M110 32v13m5-17v17m5-11v11" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>
{text(143,45,"SchemeSaathi",20,700)}{text(1157,44,"English⌄",13)}<circle cx="1263" cy="39" r="11" fill="none" stroke="#92a39a"/>{text(1260,44,"?",14,400,GREEN)}{text(1282,44,"Help",13,600)}
{text(105,124,"←  Back",13,600,MUTED)}
<rect x="105" y="151" width="1230" height="658" rx="20" fill="#fff" stroke="{LINE}"/>
{text(145,204,eyebrow.upper(),11,700,GREEN)}{text(145,254,title,34,700)}
{content}
<path d="M0 850H1440" stroke="{LINE}"/>{text(105,877,"Made to make the next step clearer.",11,400,"#70807b")}{text(1148,877,"✓  "+footer,11,400,"#70807b")}</svg>'''

def progress(active):
    labels = ["Location", "About you", "Income", "Review"]
    out = '<rect x="145" y="280" width="1150" height="4" rx="2" fill="#e8eee9"/><rect x="145" y="280" width="'+str(1150*active/4)+'" height="4" rx="2" fill="'+GREEN+'"/>'
    for i, label in enumerate(labels, 1):
        x = 145 + (i-1)*360
        color = GREEN if i <= active else "#52655b"
        out += text(x, 312, f"{i}. {label}", 12, 700 if i == active else 400, color)
    return out

def field(x, y, label, value, width=450):
    return (text(x,y,label,13,600) + f'<rect x="{x}" y="{y+15}" width="{width}" height="53" rx="10" fill="#fff" stroke="#788D82"/>' + text(x+17,y+49,value,14,400,"#56675e") + text(x+width-24,y+49,"⌄",15,600,GREEN))

def buttons(back="Back", next_label="Continue"):
    if back=="Clear answers":
        return ('<rect x="145" y="724" width="160" height="48" rx="11" fill="#fff" stroke="#788D82"/>'+text(176,754,back,14,700,GREEN)+'<rect x="1075" y="724" width="220" height="48" rx="11" fill="#126b5a"/>'+text(1108,754,next_label,14,700,"#fff"))
    return (f'<rect x="145" y="724" width="115" height="48" rx="11" fill="#fff" stroke="#c9d7ce"/>' + text(184,754,back,14,600,GREEN) + text(1108,754,"Skip for now",13,600,GREEN) + f'<rect x="1194" y="724" width="110" height="48" rx="11" fill="{GREEN}"/>' + text(1214,754,next_label,14,700,"#fff"))

screens = {}
screens["question-about.svg"] = base("A little about you", "Step 2 of 4 · Optional", progress(2) + text(145,351,"Age range",13,600) + field(145,365,"", "Choose an age range", 515) + text(700,351,"Occupation",13,600) + field(700,365,"", "Student", 595) + f'<rect x="145" y="478" width="1150" height="80" rx="12" fill="#f1f6f1"/>' + text(169,511,"Why we ask",13,700,GREEN) + text(169,537,"Age and occupation can help narrow possible schemes. You can skip these or change them later.",13,400,MUTED) + buttons())

screens["question-income.svg"] = base("Which income range should we use?", "Step 3 of 4 · Optional", progress(3) + text(145,351,"Household income range",13,600) + field(145,365,"", "Prefer not to say", 690) + f'<rect x="145" y="478" width="1150" height="80" rx="12" fill="#f1f6f1"/>' + text(169,511,"Your choice is optional",13,700,GREEN) + text(169,537,"Some schemes use an income limit. We only use a range to show possible matches in this demo.",13,400,MUTED) + buttons())

review = progress(4) + text(145,351,"Check your answers before seeing possible matches.",15,400,MUTED)
for i,(label,value) in enumerate([("State","Odisha"),("District","Skipped"),("Age range","Skipped"),("Occupation","Student"),("Income range","Prefer not to say")]):
    col=i%2; row=i//2; x=145+col*575; y=390+row*87
    review += f'<rect x="{x}" y="{y}" width="550" height="69" rx="11" fill="#fff" stroke="{LINE}"/>' + text(x+17,y+27,label,12,600,MUTED) + text(x+17,y+51,value,15,600,NAVY) + text(x+505,y+43,"Edit",12,700,GREEN)
review += text(145,674,"You can clear these answers at any time.",12,400,MUTED) + buttons("Clear answers","See possible matches")
screens["review-answers.svg"] = base("Review your answers", "Step 4 of 4", review)

screens["empty-results.svg"] = base("No possible matches yet", "Your search", f'''<circle cx="720" cy="414" r="49" fill="#edf5ee"/><text x="708" y="425" font-family="Arial,sans-serif" font-size="28" fill="{GREEN}">?</text>{text(554,501,"Try changing a filter or answer to see more results.",15,400,MUTED)}<rect x="518" y="544" width="180" height="50" rx="11" fill="{GREEN}"/>{text(550,575,"Change answers",14,700,"#fff")}<rect x="717" y="544" width="205" height="50" rx="11" fill="#fff" stroke="#c9d7ce"/>{text(753,575,"Clear all filters",14,600,GREEN)}{text(145,682,"An empty list does not mean you are ineligible.",12,400,MUTED)}''')

screens["loading-results.svg"] = base("Finding possible matches", "Please wait", f'''<rect x="145" y="310" width="1150" height="5" rx="3" fill="#e8eee9"/><rect x="145" y="310" width="420" height="5" rx="3" fill="{GREEN}"/>{text(145,363,"We’re checking your answers against the available scheme information.",15,400,MUTED)}'''+ ''.join(f'<rect x="145" y="{400+i*112}" width="1150" height="88" rx="14" fill="#fff" stroke="{LINE}"/><rect x="169" y="{420+i*112}" width="45" height="45" rx="12" fill="#eef2ee"/><rect x="237" y="{420+i*112}" width="380" height="12" rx="6" fill="#e9eeea"/><rect x="237" y="{445+i*112}" width="760" height="9" rx="4" fill="#f0f3f0"/>' for i in range(3)) + text(145,759,"This may take a moment. You can go back at any time.",12,400,MUTED))

screens["connection-error.svg"] = base("We couldn’t load scheme information", "Connection issue", f'''<circle cx="720" cy="405" r="48" fill="#fbf2df"/><text x="712" y="418" font-family="Georgia,serif" font-size="32" font-weight="700" fill="#8a6326">!</text>{text(507,486,"Your answers are still here. Check your connection and try again.",15,400,MUTED)}<rect x="562" y="536" width="150" height="50" rx="11" fill="{GREEN}"/>{text(598,567,"Try again",14,700,"#fff")}<rect x="731" y="536" width="150" height="50" rx="11" fill="#fff" stroke="#c9d7ce"/>{text(770,567,"Go back",14,600,GREEN)}{text(145,682,"If the problem continues, try again later.",12,400,MUTED)}''')

screens["source-status.svg"] = base("Check the official source before applying", "Source information", f'''<rect x="145" y="307" width="1150" height="155" rx="14" fill="#fff" stroke="{LINE}"/><circle cx="184" cy="351" r="12" fill="#fbf2df"/><text x="180" y="356" font-family="Georgia,serif" font-size="13" font-weight="700" fill="#8a6326">!</text>{text(213,355,"Official source link is unavailable",16,700)}{text(213,386,"This example does not have a verified source link yet. Avoid relying on demo details.",13,400,MUTED)}{text(165,435,"Source last checked: not verified",12,600,"#77663f")}<rect x="145" y="488" width="1150" height="115" rx="14" fill="#fbf6eb" stroke="#eddfc3"/>{text(173,527,"Eligibility reminder",14,700,"#655338")}{text(173,555,"The government department makes the final eligibility decision. Confirm details with an official source.",13,400,"#655338")}<rect x="145" y="646" width="200" height="48" rx="11" fill="#fff" stroke="#c9d7ce"/>{text(178,676,"Back to details",14,600,GREEN)}''')

for name, svg in screens.items():
    (OUT / name).write_text(svg, encoding="utf-8")

