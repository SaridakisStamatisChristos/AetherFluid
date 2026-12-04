"""Cell-average conservative upwind and centered diffusive face fluxes."""
import numpy as np
from ..errors import NumericalError
from .mac import coordinates, assert_velocity
from ..model import BoundarySpec

def g_boundary(s):
    b=s["boundary"]
    return BoundarySpec(b["left"]["kind"]=="periodic",b["bottom"]["kind"]=="periodic")

def initial_scalar(s,g,bc):
    x,y=coordinates(g)
    k=s["kind"]
    if k=="uniform": return np.full_like(x,s["value"])
    if k=="fourier_mode":
        return s["mean"]+s["amplitude"]*np.cos(2*np.pi*(s["mode_x"]*x/g.lx_m+s["mode_y"]*y/g.ly_m)+s["phase_rad"])
    a,b=s["center_m"];x=x-a;y=y-b
    if k=="gaussian":
        if s["periodic"]:
            if bc.px: x=(x+g.lx_m/2)%g.lx_m-g.lx_m/2
            if bc.py: y=(y+g.ly_m/2)%g.ly_m-g.ly_m/2
        return s["amplitude"]*np.exp(-.5*((x/s["sigma_m"])**2+(y/s["sigma_m"])**2))
    if k=="rectangle":
        w,h=s["size_m"]
        return s["amplitude"]*((abs(x)<=w/2)&(abs(y)<=h/2)).astype(float)
    if k=="disk":
        return s["amplitude"]*((x*x+y*y)<=s["radius_m"]**2).astype(float)
    raise NumericalError("unsupported scalar primitive")

def source_array(s,g,bc):
    if s["kind"]=="none": return np.zeros((g.ny,g.nx))
    if s["kind"]=="constant": return np.full((g.ny,g.nx),s["value"])
    return initial_scalar(s["shape"],g,bc)

def axis_flux(c,u,h,k,b0,b1):
    """Last axis cell values, velocity on faces; positive coordinate flux."""
    f=np.empty_like(u)
    a,z=c[:,:-1],c[:,1:]
    speed=u[:,1:-1]
    f[:,1:-1]=speed*np.where(speed>=0,a,z)-k*(z-a)/h
    if b0["kind"]=="periodic":
        speed=u[:,0]
        seam=speed*np.where(speed>=0,c[:,-1],c[:,0])-k*(c[:,0]-c[:,-1])/h
        f[:,0]=f[:,-1]=seam
    else:
        for i,b,sign in ((0,b0,-1),(-1,b1,1)):
            if np.any(u[:,i]!=0): raise NumericalError("scalar wall must be impermeable")
            if b["kind"]=="dirichlet": grad=2*(b["value"]-c[:,i])/h
            else: grad=b["outward_gradient_per_m"]
            f[:,i]=-k*sign*grad
    return f

def fluxes(c,u,v,g,s):
    b=s["boundary"];k=s["diffusivity_m2_s"]
    return (axis_flux(c,u,g.dx,k,b["left"],b["right"]),
            axis_flux(c.T,v.T,g.dy,k,b["bottom"],b["top"]).T)

def outgoing_rate(u,v,g,s):
    k=s["diffusivity_m2_s"];b=s["boundary"]
    a=(np.maximum(u[:,1:],0)+np.maximum(-u[:,:-1],0))/g.dx
    a+=(np.maximum(v[1:,:],0)+np.maximum(-v[:-1,:],0))/g.dy
    a+=2*k*(1/g.dx**2+1/g.dy**2)
    for i,side in ((0,"left"),(-1,"right")):
        a[:,i]+=k/g.dx**2*({"periodic":0,"dirichlet":1,"neumann":-1}[b[side]["kind"]])
    for i,side in ((0,"bottom"),(-1,"top")):
        a[i,:]+=k/g.dy**2*({"periodic":0,"dirichlet":1,"neumann":-1}[b[side]["kind"]])
    return float(np.max(a))

def scalar_step(c,u,v,g,s,source,dt,safety=.8):
    assert_velocity(u,v,g,g_boundary(s))
    if c.shape!=(g.ny,g.nx) or source.shape!=c.shape or not np.isfinite(c).all() or not np.isfinite(source).all():
        raise NumericalError("invalid scalar or source array")
    rate=outgoing_rate(u,v,g,s)
    if not np.isfinite(rate) or not np.isfinite(dt) or dt<=0 or dt*rate>safety*(1+1e-13):
        raise NumericalError("scalar timestep exceeds local stability admission")
    fx,fy=fluxes(c,u,v,g,s)
    new=c+dt*(source-np.diff(fx,axis=1)/g.dx-np.diff(fy,axis=0)/g.dy)
    if not np.isfinite(new).all(): raise NumericalError("nonfinite scalar")
    area=g.dx*g.dy
    mass0=float(c.sum()*area);mass=float(new.sum()*area)
    out=float((fx[:,-1]-fx[:,0]).sum()*g.dy+(fy[-1,:]-fy[0,:]).sum()*g.dx)
    src=float(source.sum()*area)
    balance=mass-mass0-dt*(src-out)
    scale=max(abs(mass0),abs(mass),abs(dt*src),abs(dt*out),1.)
    if abs(balance)>1e-10*scale: raise NumericalError("scalar balance failed")
    return new,{"mass":mass,"outward_flux":out,"source_rate":src,"balance_error":balance,
                "minimum":float(new.min()),"maximum":float(new.max()),"rate":rate}
