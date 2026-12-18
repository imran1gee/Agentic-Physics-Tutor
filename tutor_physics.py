"""Validated projectile-motion tools shared by the tutor and visualizations."""
from dataclasses import dataclass, asdict
import math

@dataclass(frozen=True)
class Launch:
    speed: float = 20.0
    angle: float = 30.0
    height: float = 0.0
    mass: float = 1.0
    gravity: float = 9.81

    def __post_init__(self):
        if not all(math.isfinite(x) for x in asdict(self).values()):
            raise ValueError("All inputs must be finite.")
        if not (0 <= self.speed <= 100 and 0 <= self.angle <= 90 and
                0 <= self.height <= 100 and 0 < self.mass <= 100 and
                0 < self.gravity <= 50):
            raise ValueError("Inputs are outside supported ranges.")

    @property
    def vx(self):
        return 0.0 if self.angle == 90 else self.speed * math.cos(math.radians(self.angle))

    @property
    def vy(self):
        return self.speed * math.sin(math.radians(self.angle))

    @property
    def duration(self):
        return (self.vy + math.sqrt(self.vy**2 + 2*self.gravity*self.height))/self.gravity

    def state(self, t):
        if not math.isfinite(t) or not 0 <= t <= self.duration + 1e-9:
            raise ValueError("Time must be within the flight.")
        t = min(t, self.duration)
        return {"time_s": t, "x_m": self.vx*t,
                "y_m": max(0.0, self.height + self.vy*t - self.gravity*t*t/2),
                "vx_m_s": self.vx, "vy_m_s": self.vy-self.gravity*t,
                "ax_m_s2": 0.0, "ay_m_s2": -self.gravity}

    def summary(self):
        return {"inputs": asdict(self), "initial_vx_m_s": self.vx,
                "initial_vy_m_s": self.vy, "flight_time_s": self.duration,
                "range_m": self.vx*self.duration,
                "max_height_m": self.height+self.vy**2/(2*self.gravity),
                "apex_time_s": self.vy/self.gravity}
    
    def forces(self):
        return {"force_x_N": 0.0, "force_y_N": -self.mass*self.gravity,
                "ax_m_s2": 0.0, "ay_m_s2": -self.gravity,
                "assumption": "Gravity only; no air resistance; before ground contact"}

    def verify(self):
        """Independent consistency checks: landing equation, energy and apex."""
        t = self.duration
        raw_y = self.height + self.vy*t - self.gravity*t*t/2
        final_vy = self.vy-self.gravity*t
        energy_residual = (self.vx**2+final_vy**2)/2 - (
            (self.vx**2+self.vy**2)/2+self.gravity*self.height)
        apex_residual = self.vy-self.gravity*(self.vy/self.gravity)
        ok = all(abs(r)<1e-7 for r in (raw_y,energy_residual,apex_residual))
        return {"ok": ok, "landing_residual_m": raw_y,
                "energy_residual_J_per_kg": energy_residual,
                "apex_vertical_velocity_m_s": apex_residual}

TOOL_SCHEMA = [
    {"name":"projectile_summary","description":"Calculate time of flight, range, apex and initial velocity for the active launch.", "input_schema":{"type":"object","properties":{}}},
    {"name":"state_at_time","description":"Get position, velocity and acceleration at a time in seconds during the active flight.","input_schema":{"type":"object","properties":{"time_s":{"type":"number"}},"required":["time_s"]}},
    {"name":"free_body","description":"Get the gravity-only free-body diagram force components and acceleration.", "input_schema":{"type":"object","properties":{}}},
    {"name":"verify_physics","description":"Check landing, energy conservation and vertical velocity at the apex.","input_schema":{"type":"object","properties":{}}}
]

def call_tool(launch, name, args):
    try:
        if name == "projectile_summary" and not args: return launch.summary()
        if name == "free_body" and not args: return launch.forces()
        if name == "verify_physics" and not args: return launch.verify()
        if name == "state_at_time" and set(args)=={"time_s"} and isinstance(args["time_s"],(int,float)):
            return launch.state(args["time_s"])
        return {"error":"Unknown tool or invalid arguments."}
    except (ValueError, TypeError) as exc:
        return {"error":str(exc)}
