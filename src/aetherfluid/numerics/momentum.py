"""Donor-cell conservative fluxes on staggered momentum control volumes."""
import numpy as np
from .mac import constrain,zeros,faces,curl_streamfunction,assert_velocity,wall_ghost
from ..errors import NumericalError

def init_velocity(d,g,b):
    s=d.get("initial",d.get("velocity"));k=s["kind"]
    u,v=zeros(g)
    (xu,yu),(xv,yv)=faces(g)
    if k=="constant":
        u.fill(s["value_m_s"][0]);v.fill(s["value_m_s"][1])
    elif k in ("taylor_green","projection_fixture"):
        kx=2*np.pi*s["mode_x"]/g.lx_m;ky=2*np.pi*s["mode_y"]/g.ly_m
        x,y=np.meshgrid(np.arange(g.nx+1)*g.dx,np.arange(g.ny+1)*g.dy)
        # Discrete streamfunction curl; scale u to exact native-face amplitude.
        psi=s["amplitude_m_s"]*np.sin(kx*x)*np.sin(ky*y)/(2*np.sin(ky*g.dy/2)/g.dy)
        psi[:,-1]=psi[:,0];psi[-1,:]=psi[0,:]
        u,v=curl_streamfunction(psi,g,b)
        if k=="projection_fixture":
            u+=s["mean_m_s"][0];v+=s["mean_m_s"][1]
    elif k=="couette":
        bottom,top=b.tangential[2:]
        u[:]=bottom+(top-bottom)*yu/g.ly_m
    elif k=="poiseuille":
        nu=d["fluid"]["nu_m2_s"];f=d["body_force"]["value_m_s2"][0]
        u[:]=f*yu*(g.ly_m-yu)/(2*nu)
    elif k=="shear_layer":
        x,y=np.meshgrid(np.arange(g.nx+1)*g.dx,np.arange(g.ny+1)*g.dy)
        rng=np.random.default_rng(d["run"]["seed"])
        phase=rng.uniform(0,2*np.pi)
        a=s["amplitude_m_s"];p=s["perturbation"]
        psi=-a*g.ly_m/(2*np.pi)*np.cos(2*np.pi*y/g.ly_m)
        psi+=p*a*g.ly_m/(2*np.pi)*np.sin(2*np.pi*x/g.lx_m+phase)*np.sin(2*np.pi*y/g.ly_m)
        psi[:,-1]=psi[:,0];psi[-1,:]=psi[0,:]
        u,v=curl_streamfunction(psi,g,b)
    return constrain(u,v,b)

def component(u,v,dx,dy,px,py,lo,hi,nu):
    """One component on x-normal faces; transpose for v. Returns RHS and local rate."""
    if px:
        q=u[:,:-1]
        west=np.roll(q,1,axis=1);east=np.roll(q,-1,axis=1)
        cross=.5*(v+np.roll(v,1,axis=1))
    else:
        q=u[:,1:-1];west=u[:,:-2];east=u[:,2:]
        cross=.5*(v[:,:-1]+v[:,1:])
    south=np.concatenate([q[-1:,:] if py else wall_ghost(q[:1,:],lo),q[:-1,:]],axis=0)
    north=np.concatenate([q[1:,:],q[:1,:] if py else wall_ghost(q[-1:,:],hi)],axis=0)
    ae=.5*(q+east);aw=.5*(q+west)
    an=cross[1:,:];as_=cross[:-1,:]
    fe=ae*np.where(ae>=0,q,east);fw=aw*np.where(aw>=0,west,q)
    fn=an*np.where(an>=0,q,north);fs=as_*np.where(as_>=0,south,q)
    convection=(fe-fw)/dx+(fn-fs)/dy
    diffusion=(east-2*q+west)/dx**2+(north-2*q+south)/dy**2
    rate=(np.maximum(ae,0)+np.maximum(-aw,0))/dx+(np.maximum(an,0)+np.maximum(-as_,0))/dy
    rate+=2*nu*(1/dx**2+1/dy**2)
    if not py: rate[[0,-1],:]+=nu/dy**2
    return -convection+nu*diffusion,float(rate.max())

def momentum_rhs(u,v,g,b,nu):
    assert_velocity(u,v,g,b)
    left,right,bottom,top=b.tangential
    a,ra=component(u,v,g.dx,g.dy,b.px,b.py,bottom,top,nu)
    c,rc=component(v.T,u.T,g.dy,g.dx,b.py,b.px,left,right,nu)
    ru,rv=zeros(g)
    if b.px: ru[:,:-1]=a
    else: ru[:,1:-1]=a
    if b.py: rv[:-1,:]=c.T
    else: rv[1:-1,:]=c.T
    constrain(ru,rv,b)
    global_rate=2*(np.max(abs(u))/g.dx+np.max(abs(v))/g.dy)+2*nu*(1/g.dx**2+1/g.dy**2)
    return ru,rv,max(ra,rc,float(global_rate))

def predictor(u,v,g,b,rhs,force,dt):
    ru,rv=rhs
    return constrain(u+dt*(ru+force[0]),v+dt*(rv+force[1]),b)
