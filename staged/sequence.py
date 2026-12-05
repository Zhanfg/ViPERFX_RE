"""Pure planning model, not an Android installer or runtime hook."""
from dataclasses import dataclass
from enum import Enum

class Decision(Enum):
    DOLBY_ONLY = "dolby-only"
    PREPARE_VIPER = "prepare-viper"
    VERIFIED_PAIR = "verified-pair"
    RESTORE_DOLBY = "restore-dolby"
    STOP_AND_REPORT = "stop-and-report"

@dataclass(frozen=True)
class Snapshot:
    dolby_gate_ok: bool
    viper_enabled: bool
    hal_has_started: bool
    xml_owner_matches: bool
    base_hash_matches: bool
    driver_ready: bool

def decide(s: Snapshot) -> Decision:
    if not s.dolby_gate_ok:
        return Decision.STOP_AND_REPORT
    if not s.viper_enabled or s.hal_has_started:
        return Decision.DOLBY_ONLY
    if not (s.xml_owner_matches and s.base_hash_matches and s.driver_ready):
        return Decision.DOLBY_ONLY
    return Decision.PREPARE_VIPER

def finish(*, driver_verified, xml_verified, hal_started_early, restore_verified):
    if driver_verified and xml_verified and not hal_started_early:
        return Decision.VERIFIED_PAIR
    return Decision.RESTORE_DOLBY if restore_verified else Decision.STOP_AND_REPORT
