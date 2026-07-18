# TAK COMMs PLAN Plugin

**AI-assisted PACE (Primary, Alternate, Contingent, Emergency) communication plan generation for TAK team leaders.**

---

## Features

- ✅ **Hermes Agent Integration** - AI-generated tactical comm plans
- ✅ **Structured PACE Output** - Primary/Alternate/Contingent/Emergency
- ✅ **Frequency Management** - Avoid conflicts, consider terrain/propagation
- ✅ **Callsign Assignment** - Auto-generated tactical callsigns
- ✅ **Approval Workflow** - Team leader review before distribution
- ✅ **CoT Distribution** - Plans pushed to all TAK clients
- ✅ **PDF Export** - Offline reference format

---

## Quick Start

```bash
git clone https://github.com/cywf/tak-plugin-comms-plan
cd tak-plugin-comms-plan
./setup.sh
docker-compose build
docker-compose up -d
```

---

## Usage

### 1. Create Plan Request

```bash
cat > data/requests/team-alpha.json << EOF
{
  "team_name": "Team Alpha",
  "ao_name": "Downtown SF",
  "ao_lat": 37.7749,
  "ao_lon": -122.4194,
  "team_size": 8,
  "equipment": ["Motorola APX8000", "Harris Falcon III", "SATCOM", "TAK-Server"]
}
EOF
```

### 2. Plugin Generates Plan

Hermes agent produces:
- **Primary:** VHF tactical (specific frequencies)
- **Alternate:** UHF with backup channel
- **Contingent:** Satellite comm
- **Emergency:** SATCOM + cellular fallback

### 3. Review & Approve

Check `data/plans/pace-*.txt` for generated plan

### 4. Distribution

Approved plans sent as CoT to TAK clients

---

## Configuration

```bash
COMMS_HERMES_PROFILE=default       # Which Hermes agent to use
COMMS_REQUIRE_APPROVAL=true       # Manual approval required
COMMS_AUTO_EXPORT_PDF=true        # Generate PDF for offline use
```

---

## Use Cases

- Executive protection detail comm planning
- SAR team coordination
- Red team exercise comm architecture
- ESI C4 course tactical scenarios

---

## License

MIT License

---

## Related Projects

- [tak-plugin-gateway](https://github.com/cywf/tak-plugin-gateway)
- [tak-plugin-sdr-maker](https://github.com/cywf/tak-plugin-sdr-maker)
