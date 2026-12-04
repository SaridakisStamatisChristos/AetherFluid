"""Acceptance-oriented independent and adversarial numerical fixtures."""
import math
import numpy as np
import pytest
from aetherfluid import Project,experiment,run,compare,frame,open_run,projection_preview
from aetherfluid.errors import NumericalError
from aetherfluid.model import GridSpec,BoundarySpec
from aetherfluid.numerics.mac import *
from aetherfluid.numerics.projection import project
from aetherfluid.numerics.transport import scalar_step,outgoing_rate
from aetherfluid.numerics.timestep import choose_dt
from aetherfluid.numerics.momentum import momentum_rhs
from aetherfluid.reference import cavity_report

def independent_matrix(g,b):
    # Independent graph construction; does not call production D, G or sparse assembler.
    A=np.zeros((g.nx*g.ny,g.nx*g.ny))
    for j in range(g.ny):
        for i in range(g.nx):
            p=j*g.nx+i
            for di,dj,h,periodic in ((1,0,g.dx,b.px),(-1,0,g.dx,b.px),(0,1,g.dy,b.py),(0,-1,g.dy,b.py)):
                ii=i+di;jj=j+dj
                if periodic:ii%=g.nx;jj%=g.ny
                if 0<=ii<g.nx and 0<=jj<g.ny:
                    q=jj*g.nx+ii;A[p,p]+=1/h**2;A[p,q]-=1/h**2
    return A

@pytest.mark.parametrize("periodic",[(True,True),(False,False),(True,False),(False,True)])
def test_dense_independent_oracle(periodic):
    g=GridSpec(5,7,1.3,2.1);b=BoundarySpec(*periodic);rng=np.random.default_rng(42)
    a=independent_matrix(g,b)
    np.testing.assert_allclose(a,neg_laplacian_matrix(g,b).toarray(),rtol=1e-14,atol=1e-14)
    assert np.linalg.eigvalsh(a[1:,1:]).min()>0
    u,v=constrain(rng.normal(size=(g.ny,g.nx+1)),rng.normal(size=(g.ny+1,g.nx)),b)
    rho=1.7;dt=.03;rhs=-rho/dt*divergence(u,v,g).ravel()
    expected=np.r_[0,np.linalg.solve(a[1:,1:],rhs[1:])].reshape(g.ny,g.nx)
    expected-=expected.mean()
    for method in ("direct","cg")+(("fft",) if all(periodic) else ()):
        un,vn,p,stats=project(u,v,g,b,rho,dt,{"method":method,"rtol":1e-13,"atol":1e-14,"max_iterations":10000})
        np.testing.assert_allclose(p,expected,rtol=1e-10,atol=1e-10)
        assert abs(p.mean())<1e-12
        r=laplacian(p,g,b)-rho/dt*divergence(u,v,g)
        np.testing.assert_allclose(divergence(un,vn,g),-dt/rho*r,atol=1e-12)

def independent_rate(u,v,g,s):
    k=s["diffusivity_m2_s"];bc=s["boundary"]
    rates=[]
    for j in range(g.ny):
        for i in range(g.nx):
            rate=0.
            for speed,h,at_wall,side in ((-u[j,i],g.dx,i==0,"left"),(u[j,i+1],g.dx,i==g.nx-1,"right"),
                (-v[j,i],g.dy,j==0,"bottom"),(v[j+1,i],g.dy,j==g.ny-1,"top")):
                rate+=max(speed,0)/h
                coefficient=1 if not at_wall else {"periodic":1,"dirichlet":2,"neumann":0}[bc[side]["kind"]]
                rate+=coefficient*k/h**2
            rates.append(rate)
    return max(rates)

