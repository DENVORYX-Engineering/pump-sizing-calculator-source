import math

def friction_factor(reynolds: float, relative_roughness: float, method: str = "swamee_jain") -> float:
    if reynolds <= 0:
        raise ValueError("Reynolds number must be positive.")
    if relative_roughness < 0:
        raise ValueError("Relative roughness cannot be negative.")
    if reynolds < 2300:
        return 64.0 / reynolds
    if reynolds < 4000:
        raise ValueError("Transitional flow (2300 <= Re < 4000): friction factor is not returned as a definitive result.")
    if method == "swamee_jain":
        term = relative_roughness / 3.7 + 5.74 / (reynolds ** 0.9)
        return 0.25 / (math.log10(term) ** 2)
    if method == "colebrook_white":
        # Solve x = 1/sqrt(f) with a bracketed bisection method.
        def residual(x):
            return x + 2.0 * math.log10(relative_roughness / 3.7 + 2.51 * x / reynolds)
        lo, hi = 1.0, 20.0
        flo, fhi = residual(lo), residual(hi)
        if flo * fhi > 0:
            raise RuntimeError("Colebrook-White solver could not bracket a solution.")
        for _ in range(200):
            mid = (lo + hi) / 2.0
            fm = residual(mid)
            if abs(fm) < 1e-12 or (hi - lo) < 1e-12:
                return 1.0 / (mid * mid)
            if flo * fm <= 0:
                hi, fhi = mid, fm
            else:
                lo, flo = mid, fm
        raise RuntimeError("Colebrook-White solver did not converge.")
    raise ValueError(f"Unknown friction factor method: {method}")


def churchill_friction_factor(reynolds: float, relative_roughness: float) -> float:
    """Churchill all-regime Darcy friction factor (1977)."""
    if reynolds <= 0:
        raise ValueError("Reynolds number must be positive.")
    if relative_roughness < 0:
        raise ValueError("Relative roughness cannot be negative.")
    a_inner = (7.0 / reynolds) ** 0.9 + 0.27 * relative_roughness
    if a_inner <= 0:
        raise ValueError("Invalid Churchill correlation input.")
    A = (2.457 * math.log(1.0 / a_inner)) ** 16
    B = (37530.0 / reynolds) ** 16
    return 8.0 * ((8.0 / reynolds) ** 12 + 1.0 / ((A + B) ** 1.5)) ** (1.0 / 12.0)
