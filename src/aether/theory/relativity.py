"""Theory lab: model registry, symbolic curvature, geodesics and numerical validation.

Units G = c = 1. All models are static, spherically symmetric:
ds^2 = -f(r) dt^2 + dr^2 / f(r) + r^2 dOmega^2
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

import numpy as np
import sympy as sp
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar

r, M, p, th = sp.symbols("r M p theta", positive=True)


@dataclass(frozen=True)
class Model:
    name: str
    f: sp.Expr
    parameter: str
    assumptions: str
    equations: str
    validity: str
    reference: str
    limitations: str


REGISTRY: dict[str, Model] = {m.name: m for m in (
    Model("schwarzschild", 1 - 2 * M / r, "none", "vacuum, static, spherical, asymptotically flat",
          "R_ab = 0", "r > 2M (exterior)", "Schwarzschild 1916; textbook GR", "no rotation or charge"),
    Model("reissner-nordstrom", 1 - 2 * M / r + p**2 / r**2, "charge Q", "electrovacuum, static, spherical",
          "G_ab = 8 pi T_ab (Maxwell field)", "|Q| <= M, outside the outer horizon", "textbook GR",
          "astrophysical black holes are expected to carry negligible charge"),
    Model("bardeen", 1 - 2 * M * r**2 / (r**2 + p**2) ** sp.Rational(3, 2), "core g",
          "phenomenological regular black hole; needs a non-standard matter source", "G_ab = 8 pi T_ab",
          "g <= 4M/(3 sqrt 3) for a horizon", "Bardeen 1968", "not derived from established field equations"),
    Model("schwarzschild-de-sitter", 1 - 2 * M / r - p * r**2 / 3, "Lambda", "vacuum with cosmological constant",
          "R_ab = Lambda g_ab", "0 <= 9 Lambda M^2 < 1, between the two horizons", "Kottler 1918",
          "static patch only; not asymptotically flat, so deflection at infinity is undefined"),
)}


@lru_cache
def _general_curvature() -> tuple[sp.Function, dict[str, sp.Expr]]:
    """Christoffel -> Riemann -> Ricci and Kretschmann, derived once for an arbitrary f(r)."""
    F = sp.Function("F")(r)
    t, ph = sp.symbols("t phi")
    x = [t, r, th, ph]
    g = [-F, 1 / F, r**2, r**2 * sp.sin(th) ** 2]  # diagonal metric
    R4 = range(4)

    def d(i: int, j: int, k: int) -> sp.Expr:  # d g_ij / d x^k
        return sp.diff(g[i], x[k]) if i == j else sp.S.Zero

    G = [[[sp.simplify((d(a, b, c) + d(a, c, b) - d(b, c, a)) / (2 * g[a])) for c in R4] for b in R4] for a in R4]
    Riem = {}
    for a in R4:
        for b in R4:
            for c in R4:
                for e in R4:
                    v = sp.diff(G[a][b][e], x[c]) - sp.diff(G[a][b][c], x[e]) + sum(
                        G[a][c][m] * G[m][b][e] - G[a][e][m] * G[m][b][c] for m in R4)
                    if v != 0 and (v := sp.simplify(v)) != 0:
                        Riem[a, b, c, e] = v
    ricci = [[sp.simplify(sum(Riem.get((a, b, a, e), 0) for a in R4)) for e in R4] for b in R4]
    out = {
        "ricci_scalar": sum(ricci[a][a] / g[a] for a in R4),
        "ricci_tensor_max": sum(ricci[a][b] ** 2 for a in R4 for b in R4),  # sum of squared components
        "kretschmann": sum(v**2 * g[a] / (g[b] * g[c] * g[e]) for (a, b, c, e), v in Riem.items()),
    }
    return F, out


@lru_cache
def curvature(name: str) -> dict[str, sp.Expr]:
    F, general = _general_curvature()
    return {k: sp.simplify(v.subs(F, REGISTRY[name].f).doit()) for k, v in general.items()}


def metric_functions(name: str, mass: float, param: float) -> tuple[Callable, Callable]:
    expr = REGISTRY[name].f.subs({M: mass, p: param})
    return sp.lambdify(r, expr, "numpy"), sp.lambdify(r, sp.diff(expr, r), "numpy")


def photon_sphere(name: str, param: float, mass: float = 1.0) -> tuple[float, float]:
    """(radius, critical impact parameter): the minimum of r / sqrt(f) outside the horizon."""
    f, _ = metric_functions(name, mass, param)
    grid = np.linspace(1.0 * mass, 4 * mass, 3001)  # event horizons of these models lie below 4M
    inside = grid[f(grid) <= 0]
    if inside.size == 0:
        raise ValueError(f"{name} with parameter {param} has no horizon: outside validity range")
    lo = brentq(f, inside[-1], inside[-1] + 0.01 * mass)
    res = minimize_scalar(lambda x: x / np.sqrt(f(x)), bounds=(lo * 1.0001, 6 * mass), method="bounded",
                          options={"xatol": 1e-10})
    return float(res.x), float(res.fun)


def light_deflection(name: str, b: float, param: float = 0.0, mass: float = 1.0, rtol: float = 1e-11) -> float:
    """Integrate the null geodesic u'' = -(F(u)u)' / 2 in u=1/r until it escapes."""
    if name == "schwarzschild-de-sitter":
        raise ValueError("deflection at infinity is undefined in a de Sitter spacetime")
    f, df = metric_functions(name, mass, param)

    def rhs(_, y):
        u, du = y
        rr = 1 / max(u, 1e-12)
        dfdu = -df(rr) * rr**2
        return [du, -u * f(rr) - 0.5 * u**2 * dfdu]

    def escaped(_, y):
        return y[0]

    escaped.terminal, escaped.direction = True, -1
    sol = solve_ivp(rhs, (0, 40), [1e-12, 1 / b], events=escaped, rtol=rtol, atol=1e-13, method="DOP853")
    if not sol.success or not sol.t_events[0].size:
        raise ArithmeticError(f"geodesic did not escape (captured or solver failure): {sol.message}")
    return float(sol.t_events[0][0] - np.pi)


