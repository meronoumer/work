import os
import json
import sys
from fastmcp import FastMCP 
from dotenv import load_dotenv

# --- 1. IMPORT THE FUEL (The Axiom) ---
try:
    from axiom import TheAxiom
except ImportError:
    TheAxiom = None

# --- 2. IMPORT THE ENGINE (Your Sealed Binaries) ---
# We still import the engine to run the math, even without graphs
try:
    from clarifi_physics.pcadjuster_engine import PCAdjusterEngine
    from clarifi_physics.property_causality import PropertyCausalityEngine
except ImportError:
    pass

# --- 3. INITIALIZE THE GRID CONNECTION ---
GRID_ERROR = None 
try:
    # Robust .env finding
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(current_dir))) 
    env_path = os.path.join(root_dir, '.env')
    if not os.path.exists(env_path): 
        env_path = os.path.join(os.getcwd(), '.env')
    
    load_dotenv(env_path)
    
    PARTNER_KEY = os.getenv("CLARIFI_PARTNER_KEY", "sk_clarifi_test_8829")

    if TheAxiom:
        grid = TheAxiom(partner_api_key=PARTNER_KEY)
        # Print only to stderr to keep the channel clean
        print(f"✅ Go Clarifi connected to Chambers Grid.", file=sys.stderr)
    else:
        grid = None
        GRID_ERROR = "TheAxiom library not imported"

except Exception as e:
    GRID_ERROR = str(e)
    print(f"❌ Grid Connection Failed: {e}", file=sys.stderr)
    grid = None

# Initialize the Server
mcp = FastMCP("Go Clarifi - Sovereign Insurance")

# ==============================================================================
#                                  THE TOOLS
# ==============================================================================

@mcp.tool()
def simulate_insurance_market(inflation_rate: float, capital_flow: float) -> str:
    """
    Runs the 'Property Causality' Galactic Model to forecast market stability.
    """
    if not grid: 
        return f"Error: Grid Connection Required. Debug: {GRID_ERROR}"

    try:
        engine = PropertyCausalityEngine(grid_connection=grid)
        result = engine.run_simulation(inflation_rate, capital_flow)
        
        return json.dumps({
            "simulation": "Galactic Disk Model",
            "physics_output": result,
            "interpretation": "Market is STABLE" if result.get('stability_improvement', 0) > 1.0 else "VOLATILE"
        }, indent=2)
    except Exception as e:
        return f"Physics Engine Failure: {e}"

@mcp.tool()
def adjudicate_complex_claim(complexity_score: float, confusion_level: float) -> str:
    """
    Runs 'Langevin Dynamics' to find the ground truth of a claim.
    Returns the mathematical verdict confidence.
    """
    if not grid: 
        return f"Error: Grid Connection Required. Debug: {GRID_ERROR}"

    try:
        engine = PCAdjusterEngine(grid_connection=grid)
        result = engine.run_simulation(complexity=complexity_score, temperature=confusion_level)
        
        # Pure Data Return - No Images, No Risks
        confidence = result.get('convergence_rate', 0)
        mode = result.get('mode', 'UNKNOWN')
        mean_pos = result.get('final_mean_position', 0)
        
        # We strip the image data before returning to avoid clutter
        if "image_data" in result:
            del result["image_data"]

        return json.dumps({
            "simulation": "Langevin Dynamics (Optical Trap)",
            "status": "SUCCESS",
            "mode": mode,
            "verdict_confidence": f"{confidence*100:.1f}%",
            "ground_truth_alignment": "HIGH" if mean_pos > 1.8 else "LOW",
            "physics_metrics": result
        }, indent=2)

    except Exception as e:
        return f"Physics Engine Failure: {e}"

if __name__ == "__main__":
    mcp.run()