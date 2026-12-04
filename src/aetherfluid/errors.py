class FluidError(Exception):
    code = "fluid_error"
    exit_code = 4

class ValidationError(FluidError):
    code = "invalid_project"
    exit_code = 2

class CapabilityError(FluidError):
    code = "missing_capability"
    exit_code = 3

class NumericalError(FluidError):
    code = "numerical_failure"

class ResourceError(FluidError):
    code = "resource_limit"
    exit_code = 5

class StorageError(FluidError):
    code = "storage_error"
    exit_code = 6

class VerificationError(FluidError):
    code = "verification_failed"
    exit_code = 7

class Cancelled(FluidError):
    code = "cancelled"
    exit_code = 130
