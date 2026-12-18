"""Matplotlib scientific figures; arrows distinguish velocity from force."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
BLUE="#2563a8"
ORANGE="#d97706"
INK="#19364d"

def flight_figure(launch,time):
    state=launch.state(time)
    ts=np.linspace(0,launch.duration,160)
    xs=launch.vx*ts
    ys=launch.height+launch.vy*ts-launch.gravity*ts**2/2
    fig,ax=plt.subplots(figsize=(8,4),layout="constrained")
    xmax=max(launch.summary()["range_m"]*1.08, 2)
    ymax=max(launch.summary()["max_height_m"]*1.25, 2)
    ax.plot(xs,ys,color=BLUE,lw=2.5,label="Trajectory")
    ax.scatter(state["x_m"],state["y_m"],s=95,c=ORANGE,zorder=4,label="Current position")
    ax.axhline(0,color=INK,lw=1.4)
    # Quiver uses a common physical scale in x and y; arrow may extend beyond plot.
    scale=min(xmax,ymax)*.29/max(launch.speed,abs(state["vy_m_s"]),1)
    ax.quiver(state["x_m"],state["y_m"],state["vx_m_s"]*scale,state["vy_m_s"]*scale,
              color=ORANGE,angles="xy",scale_units="xy",scale=1,width=.009,zorder=3,label="Velocity direction")
    ax.set(xlim=(-.05*xmax,xmax),ylim=(-.05*ymax,ymax),xlabel="Horizontal position x (m)",ylabel="Height y (m)")
    ax.grid(alpha=.20); ax.legend(loc="upper right",fontsize=8,frameon=False)
    return fig

def force_figure(launch):
    fig,ax=plt.subplots(figsize=(3.5,3.5),layout="constrained")
    ax.add_patch(Circle((0, .6),.23,facecolor=BLUE,edgecolor=INK))
    ax.annotate("",xy=(0,-.85),xytext=(0,.37),arrowprops={"arrowstyle":"-|>","color":ORANGE,"lw":3,"mutation_scale":20})
    ax.text(.18,-.31,f"Weight = mg\n{launch.mass*launch.gravity:.2f} N",color=INK,va="center",fontsize=10)
    ax.text(0,1.17,"Ball in free flight",ha="center",color=INK,weight="bold")
    ax.text(0,-1.2,"No horizontal force",ha="center",color=INK,fontsize=10)
    ax.set(xlim=(-1.3,1.6),ylim=(-1.4,1.4),aspect="equal"); ax.axis("off")
    return fig

def components_figure(launch,t):
    ts=np.linspace(0,launch.duration,120)
    fig,axes=plt.subplots(1,2,figsize=(8,2.7),layout="constrained")
    for ax,values,label,color in [(axes[0],np.full_like(ts,launch.vx),"Horizontal velocity (m/s)",BLUE),(axes[1],launch.vy-launch.gravity*ts,"Vertical velocity (m/s)",ORANGE)]:
        ax.plot(ts,values,c=color,lw=2)
        ax.axvline(t,color=INK,ls="--",alpha=.6); ax.axhline(0,color=INK,lw=.6)
        ax.set(xlabel="Time (s)",ylabel=label)
        ax.grid(alpha=.2)
    return fig
