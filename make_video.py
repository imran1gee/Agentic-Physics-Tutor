"""Create a short, original silent teaching video with animated captions."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter
from tutor_physics import Launch

s=Launch()
t=np.linspace(0,s.duration,140)
fig,ax=plt.subplots(figsize=(9.6,5.4),facecolor="#f7f9fc")
fig.subplots_adjust(left=.11,right=.95,bottom=.22,top=.80)
ax.set_facecolor("white")
ax.plot(s.vx*t,s.vy*t-s.gravity*t*t/2,color="#507db1",linewidth=2.4)
ax.axhline(0,color="#263d50")
ax.set(xlim=(-2,38),ylim=(-.6,7.4),xlabel="Horizontal position (m)",ylabel="Height (m)")
ax.grid(alpha=.2)
point,=ax.plot([],[],"o",ms=12,color="#d97706")
arrow=ax.annotate("",xy=(0,0),xytext=(0,0),arrowprops={"arrowstyle":"-|>","color":"#bf3d3d","lw":3})
fig.text(.5,.94,"Projectile motion: gravity never switches off",ha="center",fontsize=20,weight="bold",color="#19364d")
caption=fig.text(.5,.10,"",ha="center",fontsize=14, color="#19364d")
def update(i):
    frac=min(1,max(0,(i-12)/96))
    state=s.state(s.duration*frac)
    x,y=state["x_m"],state["y_m"]
    point.set_data([x],[y]); arrow.xy=(x,y-1.05); arrow.set_position((x,y))
    if i<12: msg="At launch: velocity is angled upward; gravity is downward."
    elif frac<.42: msg="On the way up: vertical velocity decreases."
    elif frac<.58: msg="At the top: vertical velocity is zero, but gravity still acts."
    elif frac<1: msg="On the way down: vertical speed increases."
    else: msg="Horizontal velocity stayed constant during the flight."
    caption.set_text(msg)
    return point,arrow,caption
out=Path(__file__).parent/"media"/"projectile_lesson.mp4";out.parent.mkdir(exist_ok=True)
anim=FuncAnimation(fig,update,frames=132,interval=100)
anim.save(out,writer=FFMpegWriter(fps=10,codec="libx264",extra_args=["-pix_fmt","yuv420p","-movflags","+faststart"]),dpi=100)
plt.close(fig)
print(out)
