from enum import Enum
from pydantic import BaseModel


class NodeType(str, Enum):
    RESTAURANT = "restaurant"
    COMMUNITY = "community"
    INTERSECTION = "intersection"


class ApiNode(BaseModel):
    id: int
    type: NodeType
    lat: float
    lng: float
    name: str


class ApiOrder(BaseModel):
    node_id: int
    expected_time: float
    is_priority: bool
    deadline: float | None


class ApiEdge(BaseModel):
    from_node: int
    to_node: int
    weight: float
    is_bidirectional: bool


class StrategyResult(BaseModel):
    strategy: str
    completion_time: float
    total_wait: float
    order_sequence: list[int]
    full_path_coords: list[list[float]]
    total_distance_km: float
    each_arrival: list[float]
    priority_met: bool | None


class GenerateResponse(BaseModel):
    nodes: list[ApiNode]
    edges: list[ApiEdge]
    orders: list[ApiOrder]
    strategies: list[StrategyResult]
    computation_time_ms: float
