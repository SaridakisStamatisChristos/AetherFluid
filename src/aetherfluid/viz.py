"""Scientific field scene and bounded trajectory integrations, no solver mutation."""
from dataclasses import dataclass
import numpy as np
from .runtime import frame
from .numerics.mac import cell_velocity
from .model import BoundarySpec
from .errors import ValidationError

@dataclass(frozen=True)
class View:
    field:str="vorticity"
    palette:str="diverging"
    range_mode:str="global"
    limits:tuple|None=None
    vectors:bool=False
    contours:bool=False
    streamlines:bool=False
    caption:str=""
    pathlines:bool=False
    particles:bool=False

def cell_field(result,index,name):
    f=frame(result,index,name)
    a=f.data;g=result.project.grid
    if f.location=="x_face": a=.5*(a[:,1:]+a[:,:-1])
    elif f.location=="y_face": a=.5*(a[1:,:]+a[:-1,:])
    return a,f.unit,f.time_s

def range_for(result,view,index=None):
    if view.range_mode=="fixed":
        if view.limits is None or len(view.limits)!=2 or not np.isfinite(view.limits).all() or view.limits[0]>=view.limits[1]:
            raise ValidationError("invalid fixed color range")
        lo,hi=view.limits
    else:
        indices=range(len(result.times)) if view.range_mode=="global" else [index if index is not None else 0]
        lo,hi=np.inf,-np.inf
        for i in indices:
            a,_,_=cell_field(result,i,view.field);lo=min(lo,float(a.min()));hi=max(hi,float(a.max()))
    if view.palette=="diverging":
        m=max(abs(lo),abs(hi),1e-14);lo,hi=-m,m
    elif lo==hi:
        delta=max(abs(lo)*1e-9,1e-12);lo,hi=lo-delta,hi+delta
    return lo,hi