def test_200_seeded_invariant_fixtures():
    rng=np.random.default_rng(20261204)
    for i in range(200):
        g=GridSpec(int(rng.integers(4,13)),int(rng.integers(4,13)),float(rng.uniform(.5,2)),float(rng.uniform(.5,2)))
        b=BoundarySpec(bool(i&1),bool(i&2))
        u,v=constrain(rng.normal(0,.1,(g.ny,g.nx+1)),rng.normal(0,.1,(g.ny+1,g.nx)),b)
        un,vn,p,d=project(u,v,g,b,1.,.02,{"method":"auto","rtol":1e-12,"atol":1e-14,"max_iterations":10000})
        assert d["divergence_linf"]<=1e-8
        assert energy(un,vn,g,b)<=energy(u,v,g,b)*(1+1e-12)
        c=rng.random((g.ny,g.nx))
        s={"diffusivity_m2_s":float(rng.uniform(0,.1)),
            "boundary":{name:{"kind":"periodic"} if periodic else {"kind":"neumann","outward_gradient_per_m":0.}
                        for name,periodic in zip(("left","right","bottom","top"),(b.px,b.px,b.py,b.py))}}
        rate=outgoing_rate(un,vn,g,s)
        assert rate==pytest.approx(independent_rate(un,vn,g,s),rel=1e-13)
        dt=choose_dt({"mode":"adaptive","max_dt_s":.1,"safety":.5},rate,.05)
        assert dt*independent_rate(un,vn,g,s)<=.5*(1+1e-13)
        z,stats=scalar_step(c,un,vn,g,s,np.zeros_like(c),dt)
        assert z.min()>=-1e-12 and z.max()<=c.max()+1e-10
        assert abs(z.sum()-c.sum())<=1e-11*max(abs(c.sum()),1)
        if i%2==0:
            # Dirichlet face factor 2 and differing wall BCs, without assuming closed mass.
            for side,value in s["boundary"].items():
                if value["kind"]=="neumann":s["boundary"][side]={"kind":"dirichlet","value":.3}
            rate=outgoing_rate(un,vn,g,s)
            assert rate==pytest.approx(independent_rate(un,vn,g,s),rel=1e-13)
            z,stats=scalar_step(c,un,vn,g,s,np.full_like(c,.1),min(.02,.5/max(rate,1e-15)))
            assert abs(stats["balance_error"])<=1e-10 and z.min()>=-1e-12

@pytest.mark.parametrize("axis,sign",[(0,1),(0,-1),(1,1),(1,-1)])
def test_directional_transport_convergence(axis,sign):
    errors=[]
    for n in (32,64,128):
        g=GridSpec(n,4,1.,1.) if axis==0 else GridSpec(4,n,1.,1.);b=BoundarySpec(True,True)
        x,y=coordinates(g);q=x if axis==0 else y
        c=1+.5*np.cos(2*np.pi*q);u,v=zeros(g)
        speed=sign*.5
        (u if axis==0 else v).fill(speed)
        s={"diffusivity_m2_s":0.,"boundary":{k:{"kind":"periodic"} for k in ("left","right","bottom","top")}}
        T=.2;steps=math.ceil(T*abs(speed)*n/.4);dt=T/steps
        mass=c.sum()
        for _ in range(steps):c,_=scalar_step(c,u,v,g,s,np.zeros_like(c),dt)
        ref=1+.5*np.cos(2*np.pi*(q-speed*T))
        errors.append(np.linalg.norm(c-ref)/np.linalg.norm(ref-1))
        assert abs(c.sum()-mass)<=1e-11*mass
    assert min(np.log2(np.array(errors[:-1])/errors[1:]))>=.8

def test_taylor_green_three_levels(tmp_path):
    errors=[];energies=[]
    for n in (32,64,128):
        p=experiment("taylor-green",nx=n,duration_s=.5,sample_period_s=.5)
        r=run(p,output=tmp_path/str(n))
        errors.append(compare(r,"taylor-green")["relative_l2"])
        g=p.grid;b=BoundarySpec(True,True)
        e0=energy(frame(r,0,"u").data,frame(r,0,"v").data,g,b)
        e1=energy(frame(r,-1,"u").data,frame(r,-1,"v").data,g,b)
        assert e1<=e0*(1+1e-12)
    assert errors[1]<=.10
    assert min(np.log2(np.array(errors[:-1])/errors[1:]))>=.7,errors

