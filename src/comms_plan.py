"""
COMMs PLAN TAK Plugin

AI-assisted PACE (Primary, Alternate, Contingent, Emergency) communication 
plan generation for TAK team leaders.

Features:
- Web UI for plan request (AO, team size, equipment)
- Hermes agent integration for plan generation
- Structured PACE plan output
- Approval workflow
- CoT distribution to team members
"""

import os
import sys
import time
import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import subprocess

# Add takgateway to path (vendored in src/)
sys.path.insert(0, str(Path(__file__).parent))

from takgateway import (
    TAKServerClient,
    create_client_from_env,
    CoTBuilder,
    CoTTypes,
    HealthMonitor,
    setup_logging
)

logger = logging.getLogger(__name__)


@dataclass
class CommsPlan:
    """Structured PACE communication plan."""
    
    plan_id: str
    team_name: str
    ao_name: str
    ao_lat: float
    ao_lon: float
    team_size: int
    equipment: List[str]
    
    # PACE plan
    primary: Dict[str, str]
    alternate: Dict[str, str]
    contingent: Dict[str, str]
    emergency: Dict[str, str]
    
    # Metadata
    created: str
    created_by: str
    approved: bool = False
    approved_by: Optional[str] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON."""
        return json.dumps(self.to_dict(), indent=2)
    
    def to_text(self) -> str:
        """Convert to human-readable text format."""
        lines = [
            "=" * 60,
            f"COMMUNICATION PACE PLAN",
            "=" * 60,
            f"Team: {self.team_name}",
            f"AO: {self.ao_name}",
            f"Team Size: {self.team_size}",
            f"Equipment: {', '.join(self.equipment)}",
            f"Created: {self.created}",
            f"Created By: {self.created_by}",
            "",
            "PRIMARY",
            "-" * 60,
            f"Method: {self.primary.get('method', 'N/A')}",
            f"Frequency: {self.primary.get('frequency', 'N/A')}",
            f"Callsigns: {self.primary.get('callsigns', 'N/A')}",
            f"Notes: {self.primary.get('notes', 'N/A')}",
            "",
            "ALTERNATE",
            "-" * 60,
            f"Method: {self.alternate.get('method', 'N/A')}",
            f"Frequency: {self.alternate.get('frequency', 'N/A')}",
            f"Callsigns: {self.alternate.get('callsigns', 'N/A')}",
            f"Notes: {self.alternate.get('notes', 'N/A')}",
            "",
            "CONTINGENT",
            "-" * 60,
            f"Method: {self.contingent.get('method', 'N/A')}",
            f"Frequency: {self.contingent.get('frequency', 'N/A')}",
            f"Callsigns: {self.contingent.get('callsigns', 'N/A')}",
            f"Notes: {self.contingent.get('notes', 'N/A')}",
            "",
            "EMERGENCY",
            "-" * 60,
            f"Method: {self.emergency.get('method', 'N/A')}",
            f"Frequency: {self.emergency.get('frequency', 'N/A')}",
            f"Callsigns: {self.emergency.get('callsigns', 'N/A')}",
            f"Notes: {self.emergency.get('notes', 'N/A')}",
            "=" * 60
        ]
        return "\n".join(lines)


class HermesAgentClient:
    """Client for invoking Hermes agent to generate comm plans."""
    
    def __init__(self, hermes_profile: str = "default"):
        self.hermes_profile = hermes_profile
    
    def generate_comms_plan(self, request: Dict) -> Optional[CommsPlan]:
        """
        Generate PACE communication plan using Hermes agent.
        
        Args:
            request: Dictionary with team_name, ao_name, ao_lat, ao_lon, 
                     team_size, equipment
        
        Returns:
            CommsPlan object or None if generation failed
        """
        logger.info(f"Generating PACE plan via Hermes for team: {request['team_name']}")
        
        # Build prompt for Hermes
        prompt = self._build_prompt(request)
        
        try:
            # Invoke Hermes CLI with prompt
            # Using --profile to target specific Hermes agent
            result = subprocess.run(
                [
                    "hermes", "run",
                    "--profile", self.hermes_profile,
                    "--format", "json",
                    "--prompt", prompt
                ],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode != 0:
                logger.error(f"Hermes invocation failed: {result.stderr}")
                return None
            
            # Parse Hermes response
            response = json.loads(result.stdout)
            plan_data = self._parse_hermes_response(response, request)
            
            if plan_data:
                plan = CommsPlan(**plan_data)
                logger.info(f"PACE plan generated: {plan.plan_id}")
                return plan
            else:
                logger.error("Failed to parse Hermes response")
                return None
        
        except subprocess.TimeoutExpired:
            logger.error("Hermes invocation timed out")
            return None
        except Exception as e:
            logger.error(f"Error generating PACE plan: {e}")
            return None
    
    def _build_prompt(self, request: Dict) -> str:
        """Build Hermes prompt for PACE plan generation."""
        return f"""Generate a PACE (Primary, Alternate, Contingent, Emergency) communication plan for a tactical team.

