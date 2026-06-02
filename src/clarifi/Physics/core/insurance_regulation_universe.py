# insurance_regulation_universe.py
"""
Theoretical 'Regulation Universe' Model of the US Insurance Industry

Inspired by the derived PPFS constant (Policyholder Protection via Fairness and Solvency):
PPFS = Fair Claims & Trade Practices × Solvency Assurance

- Regulatory framework = bounded universe with invariant 'gravitational' fields (universal principles).
- Insurers = particles orbiting in compliance potential wells.
- Universal principles (unfair practices prohibition, fair claims, utmost good faith, solvency, licensing) = deep central attractors.
- State variations = local perturbations (allowed if within universals).
- Non-compliance = escape trajectories or instability (enforcement/revocation).

Compliant mode: Stable bound orbits (sustained operations).
Violator mode: Chaotic/escape (regulatory action).

Quantitative metric: Regulatory Compliance Index (RCI) ≈ binding_energy × (1 / violation_entropy)
Higher RCI = greater alignment with PPFS invariant (universal guardrails).
"""

import numpy as np
import matplotlib.pyplot as plt
import sympy as sp

# -----------------------------
# 1. Symbolic PPFS Constant & Principles
# -----------------------------
print("Insurance Regulation Universe - PPFS Model")

t_sym = sp.symbols('t')
x = sp.Function('x')(t_sym)  # Insurer compliance state
F_fair = sp.symbols('F_fair_claims_trade')  # Fairness force
S_solvency = sp.symbols('S_solvency_assurance')  # Solvency binding

# PPFS 'E=mc²' equivalent: Multiplicative invariance
PPFS = F_fair * S_solvency

# Regulatory 'force' equation (compliance motion)
gamma_reg = sp.symbols('gamma_state_variation')  # State friction/perturbation
langevin_reg = gamma_reg * x.diff(t_sym) + (1 - PPFS) * x  # Deviation from PPFS drives instability

print("Symbolic PPFS Invariant:")
sp.pprint(PPFS)

print("\nCompliance Dynamics (Deviation from Universals):")
sp.pprint(langevin_reg)

# -----------------------------
# 2. Simulation Setup (Regulation Universe)
# -----------------------------
NUM_INSURERS = 300  # Particles (P&C, life, health providers)
TIME_STEPS = 4000
DT = 0.01

# Potential landscape: Deep central well (universal principles) + local state perturbations
def regulatory_potential(x, ppfs_strength=1.0):
    # Central PPFS well (universal guardrails)
    base = 0.5 * x**4 - 10 * ppfs_strength * x**2
    # Local state variations (allowed perturbations)
    base += 0.8 * np.sin(3 * x)
    return base

def regulatory_force(x, ppfs_strength=1.0):
    return -(2 * x**3 - 20 * ppfs_strength * x + 2.4 * np.cos(3 * x))

# Parameters
FRICTION_STATE = 1.2  # Variation drag
PPFS_COMPLIANT = 1.0   # Full universal adherence
PPFS_VIOLATOR = 0.4    # Weak (unfair practices/solvency gaps)
ENFORCEMENT_FREQ = 0.015  # Regulatory 'shocks'
ENFORCEMENT_STRENGTH = 3.0

def simulate_regulation(ppfs_strength):
    trajectories = np.zeros((NUM_INSURERS, TIME_STEPS))
    positions = np.random.uniform(-4, 4, NUM_INSURERS)  # Initial compliance states
    trajectories[:, 0] = positions
    noise_scale = np.sqrt(2 * 0.5 * DT)  # Moderate market noise
    
    for t in range(1, TIME_STEPS):
        pos = trajectories[:, t-1]
        f = regulatory_force(pos, ppfs_strength)
        
        # Enforcement actions (target violators)
        if np.random.rand() < ENFORCEMENT_FREQ:
            violators = pos > 2  # Deviated from center
            f[violators] -= ENFORCEMENT_STRENGTH * np.sign(pos[violators])
        
        noise = np.random.randn(NUM_INSURERS) * noise_scale
        delta = (f / FRICTION_STATE + noise) * DT
        trajectories[:, t] = pos + delta
    
    return trajectories

np.random.seed(42)
traj_compliant = simulate_regulation(PPFS_COMPLIANT)
traj_violator = simulate_regulation(PPFS_VIOLATOR)

# -----------------------------
# 3. Regulatory Compliance Index (RCI)
# -----------------------------
COMPLIANCE_CENTER = 0.0
RADIUS = 2.0  # Bound within universals

def compute_rci(traj, ppfs_strength):
    final_pos = traj[:, -1]
    bound = np.mean(np.abs(final_pos - COMPLIANCE_CENTER) < RADIUS)
    entropy = np.var(final_pos)  # Deviation spread
    binding_energy = ppfs_strength * 10  # Scaled PPFS strength
    rci = bound * binding_energy / (entropy + 0.5)
    return rci * 100  # Index score

rci_compliant = compute_rci(traj_compliant, PPFS_COMPLIANT)
rci_violator = compute_rci(traj_violator, PPFS_VIOLATOR)

# -----------------------------
# 4. Visualization (Regulation Universe Dynamics)
# -----------------------------
x_grid = np.linspace(-6, 6, 1000)
V_compliant = regulatory_potential(x_grid, PPFS_COMPLIANT)
V_violator = regulatory_potential(x_grid, PPFS_VIOLATOR)

fig, axs = plt.subplots(2, 2, figsize=(15, 12))

# Potential landscapes
axs[0,0].plot(x_grid, V_compliant, label='Strong PPFS (Universal Guardrails)', color='green')
axs[0,0].plot(x_grid, V_violator, label='Weak PPFS (Violation Risk)', color='red', alpha=0.7)
axs[0,0].set_title('Regulatory Potential Landscape')
axs[0,0].set_xlabel('Compliance Deviation')
axs[0,0].set_ylabel('Energy (Risk Exposure)')
axs[0,0].legend()

# Compliant trajectories
sample_c = traj_compliant[:20]
for traj in sample_c:
    axs[0,1].plot(np.arange(0, TIME_STEPS*DT, DT), traj, alpha=0.6, color='green')
axs[0,1].axhspan(-RADIUS, RADIUS, alpha=0.2, color='green', label='Compliant Bound')
axs[0,1].set_title('Compliant Insurers (Stable Orbits)')

# Violator trajectories
sample_v = traj_violator[:20]
for traj in sample_v:
    axs[1,0].plot(np.arange(0, TIME_STEPS*DT, DT), traj, alpha=0.6, color='red')
axs[1,0].axhspan(-RADIUS, RADIUS, alpha=0.2, color='green')
axs[1,0].set_title('Non-Compliant (Escape/Instability)')

# RCI comparison
labels = ['Compliant (Strong PPFS)', 'Violator (Weak PPFS)']
rci_vals = [rci_compliant, rci_violator]
axs[1,1].bar(labels, rci_vals, color=['green', 'red'], alpha=0.7)
axs[1,1].set_title('Regulatory Compliance Index (RCI)')
axs[1,1].set_ylabel('RCI Score (Higher = Greater Stability)')

plt.tight_layout()
plt.show()

print(f"\nRegulation Universe Results:")
print(f"- Compliant RCI: {rci_compliant:.1f}")
print(f"- Violator RCI: {rci_violator:.1f}")
print("- PPFS acts as invariant constant: Universal principles bind all insurers")
print("- State variations = perturbations; enforcement restores bound orbits")
print("- Ties to MCP: Physics nodes enforce 'PPFS compliance' in AI interpretations")