"""Bounded class-based OpenType compiler. Does not call the reference parser."""
import json
from pathlib import Path
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from . import CP,TRANS,PROFILE,sign
from .sample import sample

def polygon(paths,w,h):
    pen=TTGlyphPen(None)
    for path in paths:
        for i,(x,y) in enumerate(path):
            (pen.lineTo if i else pen.moveTo)((round(x*w),round(y*h)))
        pen.closePath()
    return pen.glyph()

def save(out,glyphs,widths,cmap,family,fea=''):
    if len(glyphs)>65535:
        raise ValueError('glyph budget exceeded')
    fb=FontBuilder(1000,isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({k:(widths[k],getattr(g,'xMin',0)) for k,g in glyphs.items()})
    fb.setupHorizontalHeader(ascent=800,descent=-200)
    fb.setupNameTable(dict(familyName=family,styleName='Regular',fullName=family,
                           psName=family.replace(' ',''),uniqueFontIdentifier=family+' 1'))
    fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200)
    fb.setupPost()
    fb.setupMaxp()
    fb.font['head'].created=fb.font['head'].modified=3800000000
    fb.font.recalcTimestamp=False
    if fea:
        addOpenTypeFeaturesFromString(fb.font,fea)
        out.with_suffix('.fea').write_text(fea)
    fb.save(out)

def source(folder,extra=0):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    data=sample(extra)
    (folder/'sample.json').write_text(json.dumps(data,indent=2))
    glyphs={'.notdef':polygon([[(0,0),(0,1),(1,1),(1,0)]],400,600)}
    for s in data['signs']+list(data['ligatures'].values()):
        w,h=s['size']
        glyphs[s['glyph']]=polygon(s['paths'],100*w,100*h)
    save(folder/'source.ttf',glyphs,dict.fromkeys(glyphs,600),{s['cp']:s['glyph'] for s in data['signs']},'MOT Source')

# Signed permutation matrices in TrueType order.
MATRICES={'':(1,0,0,1),'r90':(0,-1,1,0),'r180':(-1,0,0,-1),'r270':(0,1,-1,0),
          'mh':(-1,0,0,1),'mr90':(0,1,1,0),'mr180':(1,0,0,-1),'mr270':(0,-1,-1,0)}

def outline(src,name,t,w,h):
    g=src['glyf'][name]
    g.recalcBounds(src['glyf'])
    a,b,c,d=MATRICES[t]
    sx=g.xMax-g.xMin
    sy=g.yMax-g.yMin
    if min(sx,sy)<=0:
        raise ValueError('empty source outline '+name)
    dx=w*(a<0 or c<0)
    dy=h*(b<0 or d<0)
    a,b,c,d=a*w/sx,b*h/sx,c*w/sy,d*h/sy
    pen=TTGlyphPen(None)
    target=ReverseContourPen(pen) if a*d<b*c else pen
    gs=src.getGlyphSet()
    rec=DecomposingRecordingPen(gs)
    gs[name].draw(rec)
    x=src['hmtx'][name][1]
    rec.replay(TransformPen(target,(a,b,c,d,dx-a*x-c*g.yMin,dy-b*x-d*g.yMin)))
    return pen.glyph()

def compile_font(ttf,metadata,out):
    data=json.loads(Path(metadata).read_text())
    out=Path(out)
    src=TTFont(ttf)
    signs={s['id']:s for s in data['signs']}
    glyphs={'.notdef':polygon([[(0,0),(0,1),(1,1),(1,0)]],400,600),'skip':polygon([],0,0)}
    widths={'.notdef':600,'skip':0}
    cmap={}
    for k,cp in CP.items():
        name='ctrl'+k
        cmap[cp]=name
        glyphs[name]=polygon([[(0,0),(.5,1),(1,0)]],180,300)
        widths[name]=200
    for name,s in signs.items():
        cmap[s['cp']]=name
        for t in ['']+TRANS:
            key=name+('.'+t if t else '')
            glyphs[key]=outline(src,s['glyph'],t,600,600)
            widths[key]=600
    defs=['languagesystem DFLT dflt;', '@S = ['+' '.join(signs)+'];']
    pre=['sub '+k+' ctrl'+t+' by '+k+'.'+t+';' for k in signs for t in TRANS]
    defs.append('lookup Hide { '+' '.join(f'sub ctrl{k} by skip;' for k in CP)+' } Hide;')
    roles={}
    positions=[]
    def role(box,first):
        x,y,w,h=box
        key=(box,first)
        if key in roles:
            return roles[key]
        tag='R'+str(len(roles))
        roles[key]=tag
        names=[]
        for k,s in signs.items():
            name=k+'.'+tag
            glyphs[name]=outline(src,s['glyph'],'',w,h)
            widths[name]=600 if first else 0
            names.append(name)
        defs.append(f'@{tag} = ['+' '.join(names)+'];')
        defs.append(f'lookup {tag} {{ sub @S by @{tag}; }} {tag};')
        positions.append(f'pos @{tag} <{x if first else x-600} {y} 0 0>;')
        return tag
    rules=[]
    def pattern(seq,boxes):
        parts=[]
        i=0
        for k in seq.split():
            if k=='S':
                parts.append("@S' lookup "+role(boxes[i],i==0))
                i+=1
            else:
                parts.append("ctrl"+k+"' lookup Hide")
        assert i==len(boxes)
        rules.append("sub "+' '.join(parts)+';')
    pattern('S vj S hj S',[(0,300,300,300),(0,0,300,300),(300,0,300,600)])
    pattern('S hj S vj S',[(0,0,300,600),(300,300,300,300),(300,0,300,300)])
    pattern('S hj S',[(0,0,300,600),(300,0,300,600)])
    pattern('S vj S',[(0,300,600,300),(0,0,600,300)])
    fea='\n'.join(defs+['feature rlig {']+pre+['lookup Blocks {']+rules+
        ['} Blocks;','} rlig;','feature mark {']+positions+
        ['} mark;','table GDEF { GlyphClassDef @S, , , ; } GDEF;'])
    save(out,glyphs,widths,cmap,'Maya OpenType Test',fea)
