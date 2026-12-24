"""Render the recorded local model contract evaluation, including failed cases."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/"docs/local-model-results.json").read_text(encoding="utf-8"))
models=list(r["models"]);cases=json.loads((ROOT/"examples/local-models/cases.json").read_text())
rows={(x["model"],x["id"]):x for x in r["rows"]}
def font(n,b=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if b else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def frame(n):
    im=Image.new("RGB",(1440,900),"#101923");d=ImageDraw.Draw(im)
    def txt(x,y,s,size=20,c="#e9f1f5",b=False):d.text((x,y),str(s),font=font(size,b),fill=c)
    txt(48,26,"EVALDELTA / LOCAL MODEL EVALUATION",18,"#7ed9c7",True)
    txt(48,65,"Valid JSON is not a correct answer.",46,b=True)
    txt(48,132,"12 fixed tasks / strict typed equality / observed local responses",22,"#b1c2cc")
    for j,model in enumerate(models):
        x=440+480*j;summary=r["summary"][model]
        txt(x,202,model,26,b=True)
        visible=cases[:n];good=sum(rows[model,c["id"]]["exact"] for c in visible)
        txt(x,242,f"{good} / {len(visible)} exact",34,"#7ed9c7",True)
        txt(x,292,f"{summary['valid_json']}/{summary['n']} valid JSON in full run",18,"#b1c2cc")
    for i,c in enumerate(cases):
        y=345+i*34
        txt(48,y,c["id"],19,"#b1c2cc")
        txt(205,y,c["slice"],19)
        for j,m in enumerate(models):
            x=440+480*j;row=rows[m,c["id"]];shown=i<n
            col="#234b43" if shown and row["exact"] else "#59372f" if shown else "#22343f"
            d.rounded_rectangle((x,y-2,x+420,y+27),5,fill=col)
            txt(x+12,y,"PASS" if shown and row["exact"] else "FAIL" if shown else "PENDING",17,"#a4f4df" if shown and row["exact"] else "#f1b69c" if shown else "#90a7b6",True)
    txt(48,800,"Fixed English smoke tasks; not a general intelligence or safety benchmark.",21,"#b1c2cc")
    txt(48,843,"Actual model outputs, exact answers, model digests and runtime are in the evidence JSON.",18,"#b1c2cc")
    return im
with TemporaryDirectory() as td:
    for i in range(1,len(cases)+1):
        im=frame(i)
        for j in range(4):im.save(Path(td)/f"{(i-1)*4+j:04d}.png")
    frame(len(cases)).save(ROOT/"docs/local-models.png")
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(Path(td)/"%04d.png")]
    subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/local-models.mp4")],check=True)
    subprocess.run(cmd+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen[p];[b][p]paletteuse","-loop","0",str(ROOT/"docs/local-models.gif")],check=True)
print("Rendered",len(cases)*4,"frames from actual model results")