Team Information:
- Team Name: {request['team_name']}
- Area of Operation: {request['ao_name']} ({request['ao_lat']}, {request['ao_lon']})
- Team Size: {request['team_size']} personnel
- Available Equipment: {', '.join(request['equipment'])}

Requirements:
1. Provide frequency assignments (avoid conflicts, consider terrain)
2. Assign callsigns for each team member
3. Specify backup communication methods
4. Consider RF propagation for the AO coordinates
5. Include tactical rationale for each PACE element

Output format (JSON):
{{
  "primary": {{"method": "...", "frequency": "...", "callsigns": "...", "notes": "..."}},
  "alternate": {{"method": "...", "frequency": "...", "callsigns": "...", "notes": "..."}},
  "contingent": {{"method": "...", "frequency": "...", "callsigns": "...", "notes": "..."}},
  "emergency": {{"method": "...", "frequency": "...", "callsigns": "...", "notes": "..."}}
}}

Generate the plan now."""
    
    def _parse_hermes_response(self, response: Dict, request: Dict) -> Optional[Dict]:
        """Parse Hermes agent response into CommsPlan data."""
        try:
            # Hermes response structure (adjust based on actual Hermes output)
            plan_data = response.get('result', {})
            
            if not plan_data:
                return None
            
            # Generate unique plan ID
            plan_id = f"pace-{int(time.time())}"
            
            return {
                "plan_id": plan_id,
                "team_name": request['team_name'],
                "ao_name": request['ao_name'],
                "ao_lat": request['ao_lat'],
                "ao_lon": request['ao_lon'],
                "team_size": request['team_size'],
                "equipment": request['equipment'],
                "primary": plan_data.get('primary', {}),
                "alternate": plan_data.get('alternate', {}),
                "contingent": plan_data.get('contingent', {}),
                "emergency": plan_data.get('emergency', {}),
                "created": datetime.utcnow().isoformat(),
                "created_by": "hermes-agent",
                "approved": False
            }
        except Exception as e:
            logger.error(f"Failed to parse Hermes response: {e}")
            return None


class CommsPlanPlugin:
    """Main COMMs PLAN plugin orchestrator."""
    
    def __init__(self):
        self.config = self.load_config()
        self.hermes_client = HermesAgentClient(self.config['hermes_profile'])
        self.tak_client = create_client_from_env()
        self.health = HealthMonitor()
        
        self.data_dir = Path(self.config['data_dir'])
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Store plans pending approval
        self.pending_plans = {}
    
    def load_config(self) -> Dict:
        """Load configuration from environment."""
        return {
            'data_dir': os.getenv('COMMS_DATA_DIR', '/app/data'),
            'hermes_profile': os.getenv('COMMS_HERMES_PROFILE', 'default'),
            'require_approval': os.getenv('COMMS_REQUIRE_APPROVAL', 'true').lower() == 'true',
            'auto_export_pdf': os.getenv('COMMS_AUTO_EXPORT_PDF', 'true').lower() == 'true',
        }
    
    def run(self):
        """Main plugin loop."""
        logger.info("COMMs PLAN Plugin starting...")
        
        self.health.register("tak_server", "unknown")
        self.health.register("hermes_agent", "unknown")
        
        if self.tak_client.connect():
            self.health.mark_healthy("tak_server", "Connected via mTLS")
        else:
            self.health.mark_unhealthy("tak_server", "Failed to connect")
            return
        
        # Test Hermes availability
        try:
            subprocess.run(["hermes", "--version"], capture_output=True, timeout=5, check=True)
            self.health.mark_healthy("hermes_agent", "Hermes CLI available")
        except Exception:
            self.health.mark_unhealthy("hermes_agent", "Hermes CLI not found")
        
        logger.info("Plugin running. Listening for plan requests...")
        logger.info("To request a plan, create a request file in data/requests/")
        
        try:
            while True:
                # Check for plan requests
                self.process_requests()
                
                report = self.health.get_health_report()
                logger.debug(f"Health: {report['status']}")
                
                time.sleep(10)  # Check every 10 seconds
        
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            self.tak_client.disconnect()
    
    def process_requests(self):
        """Process plan generation requests from filesystem."""
        requests_dir = self.data_dir / "requests"
        requests_dir.mkdir(exist_ok=True)
        
        for request_file in requests_dir.glob("*.json"):
            try:
                with open(request_file, 'r') as f:
                    request = json.load(f)
                
                logger.info(f"Processing request: {request_file.name}")
                
                # Generate plan
                plan = self.hermes_client.generate_comms_plan(request)
                
                if plan:
                    # Save plan
                    self.save_plan(plan)
                    
                    if self.config['require_approval']:
                        logger.info(f"Plan {plan.plan_id} pending approval")
                        self.pending_plans[plan.plan_id] = plan
                    else:
                        # Auto-distribute
                        self.distribute_plan(plan)
                    
                    # Remove processed request
                    request_file.unlink()
                else:
                    logger.error(f"Failed to generate plan for {request_file.name}")
                    # Move to failed directory
                    failed_dir = self.data_dir / "failed"
                    failed_dir.mkdir(exist_ok=True)
                    request_file.rename(failed_dir / request_file.name)
            
            except Exception as e:
                logger.error(f"Error processing {request_file}: {e}")
    
    def save_plan(self, plan: CommsPlan):
        """Save plan to filesystem."""
        plans_dir = self.data_dir / "plans"
        plans_dir.mkdir(exist_ok=True)
        
        # Save as JSON
        json_file = plans_dir / f"{plan.plan_id}.json"
        with open(json_file, 'w') as f:
            f.write(plan.to_json())
        
        # Save as text
        txt_file = plans_dir / f"{plan.plan_id}.txt"
        with open(txt_file, 'w') as f:
            f.write(plan.to_text())
        
        logger.info(f"Plan saved: {json_file}")
    
    def distribute_plan(self, plan: CommsPlan):
        """Distribute plan to TAK team members via CoT."""
        logger.info(f"Distributing plan {plan.plan_id} to TAK-Server...")
        
        # Send plan as CoT message to AO location
        cot_xml = (
            CoTBuilder()
            .uid(f"comms-plan-{plan.plan_id}")
            .type(CoTTypes.GENERIC_POINT)
            .location(plan.ao_lat, plan.ao_lon)
            .callsign(f"COMMS PLAN: {plan.team_name}")
            .remarks(plan.to_text())
            .stale(1440)  # 24h
            .add_detail("plan_id", plan.plan_id)
            .add_detail("team_name", plan.team_name)
            .build()
            .to_xml()
        )
        
        if self.tak_client.send_cot(cot_xml):
            logger.info(f"Plan {plan.plan_id} distributed to TAK clients")
        else:
            logger.error(f"Failed to distribute plan {plan.plan_id}")


def main():
    """Entry point."""
    setup_logging(
        level=os.getenv('LOG_LEVEL', 'INFO'),
        log_file=os.getenv('LOG_FILE')
    )
    
    plugin = CommsPlanPlugin()
    plugin.run()


if __name__ == "__main__":
    main()
