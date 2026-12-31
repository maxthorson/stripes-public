"""Photo, 50% overlay and render side by side. Output stays in build/face.
python compare.py out.jpg prefix size view[:label] ..."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
FACE=Path(__file__).resolve().parents[2]/'build/face'
out,prefix,size,*views=sys.argv[1:]; size=int(size); bar=34
font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',20)
sheet=Image.new('RGB',(3*size,(size+bar)*len(views)),(24,24,24)); draw=ImageDraw.Draw(sheet)
for row,v in enumerate(views):
    n,_,label=v.partition(':'); y=row*(size+bar)
    photo=Image.open(FACE/f'crops/{n}.png').convert('RGB').resize((size,size),Image.LANCZOS)
    r=Image.open(FACE/f'{prefix}{n}.png').convert('RGBA').resize((size,size),Image.LANCZOS)
    plain=Image.new('RGBA',r.size,(120,116,112,255)); plain.alpha_composite(r); plain=plain.convert('RGB')
    over=photo.copy(); over.paste(Image.blend(photo,plain,.5),(0,0),r.getchannel('A'))
    for i,(im,t) in enumerate([(photo,f'Photo {n} {label}'),(over,'50% overlay'),(plain,'Blender')]):
        sheet.paste(im,(i*size,y+bar)); draw.text((i*size+10,y+6),t,font=font,fill=(235,235,235))
sheet.save(out,quality=90)
