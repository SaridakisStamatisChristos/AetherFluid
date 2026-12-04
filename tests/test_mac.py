import numpy as np
import pytest
from aetherfluid.model import GridSpec, BoundarySpec
from aetherfluid.numerics.mac import *

@pytest.mark.parametrize("shape",[(7,13),(16,16),(31,9)])
@pytest.mark.parametrize("periodic",[(True,True),(False,False),(True,False),(False,True)])
def test_adjoint(shape,periodic):
    g=GridSpec(*shape,1.3,2.1); b=BoundarySpec(*periodic)
    rng=np.random.default_rng(42)
    p=rng.normal(size=(g.ny,g.nx))
    u,v=constrain(rng.normal(size=(g.ny,g.nx+1)),rng.normal(size=(g.ny+1,g.nx)),b)
    a,c=gradient(p,g,b)
    lhs=(p*divergence(u,v,g)).sum()*g.dx*g.dy
    rhs=face_inner(u,v,a,c,g,b)
    assert abs(lhs+rhs)<=1e-12*max(abs(lhs),abs(rhs),1)
    matrix=neg_laplacian_matrix(g,b)
    np.testing.assert_allclose(laplacian(p,g,b).ravel(),-matrix@p.ravel(),rtol=1e-12,atol=1e-12)
    assert np.max(np.abs(laplacian(np.ones_like(p),g,b)))==0
    x,y=coordinates(g)
    gx,gy=gradient(2*x-3*y,g,b)
    np.testing.assert_allclose(gx[:,1:-1],2,atol=1e-12)
    np.testing.assert_allclose(gy[1:-1,:],-3,atol=1e-12)