def light_path(name: str, b: float, param: float = 0.0, mass: float = 1.0) -> dict:
    """Trajectory (r, phi) of a ray from far away; ends on escape or at the horizon."""
    f, df = metric_functions(name, mass, param)
    if b <= 0:
        raise ValueError("impact parameter must be positive")
    photon_sphere(name, param, mass)  # raises outside the validity range

    def rhs(_, y):
        u, du = y
        rr = 1 / max(u, 1e-12)
        return [du, -u * f(rr) + 0.5 * df(rr)]

    far = (12 if name == "schwarzschild-de-sitter" else 40) * mass  # stay inside the static patch

    def escaped(_, y):
        return y[0] - 1 / far

    def horizon(_, y):
        return f(1 / max(y[0], 1e-12))

    escaped.terminal, escaped.direction = True, -1
    horizon.terminal = True
    u0 = 1 / far
    du0 = np.sqrt(1 / b**2 - u0**2 * f(1 / u0))
    sol = solve_ivp(rhs, (0, 12 * np.pi), [u0, du0], events=(escaped, horizon), rtol=1e-10, atol=1e-12,
                    max_step=0.02, method="DOP853")
    if not sol.success:
        raise ArithmeticError(sol.message)
    outcome = "captured" if sol.t_events[1].size else "escaped" if sol.t_events[0].size else "still orbiting"
    return {"r": (1 / sol.y[0]).tolist(), "phi": sol.t.tolist(), "outcome": outcome}


def perihelion_advance(a: float, e: float, mass: float = 1.0) -> float:
    """Schwarzschild advance per orbit from numerically integrating u'' + u = M/L^2 + 3Mu^2."""
    r_p, r_a = a * (1 - e), a * (1 + e)
    u1, u2 = 1 / r_p, 1 / r_a
    # angular momentum from the two exact turning points
    L2 = (2 * mass * (u1 - u2)) / (u1**2 - u2**2 - 2 * mass * (u1**3 - u2**3))

    def rhs(_, y):
        return [y[1], -y[0] + mass / L2 + 3 * mass * y[0] ** 2]

    def perihelion(_, y):
        return y[1]

    perihelion.direction = -1
    sol = solve_ivp(rhs, (0, 9), [u1, 0.0], events=perihelion, rtol=1e-12, atol=1e-15, method="DOP853")
    hits = [t for t in sol.t_events[0] if t > 1]
    if not hits:
        raise ArithmeticError("no second perihelion found")
    return float(hits[0] - 2 * np.pi)


def isco(name: str, param: float, mass: float = 1.0) -> float:
    """Innermost stable circular orbit: minimum of L^2(r) = r^3 f' / (2f - r f')."""
    f, df = metric_functions(name, mass, param)
    rs, _ = photon_sphere(name, param, mass)

    def L2(x: float) -> float:
        d = 2 * f(x) - x * df(x)
        return float(x**3 * df(x) / d) if d > 0 else float("inf")

    res = minimize_scalar(L2, bounds=(rs * 1.05, 12 * mass), method="bounded", options={"xatol": 1e-10})
    if not res.success or res.x > 11.9 * mass:
        raise ArithmeticError("no innermost stable circular orbit found in range")
    return float(res.x)


