"""Render measured Monte Carlo crossing frequencies, not fabricated metrics."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/"docs/sequential-benchmark.json").read_text())
def font(n,bold=False):
 for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if bold else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))):
  if p.exists():return ImageFont.truetype(str(p),n)
 return ImageFont.load_default()
def frame(k):
 im=Image.new("RGB",(1440,900),"#101923");g=ImageDraw.Draw(im)
 def text(x,y,s,n=20,c="#ecf2f5",b=False):g.text((x,y),str(s),font=font(n,b),fill=c)
 text(40,25,"BEGOVIC / MODEL EVALUATION INFRASTRUCTURE",18,"#82cabc",True)
 text(40,68,"Sequential release gates",48,b=True)
 text(40,136,"Optional stopping experiment / 2,000 seeded trials per condition",23,"#a7becb")
 for idx,(key,title) in enumerate([("null","Null: false positive rate"),("positive","Positive effect: detection rate")]):
  l=40+idx*700;top=210;R=l+660;B=700
  g.rectangle((l,top,R,B),fill="#142735",outline="#39505d")
  text(l+20,top+14,title,23,b=True)
  X=l+65;Y=top+85;right=R-25;bottom=B-55
  cap=.5 if key=="null" else 1
  def pt(i,v):return X+(right-X)*(d["checkpoints"][i]-20)/380,bottom-(bottom-Y)*v/cap
  for i in range(6):
   v=i*cap/5;y=bottom-(bottom-Y)*i/5;g.line((X,y,right,y),fill="#354b56")
   text(l+8,y-11,f"{v:.0%}",17,"#a7becb")
  if key=="null":
   y=pt(0,.05)[1];g.line((X,y,right,y),fill="#b9cbd2",width=1)
  for name,color in [("naive_crossing","#e8a773"),("e_crossing","#73dfc2")]:
   values=d["conditions"][key][name];pts=[pt(i,v) for i,v in enumerate(values[:k+1])]
   if len(pts)>1:g.line(pts,fill=color,width=4)
   for x,y in pts:g.ellipse((x-4,y-4,x+4,y+4),fill=color)
   text(l+20+(320 if name=="e_crossing" else 0),B+15,f"{'E-process' if name=='e_crossing' else 'Repeated z-test'}: {values[k]:.1%}",22,color,True)
  for j,n in enumerate(d["checkpoints"]):
   x,_=pt(j,0);text(x-12,bottom+10,str(n),16,"#a7becb")
 text(40,785,f"Checkpoint: {d['checkpoints'][k]} observations / nominal one-sided alpha = 5%",23,b=True)
 text(40,838,"Synthetic bounded outcomes; repeated normal approximation is intentionally misused. Not a model safety certification.",18,"#a7becb")
 return im
with TemporaryDirectory() as td:
 for k in range(5):
  im=frame(k)
  for j in range(10):im.save(Path(td)/f"{k*10+j:04d}.png")
 frame(4).save(ROOT/"docs/sequential.png")
 cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(Path(td)/"%04d.png")]
 subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/sequential.mp4")],check=True)
 subprocess.run(cmd+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen[p];[b][p]paletteuse","-loop","0",str(ROOT/"docs/sequential.gif")],check=True)
print("50 frames from measured simulation results")
