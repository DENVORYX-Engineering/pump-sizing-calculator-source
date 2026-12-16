from dataclasses import dataclass, field
from typing import Literal

@dataclass(frozen=True)
class Fluid:
    density_kg_m3: float
    nu_m2_s: float
    vapor_pressure_pa_abs: float
    name: str = "Custom"
    temperature_c: float | None = None
    property_source: str = "User input"

    def validate(self):
        if self.density_kg_m3 <= 0 or self.nu_m2_s <= 0:
            raise ValueError("Fluid density and kinematic viscosity must be positive.")
        if self.vapor_pressure_pa_abs < 0:
            raise ValueError("Vapor pressure cannot be negative.")

@dataclass(frozen=True)
class Fitting:
    name: str
    quantity: int
    k: float
    velocity_basis: Literal["segment"] = "segment"
    source: str = "User input"

    def validate(self):
        if self.quantity < 0:
            raise ValueError(f"{self.name}: quantity cannot be negative.")
        if self.k < 0:
            raise ValueError(f"{self.name}: K cannot be negative.")
        if self.velocity_basis != "segment":
            raise ValueError("This initial engine supports only segment-velocity K values; other reference bases are not yet implemented.")

@dataclass(frozen=True)
class PipeSegment:
    name: str
    length_m: float
    diameter_m: float
    roughness_m: float
    hazen_williams_c: float = 130.0
    fittings: tuple[Fitting, ...] = field(default_factory=tuple)

    def validate(self):
        if self.length_m <= 0 or self.diameter_m <= 0:
            raise ValueError(f"{self.name}: length and internal diameter must be positive.")
        if self.roughness_m < 0:
            raise ValueError(f"{self.name}: roughness cannot be negative.")
        if self.hazen_williams_c <= 0:
            raise ValueError(f"{self.name}: Hazen-Williams C must be positive.")
        for fitting in self.fittings:
            fitting.validate()

@dataclass(frozen=True)
class Boundary:
    kind: Literal["open", "pressurized"]
    elevation_m: float
    pressure_pa: float = 101325.0
    pressure_type: Literal["absolute", "gauge"] = "absolute"
    velocity_m_s: float = 0.0
    atmospheric_pressure_pa: float = 101325.0

    def absolute_pressure(self):
        if self.kind == "open":
            if self.atmospheric_pressure_pa <= 0:
                raise ValueError("Atmospheric pressure must be positive.")
            return self.atmospheric_pressure_pa
        if self.pressure_type == "absolute":
            p = self.pressure_pa
        elif self.pressure_type == "gauge":
            p = self.pressure_pa + self.atmospheric_pressure_pa
        else:
            raise ValueError("Unknown pressure type.")
        if p <= 0:
            raise ValueError("Absolute boundary pressure must be positive.")
        return p

@dataclass(frozen=True)
class FlowCase:
    flow_m3_s: float
    friction_method: Literal["darcy", "hazen_williams"] = "darcy"
    friction_factor_method: Literal["swamee_jain", "colebrook_white"] = "swamee_jain"

@dataclass(frozen=True)
class Efficiencies:
    pump: float
    motor: float
    transmission: float = 1.0

    def validate(self):
        for name, value in (("pump", self.pump), ("motor", self.motor), ("transmission", self.transmission)):
            if not 0 < value <= 1:
                raise ValueError(f"{name} efficiency must be in the range (0, 1].")
