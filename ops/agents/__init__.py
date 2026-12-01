"""Narrow sub-agents used by the Ops Desk master."""
from ops.agents.base import Agent
from ops.agents.data_guard import DataGuardAgent
from ops.agents.flow import FlowAgent
from ops.agents.security import SecurityAgent
from ops.agents.sentinel_agent import SentinelAgent

__all__ = [
    "Agent",
    "DataGuardAgent",
    "FlowAgent",
    "SecurityAgent",
    "SentinelAgent",
]
