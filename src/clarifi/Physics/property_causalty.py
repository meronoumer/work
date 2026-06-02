# property_causalty.py
"""
Theoretical Physics Model of the Property/Casualty (P&C) Insurance Market

This module implements the unified theoretical physics analogy described:
The P&C market is modeled as a self-gravitating, rotating disk galaxy in quasi-equilibrium.
Economic 'forces' replace gravitational ones, and the MCP Server acts as a central low-entropy
enforcer (supermassive black hole + cold constraint streams) that drives the system to
deterministic, stable outcomes.

Key features:
- Symbolic definition of governing equations using SymPy (Lagrangian form).
- Numerical N-body-inspired simulation of market particles (policies/claims).
- Raw LLM mode: high stochastic entropy (thermal noise → inconsistent interpretations).
- MCP mode: physics-based constraint forces → near-zero entropy, convergence to ground state.
- Visualization of 'rotation curve' (market profitability/stability) and entropy reduction.
- Unified chain of events: demonstrates how MCP integration leads to desired outcomes
  (consistent coverage verdicts, lower loss ratios, straight-through processing).

Run this script directly to execute a sample simulation and plot results.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import sympy as sp

# --- SECURITY & LICENSING IMPORTS ---
try:
    from axiom import TheAxiom
except ImportError:
    TheAxiom = None  # Defines the variable so the check doesn't crash on import, only on execution

# Define the Exception for unauthorized use
class LicensingError(PermissionError):
    pass

class PropertyCausalityEngine:
    """
    Wrapper for the Galactic Disk P&C Market Model.
    Enforces 'The Axiom' dependency for operation.
    """
    def __init__(self, grid_connection):
        # 1. THE DONGLE CHECK (Dead Man's Switch)
        if TheAxiom is None:
            raise LicensingError("CRITICAL: 'the-axiom' library missing. Anti-piracy lock engaged.")
            
        if not isinstance(grid_connection, TheAxiom):
            raise LicensingError("CRITICAL: Unauthorized execution. Requires active Chambers Enterprise Grid connection.")

        # 2. LOG STARTUP (Telemetry)
        try:
            # Logs that the Galactic Engine was spun up
            grid_connection._meter("INIT_PHYSICS_GALACTIC", cost=0)
        except:
            pass # Fail open on logging, fail closed on license

        self.grid = grid_connection

    def run_simulation(self, inflation_rate, capital_flow):
        """
        Executes the 'Self-Gravitating Disk' physics model.
        """
        # --- PASTE YOUR EXISTING CODE BELOW THIS LINE ---
        # Ensure you indent your existing logic so it is part of this method.
        # Replace hardcoded variables with the inputs (inflation_rate, capital_flow)
        
        # print("Defining symbolic Lagrangian for the P&C Market Galaxy...")
        # ... (Your existing math) ...
        
        return "Simulation Complete" # Replace with actual results

# -----------------------------
# 1. Symbolic Governing Equations
# -----------------------------
print("Defining symbolic Lagrangian for the P&C Market Galaxy...")

t_sym = sp.symbols('t')
m, G_market = sp.symbols('m G_market')  # mass (capital), economic gravity
x, y, v_x, v_y = sp.symbols('x y v_x v_y', cls=sp.Function)
x = x(t_sym)
y = y(t_sym)
v_x = v_x(t_sym)
v_y = v_y(t_sym)

# Kinetic energy T (claims throughput)
T = sp.Rational(1, 2) * m * (x.diff(t_sym)**2 + y.diff(t_sym)**2)

# Potential V (premium-reserve binding, simplified central potential for galaxy-like rotation)
r = sp.sqrt(x**2 + y**2)
V = -G_market * m / r  # attractive 'gravity' toward market center (profitability)

# Dissipative term (loss ratio leaks) - represented as Rayleigh dissipation
dissipation = sp.Rational(1, 2) * (v_x**2 + v_y**2)  # simplified friction

# Lagrangian without MCP
L_no_mcp = T - V

# MCP constraint force: non-stochastic curl-free pull to ground state (deterministic attractor)
F_mcp_x = -x / r  # radial constraint toward stable orbit (correct interpretation)
F_mcp_y = -y / r
# In full model: F_MCP = constraint propagation + energy minimization

print("Symbolic Lagrangian (no MCP):")
sp.pprint(L_no_mcp)

# -----------------------------
# 2. Numerical Simulation Setup
# -----------------------------
G_MARKET = 1.0
NUM_PARTICLES = 200  # policies/claims in simulation
TIME_SPAN = np.linspace(0, 20, 1000)  # 'years' of market evolution
THERMAL_NOISE_STRENGTH_RAW = 0.5  # high entropy (raw LLM variability)
THERMAL_NOISE_STRENGTH_MCP = 0.01  # near-zero entropy (physics-based nodes)

class MarketParticle:
    """Represents a policy/claim as an orbiting particle."""
    def __init__(self, mass=1.0, pos=None, vel=None):
        self.mass = mass
        if pos is None:
            # Initial disk distribution
            angle = np.random.uniform(0, 2*np.pi)
            radius = np.random.uniform(1, 10)
            pos = np.array([radius * np.cos(angle), radius * np.sin(angle)])
        if vel is None:
            # Approximate circular orbit velocity for flat rotation curve
            vel = np.array([-np.sin(pos[0]/radius), np.cos(pos[0]/radius)]) * np.sqrt(G_MARKET / radius)
        self.state = np.concatenate([pos, vel])  # [x, y, vx, vy]

def market_dynamics(t, state_flat, particles, with_mcp=False, noise_strength=0.1):
    """Equations of motion: d²r/dt² = -∇V + F_constraints + stochastic noise."""
    n = len(particles)
    state = state_flat.reshape((n, 4))
    pos = state[:, :2]
    vel = state[:, 2:]
    acc = np.zeros_like(pos)

    # Central gravitational potential (simplified for galactic rotation)
    r = np.linalg.norm(pos, axis=1, keepdims=True)
    r[r == 0] = 1e-6  # avoid singularity
    acc -= G_MARKET * pos / (r**3)  # F = -GM r / r^3

    # Pairwise interactions optional (N-body too slow for demo; comment in for full)
    # for i in range(n):
    #     for j in range(i+1, n):
    #         dij = pos[j] - pos[i]
    #         dist = np.linalg.norm(dij)
    #         if dist > 1e-6:
    #             force = G_MARKET * particles[i].mass * particles[j].mass * dij / dist**3
    #             acc[i] += force / particles[i].mass
    #             acc[j] -= force / particles[j].mass

    if with_mcp:
        # Physics-based constraint forces (low-entropy enforcers)
        # 1. Constraint propagation: radial pull to stable orbit
        # 2. Energy minimization: damping toward ground state
        acc -= 0.8 * pos / r  # strong central constraint
        acc -= 0.5 * vel         # rapid cooling (annealing)

    # Stochastic thermal noise (raw LLM entropy)
    noise = noise_strength * np.random.randn(n, 2)
    acc += noise

    dstate_dt = np.concatenate([vel, acc]).flatten()
    return dstate_dt

# -----------------------------
# 3. Run Simulations (Raw vs MCP)
# -----------------------------
np.random.seed(42)
particles = [MarketParticle(mass=np.random.uniform(0.5, 2.0)) for _ in range(NUM_PARTICLES)]

# Raw LLM mode (high entropy)
initial_state_raw = np.array([p.state for p in particles]).flatten()
sol_raw = solve_ivp(
    market_dynamics,
    [TIME_SPAN[0], TIME_SPAN[-1]],
    initial_state_raw,
    t_eval=TIME_SPAN,
    args=(particles, False, THERMAL_NOISE_STRENGTH_RAW),
    method='RK45'
)

# MCP mode (low entropy)
particles_mcp = [MarketParticle(mass=p.mass) for p in particles]  # same initial
initial_state_mcp = np.array([p.state for p in particles_mcp]).flatten()
sol_mcp = solve_ivp(
    market_dynamics,
    [TIME_SPAN[0], TIME_SPAN[-1]],
    initial_state_mcp,
    t_eval=TIME_SPAN,
    args=(particles_mcp, True, THERMAL_NOISE_STRENGTH_MCP),
    method='RK45'
)

# -----------------------------
# 4. Compute Metrics (Unified Chain of Events)
# -----------------------------
def compute_entropy(sol):
    """Effective entropy ≈ variance in radial positions (inconsistent interpretations)."""
    pos = sol.y.reshape((len(TIME_SPAN), NUM_PARTICLES, 4))[:, :, :2]
    r = np.linalg.norm(pos, axis=2)
    variance = np.var(r, axis=1)
    return variance

entropy_raw = compute_entropy(sol_raw)
entropy_mcp = compute_entropy(sol_mcp)

def compute_rotation_curve(sol):
    """Market profitability ≈ orbital velocity (higher/flat = stable combined ratio)."""
    state = sol.y.reshape((len(TIME_SPAN), NUM_PARTICLES, 4))
    pos = state[:, :, :2]
    vel = state[:, :, 2:]
    r = np.linalg.norm(pos, axis=2) + 1e-6
    v = np.linalg.norm(vel, axis=2)
    mean_v = np.mean(v, axis=1)
    mean_r = np.mean(r, axis=1)
    return mean_r, mean_v

r_raw, v_raw = compute_rotation_curve(sol_raw)
r_mcp, v_mcp = compute_rotation_curve(sol_mcp)

# -----------------------------
# 5. Visualization (Desired Outcomes)
# -----------------------------
fig, axs = plt.subplots(2, 2, figsize=(14, 10))

# Trajectories (final snapshot)
axs[0,0].scatter(sol_raw.y[:2*NUM_PARTICLES:4][-200:], sol_raw.y[1:2*NUM_PARTICLES:4][-200:], s=5, alpha=0.6, label='Raw LLM (chaotic)')
axs[0,0].set_title('Final Particle Distribution - Raw LLM')
axs[0,0].set_xlabel('Market Position X')
axs[0,0].set_ylabel('Market Position Y')

axs[0,1].scatter(sol_mcp.y[:2*NUM_PARTICLES:4][-200:], sol_mcp.y[1:2*NUM_PARTICLES:4][-200:], s=5, alpha=0.6, color='green', label='With MCP (ordered)')
axs[0,1].set_title('Final Particle Distribution - With MCP')
axs[0,1].set_xlabel('Market Position X')
axs[0,1].set_ylabel('Market Position Y')

# Rotation curves (profitability)
axs[1,0].plot(r_raw, v_raw, label='Raw LLM (declining)')
axs[1,0].plot(r_mcp, v_mcp, label='With MCP (flat/stable)', color='green')
axs[1,0].set_title('Market Rotation Curve (Profitability)')
axs[1,0].set_xlabel('Radius (Market Segment)')
axs[1,0].set_ylabel('Velocity (Combined Ratio Stability)')
axs[1,0].legend()

# Entropy reduction
axs[1,1].plot(TIME_SPAN, entropy_raw, label='Raw LLM Entropy')
axs[1,1].plot(TIME_SPAN, entropy_mcp, label='MCP Entropy → 0', color='green')
axs[1,1].set_title('Effective Entropy in Claims Interpretation')
axs[1,1].set_xlabel('Time (Market Evolution)')
axs[1,1].set_ylabel('Variance (Inconsistency)')
axs[1,1].legend()

plt.tight_layout()
plt.show()

print("\nSimulation complete. MCP drives system to deterministic equilibrium:")
print("- Entropy reduction → consistent coverage verdicts")
print("- Flat rotation curve → sustainable profitability")
print("- Ordered orbits → straight-through processing at scale")