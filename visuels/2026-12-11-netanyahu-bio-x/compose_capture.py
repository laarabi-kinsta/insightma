import sys
from PIL import Image, ImageDraw, ImageFilter
W,H=1080,730
ban=Image.open('/mnt/user-data/uploads/2bc8e712-image.jpg').convert('RGB')
s=float(sys.argv[1]) if len(sys.argv)>1 else 1.65
offx=int(700*s-400)
big=ban.resize((int(1500*s),int(500*s)),Image.LANCZOS)
photo=big.crop((offx,0,offx+W,H))
shot=Image.open('/mnt/user-data/uploads/a7f7c545-image.jpg').convert('RGB')
# strips: name, handle, translated, bio
boxes=[(24,596,1196,676),(24,688,1196,740),(24,772,1196,822),(24,834,1196,888)]
sc=float(sys.argv[2]) if len(sys.argv)>2 else 0.72
strips=[shot.crop(b) for b in boxes]
strips=[st.resize((int(st.width*sc),int(st.height*sc)),Image.LANCZOS) for st in strips]
gap=int(6); pad=22
cw=max(st.width for st in strips)+2*pad
ch=sum(st.height for st in strips)+gap*(len(strips)-1)+2*pad
card=Image.new('RGB',(cw,ch),'white')
y=pad
for i,st in enumerate(strips):
    card.paste(st,(pad,y)); y+=st.height+gap
# rounded mask
mask=Image.new('L',(cw,ch),0); ImageDraw.Draw(mask).rounded_rectangle((0,0,cw-1,ch-1),radius=20,fill=255)
cx=(W-cw)//2; cy=int(sys.argv[3]) if len(sys.argv)>3 else 16
# shadow
sh=Image.new('L',(W,H),0); ImageDraw.Draw(sh).rounded_rectangle((cx,cy+6,cx+cw,cy+ch+6),radius=20,fill=120)
sh=sh.filter(ImageFilter.GaussianBlur(14))
photo=Image.composite(Image.new('RGB',(W,H),(0,0,0)),photo,sh)
photo.paste(card,(cx,cy),mask)
photo.save('/home/claude/netanyahu/photo-composite.jpg',quality=95)
print('card',cw,ch,'at',cx,cy,'bottom',cy+ch,'head_top',int(160*s))