def test_couette_poiseuille_profiles(tmp_path):
    for name in ("couette","poiseuille"):
        p=experiment(name,nx=64,duration_s=.5,sample_period_s=.5)
        d=p.to_dict();d["solver"]["pressure"]["method"]="direct"
        r=run(Project.from_dict(d),output=tmp_path/name)
        result=compare(r,name)
        assert result["relative_l2"]<=(.005 if name=="couette" else .01)
        assert result["vertical_max"]<1e-8
        if name=="poiseuille":assert result["relative_flow_error"]<=.01

def test_projection_fixture_and_cavity_not_steady(tmp_path):
    p=experiment("projection",nx=16,duration_s=.03)
    u,v,preview=projection_preview(p)
    assert preview["input_divergence_linf"]>0.1
    assert preview["relative_solenoidal_recovery"]<=1e-9
    assert preview["mean_u_before"]==pytest.approx(preview["mean_u_after"],abs=1e-12)
    r=run(p,output=tmp_path/"projection");assert compare(r,"projection")["relative_solenoidal_recovery"]<=1e-9
    p=experiment("cavity",nx=16,duration_s=.02)
    r=run(p,output=tmp_path/"cavity")
    ref=cavity_report(r)
    assert not ref["passed"] and len(ref["u_samples"])==len(ref["v_samples"])==15

def test_unsafe_fixed_dt_and_cg_failure(tmp_path):
    p=experiment("diffusion",nx=32,duration_s=.1)
    d=p.to_dict();d["solver"]["timestep"].update(mode="fixed",max_dt_s=.1)
    with pytest.raises(NumericalError,match="fixed dt"):run(Project.from_dict(d),output=tmp_path/"unsafe")
    r=open_run(tmp_path/"unsafe")
    assert r.status=="failed" and r.times==(0.,) and not r.manifest["accepted_dt_s"]
    g=GridSpec(9,11,1.,2.);b=BoundarySpec(False,False);rng=np.random.default_rng(42)
    u,v=constrain(rng.normal(size=(g.ny,g.nx+1)),rng.normal(size=(g.ny+1,g.nx)),b)
    with pytest.raises(NumericalError,match="did not converge"):
        project(u,v,g,b,1.,.1,{"method":"cg","rtol":1e-14,"atol":1e-15,"max_iterations":1})

def test_source_and_constant_cell_preservation():
    g=GridSpec(11,7,1.,2.);b=BoundarySpec(True,True)
    p=experiment("cellular",nx=11,ny=7).to_dict()
    from aetherfluid.numerics.momentum import init_velocity
    u,v=init_velocity(p,g,b);c=np.ones((g.ny,g.nx))
    s={"diffusivity_m2_s":.01,"boundary":{k:{"kind":"periodic"} for k in ("left","right","bottom","top")}}
    dt=min(.001,.5/outgoing_rate(u,v,g,s))
    for _ in range(100):c,_=scalar_step(c,u,v,g,s,np.full_like(c,.3),dt)
    np.testing.assert_allclose(c,1+100*dt*.3,atol=1e-12,rtol=0)

def test_diffusive_shear_mode_second_order():
    errors=[]
    for n in (32,64,128):
        g=GridSpec(4,n,1.,1.);b=BoundarySpec(True,True)
        u,v=zeros(g);y=(np.arange(n)+.5)/n;u[:]=np.sin(2*np.pi*y[:,None]);nu=.02;T=.2
        steps=math.ceil(T*nu/(.12*g.dy**2));dt=T/steps
        for _ in range(steps):
            ru,rv,_=momentum_rhs(u,v,g,b,nu);u+=dt*ru;v+=dt*rv
        exact=np.exp(-nu*4*np.pi**2*T)*np.sin(2*np.pi*y)
        errors.append(np.linalg.norm(u[:,0]-exact)/np.linalg.norm(exact))
    assert min(np.log2(np.array(errors[:-1])/errors[1:]))>=1.8
