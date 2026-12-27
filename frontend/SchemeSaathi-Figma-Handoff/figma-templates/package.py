"""Build a local walkthrough and desktop plugin from the same screen inventory."""
from pathlib import Path
import json,xml.etree.ElementTree as ET
from flow import inventory,names
from mobile import screens,render
base=Path(__file__).parent
frames=inventory()
for k,l in screens.items():(base/f'mobile-{k}.svg').write_text(render(l))
def dump(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
desktop=base/'desktop-import'
plugin='const spec='+dump(frames)+';\nconst layers='+dump(screens)+';\nconst names='+dump(names)+';\n'+(desktop/'engine.js').read_text()
(desktop/'code.js').write_text(plugin)
data=[]
for f in frames:
    svg=(base/(('mobile-' if f['mobile'] else '')+f['key']+'.svg')).read_text()
    root=ET.fromstring(svg)
    assert (int(root.get('width')),int(root.get('height')))==(f['w'],f['h'])
    for to,label,x,y,w,h in f['links']:
        assert 0<to<=13 and 0<=x<=f['w']-w and 0<=y<=f['h']-h,(label,x,y)
    data.append(dict(f,svg=svg,copy=' · '.join(''.join(t.itertext()) for t in root.iter('{http://www.w3.org/2000/svg}text') if t.text)))
preview=(base/'preview.template').read_text().replace('__FRAMES__',dump(data))
(base/'SchemeSaathi-Walkthrough.html').write_text(preview)
print(len(data),'states,',sum(len(f['links']) for f in frames),'control destinations')