def scene(result,index,view,limits=None,figure=None):
    from matplotlib.figure import Figure
    from matplotlib.colors import Normalize
    g=result.project.grid;d=result.project.to_dict()
    a,unit,t=cell_field(result,index,view.field)
    if figure is None: figure=Figure(figsize=(10,6),dpi=120,layout="constrained")
    else: figure.clear()
    ax=figure.add_subplot(111)
    lo,hi=limits if limits is not None else range_for(result,view,index)
    cmap={"viridis":"viridis","cividis":"cividis","diverging":"RdBu_r"}[view.palette]
    img=ax.imshow(a,extent=(0,g.lx_m,0,g.ly_m),origin="lower",interpolation="nearest",
                  cmap=cmap,norm=Normalize(lo,hi),aspect="equal")
    # Anchor the color scale to the data box, not the far edge of a wide canvas.
    ax.set_anchor("C")
    cax=ax.inset_axes([1.055,.10,.045,.80]);figbar=figure.colorbar(img,cax=cax)
    figbar.set_label(f"{view.field} [{unit}]",fontsize=9);figbar.ax.tick_params(labelsize=8)
    ax._af_image=img;ax._af_quiver=None
    x=(np.arange(g.nx)+.5)*g.dx;y=(np.arange(g.ny)+.5)*g.dy
    if view.vectors or view.streamlines:
        u,v=cell_velocity(frame(result,index,"u").data,frame(result,index,"v").data)
        stride=max(1,max(g.nx,g.ny)//24)
        if view.vectors:
            speed=float(result.manifest.get("field_ranges",{}).get("speed",[0.,float(np.max(np.hypot(u,v)))])[1])
            if speed>0:
                scale=speed/(.06*min(g.lx_m,g.ly_m))
                q=ax.quiver(x[::stride],y[::stride],u[::stride,::stride],v[::stride,::stride],
                            color="white",angles="xy",scale_units="xy",scale=scale,width=.003)
                ax._af_quiver=q;ax._af_stride=stride
                ax.quiverkey(q,.92,1.01,speed,f"{speed:.3g} m/s",coordinates="axes",labelpos="W",fontproperties={"size":8})
        if view.streamlines and np.any(u*u+v*v>0):
            ax.streamplot(x,y,u,v,color="white",density=.8,linewidth=.7,arrowsize=.7)
    if view.pathlines or view.particles:
        # Seed physical trajectories at the first stored time; do not connect
        # wrapped points across the full domain. No solver state is modified.
        duration=t-result.times[0]
        if duration>0:
            speeds=result.manifest.get("field_ranges",{}).get("speed",[0.,0.])
            vmax=max(float(speeds[1]),1e-12)
            dt=min(duration/20,min(g.dx,g.dy)/(4*vmax))
            if duration/dt>2000:
                raise ValidationError("trajectory overlay exceeds 2000-step display budget")
            for sx in (.2,.5,.8):
                for sy in (.2,.5,.8):
                    tr=trajectory(result,(sx*g.lx_m,sy*g.ly_m),duration=duration,dt=dt,pathline=True,max_steps=2001)
                    if view.pathlines:
                        jumps=np.where(np.any(abs(np.diff(tr,axis=0))>np.array([g.lx_m,g.ly_m])/2,axis=1))[0]+1
                        for segment in np.split(tr,jumps):
                            ax.plot(segment[:,0],segment[:,1],color="#f4cf55",linewidth=1.1)
                    if view.particles:ax.scatter(*tr[-1],s=22,c="#f4cf55",edgecolors="black",linewidths=.5,zorder=6)
        elif view.particles:
            ax.scatter([sx*g.lx_m for sx in (.2,.5,.8) for sy in (.2,.5,.8)],
                       [sy*g.ly_m for sx in (.2,.5,.8) for sy in (.2,.5,.8)],s=22,c="#f4cf55",edgecolors="black")
    if view.contours and float(np.ptp(a))>0:
        ax.contour(x,y,a,levels=8,colors="black",linewidths=.5,alpha=.65)
    ax.set(xlabel="x [m]",ylabel="y [m]",xlim=(0,g.lx_m),ylim=(0,g.ly_m),
           title=scene_title(view,t,g))
    ax.title.set_fontsize(10);ax.tick_params(labelsize=9)
    ax.xaxis.label.set_size(10);ax.yaxis.label.set_size(10)
    figure.suptitle(d["title"]+("\n"+view.caption if view.caption else ""),fontsize=13,fontweight="semibold")
    return figure,ax

def scene_title(view,t,g):
    return f"{view.field} · t = {t:.6g} s · {g.nx} × {g.ny} · CPU float64"

def refresh_scene(result,index,view,ax):
    """Update existing artists for fixed-range field playback (no recomputation of physics)."""
    a,_,t=cell_field(result,index,view.field);ax._af_image.set_data(a);ax.title.set_text(scene_title(view,t,result.project.grid))
    if ax._af_quiver is not None:
        u,v=cell_velocity(frame(result,index,"u").data,frame(result,index,"v").data);stride=ax._af_stride
        ax._af_quiver.set_UVC(u[::stride,::stride],v[::stride,::stride])
    return [ax._af_image,ax.title]+([ax._af_quiver] if ax._af_quiver is not None else [])

def sample_velocity(u,v,g,b,xy):
    """Bilinear native-face interpolation; periodic seams wrap, wall traces clamp."""
    def sample(a,x,y,ox,oy,px,py):
        fx=x/g.dx-ox;fy=y/g.dy-oy
        if not px: fx=np.clip(fx,0,a.shape[1]-1)
        if not py: fy=np.clip(fy,0,a.shape[0]-1)
        # Apply modulo to integer indices, not to the floating coordinate:
        # a tiny negative floating remainder may round to exactly n.
        i0=int(np.floor(fx));j0=int(np.floor(fy));tx=fx-i0;ty=fy-j0
        i=i0%a.shape[1] if px else i0
        j=j0%a.shape[0] if py else j0
        k=(i0+1)%a.shape[1] if px else min(i+1,a.shape[1]-1)
        l=(j0+1)%a.shape[0] if py else min(j+1,a.shape[0]-1)
        return (1-ty)*((1-tx)*a[j,i]+tx*a[j,k])+ty*((1-tx)*a[l,i]+tx*a[l,k])
    x,y=xy
    a=u[:,:-1] if b.px else u;c=v[:-1,:] if b.py else v
    return np.array([sample(a,x,y,0,.5,b.px,b.py),sample(c,x,y,.5,0,b.px,b.py)])

def trajectory(result,start,*,index=0,duration=1.,dt=.01,pathline=False,max_steps=10000):
    if not np.isfinite([*start,duration,dt]).all() or duration<=0 or dt<=0 or duration/dt>max_steps:
        raise ValidationError("trajectory budget or interval invalid")
    g=result.project.grid;b=BoundarySpec.from_dict(result.project.to_dict()["boundary"])
    times=np.array(result.times);t0=times[index]
    if pathline and (len(times)<2 or t0+duration>times[-1]+1e-12): raise ValidationError("pathline lacks stored time coverage")
    cache={}
    def fields(i):
        if i not in cache:
            if len(cache)>=3:cache.pop(next(iter(cache)))
            cache[i]=(frame(result,i,"u").data,frame(result,i,"v").data)
        return cache[i]
    if not pathline: frozen=fields(index)
    def vel(p,t):
        if not pathline:return sample_velocity(*frozen,g,b,p)
        j=min(len(times)-2,max(0,int(np.searchsorted(times,t,side="right")-1)))
        a=fields(j);z=fields(j+1);w=(t-times[j])/(times[j+1]-times[j])
        return (1-w)*sample_velocity(*a,g,b,p)+w*sample_velocity(*z,g,b,p)
    p=np.asarray(start,dtype=float);t=0.;out=[p.copy()]
    def wrap(q):
        q=q.copy()
        if b.px:q[0]%=g.lx_m
        if b.py:q[1]%=g.ly_m
        return q
    def inside(q): return 0<=q[0]<=g.lx_m and 0<=q[1]<=g.ly_m
    if not inside(p): raise ValidationError("seed outside domain")
    for _ in range(max_steps):
        if t>=duration:break
        h=min(dt,duration-t)
        a=vel(p,t0+t);mid=wrap(p+.5*h*a)
        if not inside(mid):break
        q=wrap(p+h*vel(mid,t0+t+.5*h))
        if not inside(q):break
        p=q;t+=h;out.append(p.copy())
    return np.array(out)

def probe(result,index,field,x,y):
    g=result.project.grid
    if not 0<=x<=g.lx_m or not 0<=y<=g.ly_m: raise ValidationError("probe outside domain")
    a,unit,t=cell_field(result,index,field)
    i=min(g.nx-1,int(x/g.dx));j=min(g.ny-1,int(y/g.dy))
    return {"field":field,"unit":unit,"time_s":t,"value":float(a[j,i]),
            "sample_m":[(i+.5)*g.dx,(j+.5)*g.dy],"method":"nearest cell; face fields averaged to cells"}
