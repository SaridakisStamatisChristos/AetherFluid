import numpy as np
import pytest
from aetherfluid.model import GridSpec,BoundarySpec
from aetherfluid.numerics.mac import *
from aetherfluid.numerics.transport import *
from aetherfluid.numerics.projection import project
from aetherfluid.numerics.momentum import momentum_rhs
from aetherfluid.errors import NumericalError

def scalar_spec(b,k):
    bc={s:{"kind":"periodic"} if periodic else {"kind":"neumann","outward_gradient_per_m":0.}
        for s,periodic in zip(("left","right","bottom","top"),(b.px,b.px,b.py,b.py))}
    return {"boundary":bc,"diffusivity_m2_s":k}

@pytest.mark.parametrize("kind",["diffusion","advection"])
def test_convergence(kind):
    errors=[]
    for n in (32,64,128):
        g=GridSpec(n,4,1.,1.);b=BoundarySpec(True,True)
        x,y=coordinates(g);c=1+.5*np.cos(2*np.pi*x)
        u,v=zeros(g);k=.02 if kind=="diffusion" else 0.
        speed=0. if k else .5;u.fill(speed)
        s=scalar_spec(b,k);src=np.zeros_like(c);T=.2
        rate=outgoing_rate(u,v,g,s);steps=int(np.ceil(T*rate/.25));dt=T/steps
        initial=c.sum()
        for _ in range(steps): c,d=scalar_step(c,u,v,g,s,src,dt)
        exact=1+.5*np.exp(-k*4*np.pi**2*T)*np.cos(2*np.pi*(x-speed*T))
        errors.append(np.linalg.norm(c-exact)/np.linalg.norm(exact-1))
        assert abs(c.sum()-initial)/initial<=1e-11
    order=np.log2(np.array(errors[:-1])/errors[1:])
    assert min(order)>=(1.8 if k else .8),errors

@pytest.mark.parametrize("periodic",[(True,True),(False,False),(True,False),(False,True)])
def test_projection(periodic):
    g=GridSpec(32,48,1.2,2.1);b=BoundarySpec(*periodic);rng=np.random.default_rng(42)
    psi=rng.normal(size=(g.ny+1,g.nx+1))
    if b.px: psi[:,-1]=psi[:,0]
    else: psi[:,[0,-1]]=0
    if b.py: psi[-1,:]=psi[0,:]
    else: psi[[0,-1],:]=0
    u,v=curl_streamfunction(psi,g,b)
    p=rng.normal(size=(g.ny,g.nx));a,c=gradient(p,g,b)
    un,vn,pn,d=project(u+a,v+c,g,b,1.,.1,{"method":"auto","rtol":1e-13,"atol":1e-14,"max_iterations":10000})
    assert np.linalg.norm(un-u)/max(np.linalg.norm(u),1)<1e-9
    assert np.linalg.norm(vn-v)/max(np.linalg.norm(v),1)<1e-9
    assert d["divergence_linf"]<1e-8
    assert energy(un,vn,g,b)<=energy(u+a,v+c,g,b)*(1+1e-12)

def test_scalar_source_and_wall_gradient():
    g=GridSpec(7,13,1.,2.);b=BoundarySpec(False,False)
    u,v=zeros(g);c=np.ones((g.ny,g.nx));s=scalar_spec(b,.1)
    s["boundary"]["right"]["outward_gradient_per_m"]=2.
    new,d=scalar_step(c,u,v,g,s,np.full_like(c,.3),.001)
    assert d["outward_flux"]==pytest.approx(-.4)
    assert d["mass"]==pytest.approx(2+.001*(.6+.4))
    with pytest.raises(NumericalError): scalar_step(c,u,v,g,s,np.zeros_like(c),1.)

def test_periodic_momentum_conservation():
    g=GridSpec(17,11,1.,2.);b=BoundarySpec(True,True)
    rng=np.random.default_rng(1)
    u,v=constrain(rng.normal(size=(g.ny,g.nx+1)),rng.normal(size=(g.ny+1,g.nx)),b)
    ru,rv,rate=momentum_rhs(u,v,g,b,0.)
    assert abs(ru[:,:-1].sum())<=1e-11*max(abs(ru).sum(),1)
    assert abs(rv[:-1,:].sum())<=1e-11*max(abs(rv).sum(),1)
    u.fill(2);v.fill(-1)
    ru,rv,_=momentum_rhs(u,v,g,b,.02)
    assert not ru.any() and not rv.any()
