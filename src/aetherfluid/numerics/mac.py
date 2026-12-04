"""MAC arrays [y,x]. D and G are compatible on free/periodic faces."""
import numpy as np
from scipy import sparse
from . import __doc__
from ..errors import NumericalError

def coordinates(g):
    x=(np.arange(g.nx)+.5)*g.dx
    y=(np.arange(g.ny)+.5)*g.dy
    return np.meshgrid(x,y)

def faces(g):
    return (np.meshgrid(np.arange(g.nx+1)*g.dx,(np.arange(g.ny)+.5)*g.dy),
            np.meshgrid((np.arange(g.nx)+.5)*g.dx,np.arange(g.ny+1)*g.dy))

def zeros(g):
    return np.zeros((g.ny,g.nx+1)),np.zeros((g.ny+1,g.nx))

def constrain(u,v,b):
    if b.px: u[:,-1]=u[:,0]
    else: u[:,0]=u[:,-1]=0.
    if b.py: v[-1,:]=v[0,:]
    else: v[0,:]=v[-1,:]=0.
    return u,v

def divergence(u,v,g):
    return np.diff(u,axis=1)/g.dx+np.diff(v,axis=0)/g.dy

def gradient(p,g,b):
    u,v=zeros(g)
    u[:,1:-1]=np.diff(p,axis=1)/g.dx
    v[1:-1,:]=np.diff(p,axis=0)/g.dy
    if b.px: u[:,0]=u[:,-1]=(p[:,0]-p[:,-1])/g.dx
    if b.py: v[0,:]=v[-1,:]=(p[0,:]-p[-1,:])/g.dy
    return u,v

def laplacian(p,g,b):
    return divergence(*gradient(p,g,b),g)

def neg_laplacian_matrix(g,b):
    def line(n,h,periodic):
        a=sparse.diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format="lil")
        if periodic: a[0,n-1]=a[n-1,0]=-1
        else: a[0,0]=a[n-1,n-1]=1
        return a.tocsr()/h**2
    return (sparse.kron(sparse.eye(g.ny),line(g.nx,g.dx,b.px))+
            sparse.kron(line(g.ny,g.dy,b.py),sparse.eye(g.nx))).tocsr()

def cell_velocity(u,v):
    return .5*(u[:,1:]+u[:,:-1]),.5*(v[1:,:]+v[:-1,:])

def face_inner(u,v,a,c,g,b):
    ux=u[:,:-1]*a[:,:-1] if b.px else u[:,1:-1]*a[:,1:-1]
    vy=v[:-1,:]*c[:-1,:] if b.py else v[1:-1,:]*c[1:-1,:]
    return float((ux.sum()+vy.sum())*g.dx*g.dy)

def energy(u,v,g,b,rho=1.):
    return .5*rho*face_inner(u,v,u,v,g,b)

def wall_ghost(interior,tangential_speed):
    """Reflect about the prescribed wall trace at the half-cell boundary."""
    return 2*tangential_speed-interior

def vorticity(u,v,g,b):
    # Vertex differences with ghost reflection enforcing tangential wall trace.
    left,right,bottom,top=b.tangential
    vp=np.concatenate([v[:,-1:] if b.px else wall_ghost(v[:,:1],left),v,
                       v[:,:1] if b.px else wall_ghost(v[:,-1:],right)],axis=1)
    up=np.concatenate([u[-1:,:] if b.py else wall_ghost(u[:1,:],bottom),u,
                       u[:1,:] if b.py else wall_ghost(u[-1:,:],top)],axis=0)
    w=np.diff(vp,axis=1)/g.dx-np.diff(up,axis=0)/g.dy
    return .25*(w[:-1,:-1]+w[1:,:-1]+w[:-1,1:]+w[1:,1:])

def curl_streamfunction(psi,g,b):
    if psi.shape!=(g.ny+1,g.nx+1): raise NumericalError("vertex streamfunction shape mismatch")
    u=np.diff(psi,axis=0)/g.dy
    v=-np.diff(psi,axis=1)/g.dx
    return constrain(u,v,b)

def assert_velocity(u,v,g,b):
    if u.shape!=(g.ny,g.nx+1) or v.shape!=(g.ny+1,g.nx):
        raise NumericalError("staggered velocity shape mismatch")
    if not np.isfinite(u).all() or not np.isfinite(v).all():
        raise NumericalError("nonfinite velocity")
    if b.px:
        if not np.array_equal(u[:,0],u[:,-1]): raise NumericalError("unsynchronized x seam")
    elif np.any(u[:,[0,-1]]!=0): raise NumericalError("nonzero x wall flux")
    if b.py:
        if not np.array_equal(v[0,:],v[-1,:]): raise NumericalError("unsynchronized y seam")
    elif np.any(v[[0,-1],:]!=0): raise NumericalError("nonzero y wall flux")
