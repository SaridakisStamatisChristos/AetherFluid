import math
from ..errors import NumericalError

def choose_dt(config,rate,remaining,previous=None):
    if not math.isfinite(rate) or rate<0 or not math.isfinite(remaining) or remaining<=0:
        raise NumericalError("invalid timestep state")
    requested=config["max_dt_s"]
    admitted=config["safety"]/rate if rate else math.inf
    if config["mode"]=="fixed":
        if requested>admitted*(1+1e-13):
            raise NumericalError(f"fixed dt {requested:g} exceeds admission {admitted:g}")
        dt=min(requested,remaining)
    else:
        dt=min(requested,remaining,admitted,1.25*previous if previous is not None else math.inf)
    if dt<=0 or not math.isfinite(dt): raise NumericalError("timestep underflow")
    return dt
