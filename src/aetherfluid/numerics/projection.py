"""Discrete FFT or gauge-reduced sparse SPD pressure solver."""
from functools import lru_cache
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import cg,splu
from .mac import divergence,gradient,laplacian,neg_laplacian_matrix,constrain,assert_velocity
from ..errors import NumericalError, Cancelled

@lru_cache(maxsize=4)
def system(g,b):
    a=neg_laplacian_matrix(g,b)[1:,1:].tocsr()
    return a,sparse.diags(1/a.diagonal(),format="csr")

@lru_cache(maxsize=2)
def direct_system(g,b):
    if g.nx*g.ny>128*128:raise NumericalError("sparse direct grid exceeds 16384-cell cap")
    a,_=system(g,b)
    return splu(a.tocsc())

def project(u,v,g,b,rho,dt,settings,cancel=None):
    assert_velocity(u,v,g,b)
    if not np.isfinite(rho) or not np.isfinite(dt) or min(rho,dt)<=0:
        raise NumericalError("positive finite density and timestep required")
    div=divergence(u,v,g)
    mean=float(div.mean())
    velocity_scale=max(float(np.max(abs(u))),float(np.max(abs(v))),1.)
    compat=64*np.finfo(float).eps*velocity_scale*(1/g.dx+1/g.dy)
    if abs(mean)>compat: raise NumericalError("incompatible pressure RHS: net flux")
    rhs=(rho/dt)*(div-mean)
    if not np.isfinite(rhs).all(): raise NumericalError("nonfinite pressure RHS")
    method=settings["method"];iters=0
    if method=="fft" or (method=="auto" and b.px and b.py):
        if not (b.px and b.py): raise NumericalError("FFT requires periodic axes")
        kx=np.arange(g.nx);ky=np.arange(g.ny)
        lam=-4*(np.sin(np.pi*kx/g.nx)/g.dx)**2-4*(np.sin(np.pi*ky[:,None]/g.ny)/g.dy)**2
        rhs_hat=np.fft.fft2(rhs);lam[0,0]=1.;rhs_hat[0,0]=0
        p=np.fft.ifft2(rhs_hat/lam).real
        method="fft"
    elif method=="direct":
        if cancel and cancel():raise Cancelled("pressure solve cancelled")
        solution=direct_system(g,b).solve(-rhs.ravel()[1:])
        p=np.concatenate(([0.],solution)).reshape(div.shape)
        iters=1
    else:
        a,m=system(g,b)
        def iteration(_):
            nonlocal iters
            iters+=1
            if cancel and cancel(): raise Cancelled("pressure solve cancelled")
        solution,info=cg(a,-rhs.ravel()[1:],rtol=settings["rtol"],atol=settings["atol"],
                         maxiter=settings["max_iterations"],M=m,callback=iteration)
        if info!=0: raise NumericalError(f"pressure CG did not converge: {info}")
        p=np.concatenate(([0.],solution)).reshape(div.shape)
        method="cg"
    p-=p.mean()
    residual=laplacian(p,g,b)-(rho/dt)*div
    gu,gv=gradient(p,g,b)
    un,vn=constrain(u-dt/rho*gu,v-dt/rho*gv,b)
    assert_velocity(un,vn,g,b)
    d=divergence(un,vn,g)
    linf=float(np.max(abs(d)));res=float(np.max(abs(residual)))
    scale=velocity_scale/min(g.lx_m,g.ly_m)
    if not np.isfinite(p).all() or not np.isfinite(res) or linf>1e-8*max(1.,scale) or dt/rho*res>1e-8*max(1.,scale):
        raise NumericalError(f"pressure residual/divergence gate: {res:g}/{linf:g}")
    return un,vn,p,{"pressure_residual":res,"divergence_linf":linf,
                    "pressure_iterations":iters,"pressure_mean_removed":mean*rho/dt,
                    "pressure_method":method}