def convergence_study(name: str, param: float, b: float = 20.0) -> dict:
    """Numerical stability: deflection against solver tolerance, reference rtol 1e-13."""
    ref = light_deflection(name, b, param, rtol=1e-13)
    rows = [{"rtol": t, "error": abs(light_deflection(name, b, param, rtol=t) - ref)}
            for t in (1e-5, 1e-7, 1e-9, 1e-11)]
    errs = [x["error"] for x in rows]
    return {"b": b, "parameter": param, "reference_deflection": ref, "rows": rows,
            "converges": errs[-1] < 1e-8 and errs[-1] <= errs[0]}


def validate_model(name: str) -> list[dict]:
    """Checks against independent closed-form results."""
    checks = []

    def add(label: str, value: float, expected: float, tol: float) -> None:
        err = abs(value - expected) / abs(expected) if expected else abs(value)
        checks.append({"name": label, "value": float(value), "expected": float(expected),
                       "error": float(err), "tolerance": tol, "passed": bool(err <= tol)})

    c = curvature(name)
    at = {M: 1, r: 7, p: sp.Rational(1, 2), th: sp.pi / 2}
    if name == "schwarzschild":
        add("Ricci tensor vanishes", float(c["ricci_tensor_max"].subs(at).evalf(30)), 0, 1e-12)
        add("Kretschmann = 48 M^2/r^6", float(c["kretschmann"].subs(at).evalf(30)), 48 / 7**6, 1e-12)
        add("photon sphere r = 3M", photon_sphere(name, 0)[0], 3, 1e-6)
        add("shadow b = 3 sqrt3 M", photon_sphere(name, 0)[1], 3 * 3**0.5, 1e-9)
        b = 1000.0
        add("light deflection, 2nd-order series", light_deflection(name, b), 4 / b + 15 * np.pi / (4 * b**2), 1e-4)
        a, e = 2000.0, 0.3
        add("perihelion advance 6 pi M / a(1-e^2)", perihelion_advance(a, e), 6 * np.pi / (a * (1 - e**2)), 5e-3)
    elif name == "reissner-nordstrom":
        add("Ricci scalar vanishes (traceless source)", float(c["ricci_scalar"].subs(at).evalf(30)), 0, 1e-12)
        Q = 0.5
        add("photon sphere closed form", photon_sphere(name, Q)[0], (3 + (9 - 8 * Q**2) ** 0.5) / 2, 1e-6)
    elif name == "schwarzschild-de-sitter":
        lam = sp.Rational(1, 100)
        add("Ricci scalar = 4 Lambda", float(c["ricci_scalar"].subs({**at, p: lam}).evalf(30)), 0.04, 1e-12)
        add("photon sphere stays at 3M", photon_sphere(name, 0.01)[0], 3, 1e-6)
        add("shadow b = 3 sqrt3 M / sqrt(1 - 9 Lambda M^2)", photon_sphere(name, 0.01)[1],
            3 * 3**0.5 / (1 - 0.09) ** 0.5, 1e-6)
    else:
        limit = float(c["kretschmann"].subs({M: 1, p: 0, r: 7, th: 1}).evalf(30))
        add("reduces to Schwarzschild at g = 0", limit, 48 / 7**6, 1e-12)
        add("Kretschmann finite at the centre (ratio r=1e-4 / r=1e-5)",
            float(c["kretschmann"].subs({M: 1, p: sp.Rational(1, 2), r: sp.Rational(1, 10**4), th: 1}).evalf(40))
            / float(c["kretschmann"].subs({M: 1, p: sp.Rational(1, 2), r: sp.Rational(1, 10**5), th: 1}).evalf(40)), 1, 1e-4)
    return checks


def parameter_study(name: str, values: list[float]) -> list[dict]:
    """Observable predictions and their difference from Schwarzschild, with convergence check."""
    rows = []
    for v in values:
        rp, bc = photon_sphere(name, v)
        row = {"parameter": v, "photon_sphere_r": rp, "shadow_b": bc,
               "shadow_change_percent": 100 * (bc / (3 * 3**0.5) - 1), "isco_r": isco(name, v)}
        if name != "schwarzschild-de-sitter":
            d = light_deflection(name, 20.0, v)
            row["deflection_b20"] = d
            row["solver_sensitivity"] = abs(d - light_deflection(name, 20.0, v, rtol=1e-8))
        rows.append(row)
    return rows
